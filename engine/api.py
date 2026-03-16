"""
VTT Control API - Simple commands for AI control of the game.
All functions take engine as first parameter.
"""

import random
import re


def spawn_token(engine, name, token_type="monster", x=0, y=0, hp=10, max_hp=None):
    """Spawn a new token on the map."""
    if max_hp is None:
        max_hp = hp

    token_id = name.lower().replace(" ", "_")

    # Check for duplicate IDs
    existing = engine.state.get_token(token_id)
    if existing:
        counter = 1
        while engine.state.get_token(f"{token_id}_{counter}"):
            counter += 1
        token_id = f"{token_id}_{counter}"

    token = {
        "id": token_id,
        "name": name,
        "type": token_type,
        "x": x,
        "y": y,
        "hp": hp,
        "max_hp": max_hp
    }

    engine.state.add_token(token)
    engine.emit("token_spawned", token)

    return {"success": True, "token": token}


def move_token(engine, token_id, x, y):
    """Move a token to new coordinates."""
    token = engine.state.get_token(token_id)
    if not token:
        return {"success": False, "error": f"Token '{token_id}' not found"}

    old_x, old_y = token["x"], token["y"]
    engine.state.update_token(token_id, x=x, y=y)

    engine.emit("token_moved", {
        "token_id": token_id,
        "from": (old_x, old_y),
        "to": (x, y)
    })

    return {"success": True, "token_id": token_id, "from": [old_x, old_y], "to": [x, y]}


def remove_token(engine, token_id):
    """Remove a token from the game."""
    token = engine.state.get_token(token_id)
    if not token:
        return {"success": False, "error": f"Token '{token_id}' not found"}

    engine.state.remove_token(token_id)
    engine.emit("token_removed", {"token_id": token_id})

    # Remove from initiative if present
    if token_id in engine.state.initiative:
        engine.state.initiative.remove(token_id)

    return {"success": True, "token_id": token_id}


def roll_dice(engine, expression):
    """
    Roll dice from expression string.
    Supports: 2d6, 1d20+5, 4d6kh3, 2d8-1
    """
    result = _parse_and_roll(expression)
    engine.emit("dice_rolled", result)
    return result


def apply_damage(engine, token_id, amount):
    """Apply damage to a token."""
    token = engine.state.get_token(token_id)
    if not token:
        return {"success": False, "error": f"Token '{token_id}' not found"}

    new_hp = max(0, token["hp"] - amount)
    engine.state.update_token(token_id, hp=new_hp)

    engine.emit("damage_applied", {
        "token_id": token_id,
        "damage": amount,
        "new_hp": new_hp,
        "defeated": new_hp == 0
    })

    return {"success": True, "token_id": token_id, "damage": amount, "new_hp": new_hp, "defeated": new_hp == 0}


def update_hp(engine, token_id, value):
    """Set a token's HP to a specific value."""
    token = engine.state.get_token(token_id)
    if not token:
        return {"success": False, "error": f"Token '{token_id}' not found"}

    engine.state.update_token(token_id, hp=value)
    engine.emit("hp_updated", {"token_id": token_id, "hp": value})

    return {"success": True, "token_id": token_id, "hp": value}


def start_combat(engine):
    """Start combat, roll initiative for all tokens."""
    if engine.state.combat_active:
        return {"success": False, "error": "Combat already active"}

    # Roll initiative for each token (d20 + simple bonus)
    initiative_rolls = {}
    for token in engine.state.tokens:
        roll = random.randint(1, 20)
        initiative_rolls[token["id"]] = roll

    # Sort by initiative (highest first)
    sorted_order = sorted(initiative_rolls.keys(), key=lambda tid: initiative_rolls[tid], reverse=True)

    engine.state.combat_active = True
    engine.state.initiative = sorted_order
    engine.state.turn = sorted_order[0] if sorted_order else ""

    engine.emit("combat_started", {
        "initiative": sorted_order,
        "rolls": initiative_rolls
    })

    return {
        "success": True,
        "initiative": sorted_order,
        "rolls": initiative_rolls,
        "current_turn": engine.state.turn
    }


def end_turn(engine):
    """End current turn, advance to next in initiative order."""
    if not engine.state.combat_active:
        return {"success": False, "error": "No active combat"}

    if not engine.state.initiative:
        return {"success": False, "error": "No tokens in initiative order"}

    current_idx = engine.state.initiative.index(engine.state.turn) if engine.state.turn in engine.state.initiative else -1
    next_idx = (current_idx + 1) % len(engine.state.initiative)
    engine.state.turn = engine.state.initiative[next_idx]

    prev = engine.state.initiative[current_idx] if current_idx >= 0 else None
    engine.emit("turn_ended", {
        "previous_turn": prev,
        "current_turn": engine.state.turn
    })

    return {"success": True, "previous_turn": prev, "current_turn": engine.state.turn}


def get_game_state(engine):
    """Get the current game state."""
    return engine.state.to_dict()


# --- Internal dice parsing ---

DICE_PATTERN = re.compile(r'^(\d+)?d(\d+)(kh\d+|kl\d+)?([+-]\d+)?$')


def _parse_and_roll(expression):
    """Parse a dice expression and roll."""
    expression = expression.strip().lower()
    match = DICE_PATTERN.match(expression)

    if not match:
        return {"error": f"Invalid dice expression: {expression}"}

    num_dice = int(match.group(1)) if match.group(1) else 1
    sides = int(match.group(2))
    keep = match.group(3)
    modifier = int(match.group(4)) if match.group(4) else 0

    # Cap dice count for safety
    num_dice = min(num_dice, 100)

    rolls = [random.randint(1, sides) for _ in range(num_dice)]

    # Handle keep highest/lowest
    if keep:
        if keep.startswith('kh'):
            keep_n = int(keep[2:])
            kept = sorted(rolls, reverse=True)[:keep_n]
        elif keep.startswith('kl'):
            keep_n = int(keep[2:])
            kept = sorted(rolls)[:keep_n]
        else:
            kept = rolls
        total = sum(kept) + modifier
    else:
        kept = rolls
        total = sum(rolls) + modifier

    return {
        "expression": expression,
        "rolls": rolls,
        "kept": kept,
        "modifier": modifier,
        "total": total
    }
