"""
Rules Agent - Resolves mechanics, dice rolls, and combat rules.
"""

from .base_agent import BaseAgent
import random


SYSTEM_PROMPT = """You are the Rules Agent for an AI Dungeon Master.
You resolve game mechanics, dice rolls, and combat rules using D&D 5e as a baseline.
You adjudicate any mechanical question and return structured results.

When resolving actions:
- Determine what ability check or save is needed
- Set appropriate DC (Difficulty Class)
- Consider advantage/disadvantage when relevant
- Return clear mechanical outcomes

Always respond with the mechanical result, not narrative flavor."""


class RulesAgent(BaseAgent):
    """Resolves game mechanics and rules."""

    def __init__(self, llm_url="http://192.168.0.222:1234/v1/chat/completions",
                 model="qwen2.5-coder-7b-instruct"):
        super().__init__("RulesAgent", SYSTEM_PROMPT, llm_url, model)

    def resolve_action(self, action_type, actor_stats, target_stats, difficulty=10):
        """Determine success/failure of an action."""
        # Simulate a d20 roll
        roll = random.randint(1, 20)
        bonus = actor_stats.get('bonus', 0)
        total = roll + bonus
        success = total >= difficulty

        return {
            "action_type": action_type,
            "roll": roll,
            "bonus": bonus,
            "total": total,
            "dc": difficulty,
            "success": success,
            "description": f"Rolled {roll}+{bonus}={total} vs DC {difficulty}: {'Success' if success else 'Failure'}"
        }

    def calculate_damage(self, weapon_dice="1d6", modifiers=0, resistances=None):
        """Calculate damage with resistances."""
        # Parse weapon dice (simple)
        import re
        match = re.match(r'(\d+)d(\d+)', weapon_dice)
        if match:
            num, sides = int(match.group(1)), int(match.group(2))
            rolls = [random.randint(1, sides) for _ in range(num)]
            base_damage = sum(rolls) + modifiers
        else:
            rolls = [random.randint(1, 6)]
            base_damage = rolls[0] + modifiers

        final_damage = base_damage
        applied_resistances = []
        if resistances:
            for r in resistances:
                applied_resistances.append(r)
                final_damage = final_damage // 2

        return {
            "rolls": rolls,
            "modifiers": modifiers,
            "base_damage": base_damage,
            "resistances": applied_resistances,
            "final_damage": max(0, final_damage)
        }

    def check_condition(self, condition, character_stats):
        """Check if a condition affects a character."""
        condition_effects = {
            "stunned": {"can_act": False, "can_move": False},
            "poisoned": {"disadvantage": True, "ongoing_damage": 2},
            "blessed": {"bonus": 4, "healing": 1},
            "frozen": {"speed_halved": True},
            "burning": {"ongoing_damage": 3},
            "cursed": {"disadvantage": True}
        }

        effect = condition_effects.get(condition, {})
        return {
            "condition": condition,
            "active": bool(effect),
            "effects": effect,
            "character": character_stats.get('name', 'Unknown')
        }

    def determine_difficulty_class(self, action_description):
        """Set DC based on action difficulty."""
        prompt = f"""Rate the difficulty of this action on a D&D scale:
Action: {action_description}

Respond with ONLY a number:
5 = Very Easy
10 = Easy
15 = Medium
20 = Hard
25 = Very Hard
30 = Nearly Impossible"""

        response = self.generate(prompt)
        try:
            dc = int(''.join(filter(str.isdigit, response)))
            return max(5, min(30, dc))
        except ValueError:
            return 15  # Default medium

    def resolve_saving_throw(self, stat_bonus, dc, advantage=False):
        """Resolve a saving throw."""
        roll1 = random.randint(1, 20)
        roll2 = random.randint(1, 20) if advantage else None

        if advantage and roll2:
            roll = max(roll1, roll2)
            rolls = [roll1, roll2]
        else:
            roll = roll1
            rolls = [roll1]

        total = roll + stat_bonus
        success = total >= dc

        return {
            "rolls": rolls,
            "bonus": stat_bonus,
            "total": total,
            "dc": dc,
            "success": success,
            "advantage": advantage
        }
