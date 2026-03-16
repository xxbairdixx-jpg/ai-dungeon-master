"""
Token Module - Token CRUD, movement, and condition tracking.
"""

from engine.core import ModuleBase


CONDITIONS = {
    'stunned': {'description': 'Cannot take actions', 'tick_damage': 0},
    'poisoned': {'description': 'Takes damage each turn', 'tick_damage': 2},
    'blessed': {'description': 'Regenerates HP', 'tick_damage': -1},
    'burning': {'description': 'Takes fire damage each turn', 'tick_damage': 3},
    'frozen': {'description': 'Movement speed halved', 'tick_damage': 0},
    'cursed': {'description': 'Disadvantage on rolls', 'tick_damage': 1},
}


class TokenModule(ModuleBase):
    """
    Manages token properties, conditions, and movement.
    Listens for: token_spawned, token_removed, token_moved
    Emits: condition_added, condition_removed, condition_expired
    """

    def __init__(self):
        super().__init__("token")
        self.conditions = {}  # token_id -> [{condition, duration, applied_at}]
        self.register("token_spawned", self._on_token_spawned)
        self.register("token_removed", self._on_token_removed)

    def _on_token_spawned(self, data):
        """Initialize token tracking."""
        if data and 'id' in data:
            self.conditions[data['id']] = []

    def _on_token_removed(self, data):
        """Clean up token tracking."""
        if data and 'token_id' in data:
            self.conditions.pop(data['token_id'], None)

    def move(self, token_id, x, y):
        """Move token with collision detection via map module."""
        token = self.engine.state.get_token(token_id)
        if not token:
            return {"success": False, "error": f"Token '{token_id}' not found"}

        # Check map module for valid position
        map_mod = self.engine.modules.get('map')
        if map_mod:
            if not map_mod.is_valid_position(x, y):
                return {"success": False, "error": "Position out of bounds"}
            if map_mod.is_blocked(x, y):
                return {"success": False, "error": f"Position blocked by {map_mod.get_terrain(x, y)}"}

        old_x, old_y = token['x'], token['y']
        self.engine.state.update_token(token_id, x=x, y=y)
        self.engine.emit("token_moved", {
            "token_id": token_id,
            "from": (old_x, old_y),
            "to": (x, y)
        })
        return {"success": True, "from": [old_x, old_y], "to": [x, y]}

    def add_condition(self, token_id, condition, duration=None):
        """Add a condition to a token."""
        token = self.engine.state.get_token(token_id)
        if not token:
            return {"success": False, "error": f"Token '{token_id}' not found"}
        if condition not in CONDITIONS:
            return {"success": False, "error": f"Unknown condition: {condition}"}

        if token_id not in self.conditions:
            self.conditions[token_id] = []

        self.conditions[token_id].append({
            "condition": condition,
            "duration": duration,
            "applied_at": token.get('hp', 0)
        })

        self.engine.emit("condition_added", {
            "token_id": token_id,
            "condition": condition,
            "duration": duration
        })
        return {"success": True, "condition": condition, "duration": duration}

    def remove_condition(self, token_id, condition):
        """Remove a condition from a token."""
        if token_id not in self.conditions:
            return {"success": False, "error": f"No conditions on '{token_id}'"}

        original = len(self.conditions[token_id])
        self.conditions[token_id] = [
            c for c in self.conditions[token_id] if c['condition'] != condition
        ]

        if len(self.conditions[token_id]) == original:
            return {"success": False, "error": f"Condition '{condition}' not found"}

        self.engine.emit("condition_removed", {"token_id": token_id, "condition": condition})
        return {"success": True, "condition": condition}

    def get_conditions(self, token_id):
        """Get all conditions on a token."""
        return list(self.conditions.get(token_id, []))

    def tick_conditions(self):
        """Process condition effects at end of turn. Returns summary."""
        results = {}
        for token_id, conds in list(self.conditions.items()):
            token = self.engine.state.get_token(token_id)
            if not token:
                continue

            token_results = []
            for cond in list(conds):
                cond_name = cond['condition']
                info = CONDITIONS.get(cond_name, {})
                tick_dmg = info.get('tick_damage', 0)

                if tick_dmg != 0:
                    new_hp = token['hp'] - tick_dmg
                    self.engine.state.update_token(token_id, hp=max(0, new_hp))
                    token_results.append({
                        "condition": cond_name,
                        "hp_change": -tick_dmg,
                        "new_hp": max(0, new_hp)
                    })

                # Decrease duration
                if cond['duration'] is not None:
                    cond['duration'] -= 1
                    if cond['duration'] <= 0:
                        conds.remove(cond)
                        self.engine.emit("condition_expired", {
                            "token_id": token_id,
                            "condition": cond_name
                        })

            results[token_id] = token_results

        return {"success": True, "results": results}

    def get_token_info(self, token_id):
        """Get comprehensive token info."""
        token = self.engine.state.get_token(token_id)
        if not token:
            return {"error": f"Token '{token_id}' not found"}

        return {
            **token,
            "conditions": self.get_conditions(token_id)
        }
