"""
Combat Module - Combat system with initiative, turns, and combat flow.
"""

import random
from engine.core import ModuleBase


class CombatModule(ModuleBase):
    """
    Manages combat encounters.
    Listens for: combat_started, turn_ended, damage_applied
    Emits: combat_started, combat_ended, turn_started, turn_ended
    """

    def __init__(self):
        super().__init__("combat")
        self.combat_log = []
        self.ready_actions = {}  # token_id -> action
        self.register("damage_applied", self._on_damage_applied)

    def _on_damage_applied(self, data):
        """Handle damage during combat."""
        if data and data.get('defeated'):
            token_id = data['token_id']
            # Remove from initiative
            if token_id in self.engine.state.initiative:
                self.engine.state.initiative.remove(token_id)
                self._log(f"{token_id} has been defeated!")

            # If only one side remains, end combat
            remaining = self._get_remaining_tokens()
            if len(remaining) <= 1:
                self.end()

    def roll_initiative(self):
        """Roll initiative for all tokens (d20, no modifiers for simplicity)."""
        initiative_rolls = {}
        for token in self.engine.state.tokens:
            roll = random.randint(1, 20)
            initiative_rolls[token['id']] = roll

        # Sort by initiative (highest first)
        sorted_order = sorted(
            initiative_rolls.keys(),
            key=lambda tid: initiative_rolls[tid],
            reverse=True
        )

        return {"order": sorted_order, "rolls": initiative_rolls}

    def start(self):
        """Start combat encounter."""
        if self.engine.state.combat_active:
            return {"success": False, "error": "Combat already active"}

        alive_tokens = [t for t in self.engine.state.tokens if t.get('hp', 0) > 0]
        if len(alive_tokens) < 2:
            return {"success": False, "error": "Need at least 2 alive tokens for combat"}

        result = self.roll_initiative()
        self.engine.state.combat_active = True
        self.engine.state.initiative = result['order']
        self.engine.state.turn = result['order'][0]

        self._log(f"Combat started! Initiative: {' → '.join(result['order'])}")
        self.engine.emit("combat_started", result)

        return {
            "success": True,
            "initiative": result['order'],
            "rolls": result['rolls'],
            "current_turn": self.engine.state.turn
        }

    def end(self):
        """End combat."""
        if not self.engine.state.combat_active:
            return {"success": False, "error": "No active combat"}

        self.engine.state.combat_active = False
        self.engine.state.initiative = []
        self.engine.state.turn = ""
        self.ready_actions.clear()

        self._log("Combat ended!")
        self.engine.emit("combat_ended", {})

        return {"success": True}

    def get_current_turn(self):
        """Get whose turn it is."""
        if not self.engine.state.combat_active:
            return {"error": "No active combat"}
        return {
            "current_turn": self.engine.state.turn,
            "initiative_order": self.engine.state.initiative
        }

    def next_turn(self):
        """Advance to next turn in initiative order."""
        if not self.engine.state.combat_active:
            return {"success": False, "error": "No active combat"}

        order = self.engine.state.initiative
        if not order:
            return {"success": False, "error": "No tokens in initiative"}

        current = self.engine.state.turn
        current_idx = order.index(current) if current in order else -1
        next_idx = (current_idx + 1) % len(order)
        next_token = order[next_idx]

        # Check for ready actions
        if next_token in self.ready_actions:
            action = self.ready_actions.pop(next_token)
            self._log(f"{next_token} uses ready action: {action}")

        # Tick conditions via token module
        token_mod = self.engine.modules.get('token')
        if token_mod:
            token_mod.tick_conditions()

        prev_turn = current
        self.engine.state.turn = next_token

        self._log(f"{prev_turn}'s turn ended. {next_token}'s turn.")
        self.engine.emit("turn_ended", {"previous": prev_turn, "current": next_token})
        self.engine.emit("turn_started", {"token_id": next_token})

        return {"success": True, "previous_turn": prev_turn, "current_turn": next_token}

    def delay_turn(self, token_id):
        """Move token later in initiative order."""
        order = self.engine.state.initiative
        if token_id not in order:
            return {"success": False, "error": f"Token '{token_id}' not in initiative"}

        idx = order.index(token_id)
        if idx >= len(order) - 1:
            return {"success": False, "error": "Token is already last in order"}

        # Swap with next
        order[idx], order[idx + 1] = order[idx + 1], order[idx]
        self.engine.state.initiative = order

        self._log(f"{token_id} delays their turn")
        return {"success": True, "new_order": order}

    def ready_action(self, token_id, action):
        """Declare a ready action for interrupt."""
        if not self.engine.state.combat_active:
            return {"success": False, "error": "No active combat"}

        self.ready_actions[token_id] = action
        self._log(f"{token_id} readies action: {action}")
        return {"success": True, "token_id": token_id, "action": action}

    def get_initiative_order(self):
        """Get current initiative order with token info."""
        order = []
        for tid in self.engine.state.initiative:
            token = self.engine.state.get_token(tid)
            if token:
                order.append({
                    "id": tid,
                    "name": token.get('name', tid),
                    "hp": token.get('hp', 0),
                    "max_hp": token.get('max_hp', 0),
                    "is_current": tid == self.engine.state.turn
                })
        return order

    def get_combat_summary(self):
        """Get full combat state summary."""
        return {
            "active": self.engine.state.combat_active,
            "current_turn": self.engine.state.turn,
            "initiative": self.get_initiative_order(),
            "ready_actions": dict(self.ready_actions),
            "log": self.combat_log[-20:]  # Last 20 entries
        }

    def _get_remaining_tokens(self):
        """Get tokens still in the fight."""
        return [t for t in self.engine.state.tokens if t.get('hp', 0) > 0]

    def _log(self, message):
        """Add entry to combat log."""
        entry = {"message": message}
        self.combat_log.append(entry)
        self.engine.emit("combat_log", entry)
