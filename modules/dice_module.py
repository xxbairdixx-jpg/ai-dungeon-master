"""
Dice Module - Handles all dice rolling mechanics.
Supports: d4, d6, d8, d10, d12, d20, d100 with modifiers and keep rules.
"""

import random
import re
from engine.core import ModuleBase


# Regex for dice expressions: 2d6+3, 1d20, 4d6kh3, etc.
DICE_PATTERN = re.compile(r'^(\d+)?d(\d+)(kh\d+|kl\d+)?([+-]\d+)?$')


class DiceModule(ModuleBase):
    """
    Gameplay module for dice rolling.
    Listens for: roll_dice events
    Emits: dice_rolled events
    """

    def __init__(self):
        super().__init__("dice")
        self.roll_history = []
        self.register("roll_dice", self._on_roll_dice)

    def _on_roll_dice(self, data):
        """Handle roll_dice event."""
        if isinstance(data, dict) and "expression" in data:
            result = self.roll(data["expression"])
            return result

    def roll(self, expression):
        """
        Roll dice from expression string.
        Returns dict with rolls, kept dice, modifier, and total.
        """
        expression = expression.strip().lower()
        match = DICE_PATTERN.match(expression)

        if not match:
            return {"error": f"Invalid dice expression: {expression}", "expression": expression}

        num_dice = int(match.group(1)) if match.group(1) else 1
        sides = int(match.group(2))
        keep = match.group(3)
        modifier = int(match.group(4)) if match.group(4) else 0

        # Validate
        if sides not in (4, 6, 8, 10, 12, 20, 100):
            return {"error": f"Unsupported die type: d{sides}", "expression": expression}

        num_dice = min(num_dice, 100)  # Safety cap

        # Roll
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
        else:
            kept = rolls

        total = sum(kept) + modifier

        result = {
            "expression": expression,
            "rolls": rolls,
            "kept": kept,
            "modifier": modifier,
            "total": total
        }

        self.roll_history.append(result)
        self.engine.emit("dice_rolled", result)

        return result

    def get_history(self, count=None):
        """Get recent roll history."""
        if count:
            return self.roll_history[-count:]
        return list(self.roll_history)

    def clear_history(self):
        """Clear roll history."""
        self.roll_history.clear()
