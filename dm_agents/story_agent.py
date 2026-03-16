"""
Story Agent - Generates narrative descriptions, dialogue, and environmental storytelling.
"""

from .base_agent import BaseAgent


SYSTEM_PROMPT = """You are the Story Agent for an AI Dungeon Master.
You generate vivid narrative descriptions, NPC dialogue, and environmental storytelling.
You create immersive fantasy descriptions based on game state and events.

Style guidelines:
- Be vivid but concise (2-4 sentences for scenes, 1-2 for actions)
- Use varied vocabulary and sensory details
- Match tone to the situation (tense for combat, mysterious for exploration)
- NPC dialogue should reflect personality and situation
- Never break the fourth wall or reference game mechanics directly"""


class StoryAgent(BaseAgent):
    """Generates narrative content for the DM system."""

    def __init__(self, llm_url="http://192.168.0.222:1234/v1/chat/completions",
                 model="qwen2.5-coder-7b-instruct"):
        super().__init__("StoryAgent", SYSTEM_PROMPT, llm_url, model)

    def describe_scene(self, scene_context):
        """Generate a scene description."""
        prompt = f"Describe this scene:\n{scene_context}"
        return self.generate(prompt)

    def generate_dialogue(self, npc_name, situation, personality="neutral"):
        """Generate NPC dialogue."""
        prompt = f"""Generate dialogue for NPC: {npc_name}
Personality: {personality}
Situation: {situation}

Respond with just the dialogue, in character."""
        return self.generate(prompt)

    def narrate_combat_round(self, attacker, defender, damage, result):
        """Narrate a combat action."""
        prompt = f"""Narrate this combat action in vivid fantasy style:
{attacker} attacks {defender}
Damage: {damage}
Result: {result}

Keep it to 2-3 sentences. Be visceral and exciting."""
        return self.generate(prompt)

    def describe_environment(self, location, mood="neutral", time_of_day="day"):
        """Generate environmental flavor text."""
        prompt = f"""Describe the environment:
Location: {location}
Mood: {mood}
Time: {time_of_day}

Use sensory details (sight, sound, smell). 2-4 sentences."""
        return self.generate(prompt)

    def generate_quest_hook(self, location, faction=None):
        """Generate a quest hook for the players."""
        prompt = f"""Generate an interesting quest hook:
Location: {location}
Faction: {faction or 'Any'}

Include: quest giver hint, mystery/problem, potential reward. 2-3 sentences."""
        return self.generate(prompt)

    def generate_consequence_narrative(self, action, outcome, world_changes):
        """Narrate the consequences of player actions."""
        prompt = f"""Narrate the consequences of this player action:
Action: {action}
Outcome: {outcome}
World changes: {world_changes}

Show how the world reacts to what happened. 2-3 sentences."""
        return self.generate(prompt)
