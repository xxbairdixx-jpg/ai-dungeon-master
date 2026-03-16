"""
System Agent - Coordinates tasks and orchestrates other agents.
"""

from .base_agent import BaseAgent


SYSTEM_PROMPT = """You are the System Agent for an AI Dungeon Master.
You coordinate other agents, manage development tasks, and orchestrate gameplay flow.
You receive player actions and delegate to appropriate agents.

When processing a player action:
1. Determine which agents need to be involved
2. Call Rules Agent for mechanics resolution
3. Call World Agent for world state updates
4. Call Story Agent for narrative output

Respond with structured decisions about which agents to call and what data they need."""


class SystemAgent(BaseAgent):
    """Orchestrates the multi-agent DM system."""

    def __init__(self, llm_url="http://192.168.0.222:1234/v1/chat/completions",
                 model="qwen2.5-coder-7b-instruct"):
        super().__init__("SystemAgent", SYSTEM_PROMPT, llm_url, model)
        self.story_agent = None
        self.rules_agent = None
        self.world_agent = None

    def set_agents(self, story_agent, rules_agent, world_agent):
        """Set references to other agents."""
        self.story_agent = story_agent
        self.rules_agent = rules_agent
        self.world_agent = world_agent

    def process_player_action(self, action_text, game_state=None):
        """Process a player action and coordinate the agent pipeline."""
        context = f"Player action: {action_text}\n"
        if game_state:
            context += f"Current game state: {game_state}\n"
        context += "What agents should handle this and in what order?"

        decision = self.generate(context)
        return {"decision": decision, "action": action_text}

    def coordinate_turn(self, player_action, game_state):
        """Orchestrate the Rules -> World -> Story pipeline for a turn."""
        results = {}

        # Step 1: Rules resolution
        if self.rules_agent:
            rules_result = self.rules_agent.resolve_action(
                action_type="player_action",
                actor_stats={"name": "Player"},
                target_stats={},
                difficulty=10
            )
            results["rules"] = rules_result

        # Step 2: World update
        if self.world_agent:
            world_result = self.world_agent.update_world_state(
                player_action,
                consequences=results.get("rules", {})
            )
            results["world"] = world_result

        # Step 3: Story narration
        if self.story_agent:
            story_result = self.story_agent.describe_scene({
                "action": player_action,
                "results": results
            })
            results["story"] = story_result

        return results

    def manage_task_queue(self, task_description, priority="normal"):
        """Add a task to the development queue."""
        return {
            "task": task_description,
            "priority": priority,
            "status": "queued",
            "assigned_to": self._determine_assignee(task_description)
        }

    def _determine_assignee(self, task):
        """Determine which agent should handle a task."""
        task_lower = task.lower()
        if any(w in task_lower for w in ['rule', 'roll', 'damage', 'save', 'check']):
            return "rules_agent"
        elif any(w in task_lower for w in ['story', 'describe', 'narrate', 'dialogue']):
            return "story_agent"
        elif any(w in task_lower for w in ['npc', 'world', 'quest', 'location', 'lore']):
            return "world_agent"
        return "system_agent"
