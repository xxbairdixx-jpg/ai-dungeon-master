"""
World Agent - Maintains long-term campaign memory and world state.
"""

import json
import os
from datetime import datetime
from .base_agent import BaseAgent


SYSTEM_PROMPT = """You are the World Agent for an AI Dungeon Master.
You maintain the living world - NPCs, factions, quests, and world events.
You ensure consistency and track how player actions affect the world.

When generating world content:
- Maintain consistency with established lore
- Consider faction relationships and conflicts
- Track how player actions create ripples in the world
- Generate NPCs with clear motivations and personalities
- Create interconnected quest lines that reference each other"""


class WorldAgent(BaseAgent):
    """Manages campaign memory and persistent world state."""

    def __init__(self, campaign_name="default",
                 llm_url="http://192.168.0.222:1234/v1/chat/completions",
                 model="qwen2.5-coder-7b-instruct"):
        super().__init__("WorldAgent", SYSTEM_PROMPT, llm_url, model)
        self.campaign_name = campaign_name
        self.data_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'data', 'campaigns')
        os.makedirs(self.data_dir, exist_ok=True)

        self.campaign_data = {
            "name": campaign_name,
            "created_at": datetime.now().isoformat(),
            "npcs": {},
            "locations": {},
            "factions": {},
            "quests": [],
            "events": [],
            "world_state": {}
        }
        self.load_campaign(campaign_name)

    def add_npc(self, name, description, location="Unknown", faction=None, disposition="neutral"):
        """Add an NPC to the world."""
        npc_id = name.lower().replace(" ", "_")
        npc = {
            "id": npc_id,
            "name": name,
            "description": description,
            "location": location,
            "faction": faction,
            "disposition": disposition,
            "created_at": datetime.now().isoformat()
        }
        self.campaign_data["npcs"][npc_id] = npc
        self.save_campaign()
        return {"success": True, "npc": npc}

    def update_npc(self, name, changes):
        """Update NPC information."""
        npc_id = name.lower().replace(" ", "_")
        if npc_id not in self.campaign_data["npcs"]:
            return {"success": False, "error": f"NPC '{name}' not found"}

        self.campaign_data["npcs"][npc_id].update(changes)
        self.save_campaign()
        return {"success": True, "npc": self.campaign_data["npcs"][npc_id]}

    def record_event(self, event_type, description, importance="normal", involved_npcs=None):
        """Record a world event."""
        event = {
            "id": len(self.campaign_data["events"]) + 1,
            "type": event_type,
            "description": description,
            "importance": importance,
            "involved_npcs": involved_npcs or [],
            "timestamp": datetime.now().isoformat()
        }
        self.campaign_data["events"].append(event)
        self.save_campaign()
        return {"success": True, "event": event}

    def get_location_info(self, location_name):
        """Get information about a location."""
        loc_id = location_name.lower().replace(" ", "_")
        location = self.campaign_data["locations"].get(loc_id)
        if not location:
            # Generate location info
            location = {
                "id": loc_id,
                "name": location_name,
                "description": "",
                "npcs": [],
                "notable_features": []
            }
        return location

    def get_active_quests(self):
        """Get all active quests."""
        return [q for q in self.campaign_data["quests"] if q.get("status") == "active"]

    def create_quest(self, title, description, objectives=None, rewards=None):
        """Create a new quest."""
        quest = {
            "id": len(self.campaign_data["quests"]) + 1,
            "title": title,
            "description": description,
            "objectives": objectives or [],
            "rewards": rewards or {},
            "status": "active",
            "created_at": datetime.now().isoformat()
        }
        self.campaign_data["quests"].append(quest)
        self.save_campaign()
        return {"success": True, "quest": quest}

    def update_world_state(self, action, consequences=None):
        """Update world state based on player actions."""
        state_update = {
            "action": action,
            "consequences": consequences,
            "timestamp": datetime.now().isoformat()
        }

        key = f"action_{len(self.campaign_data['world_state'])}"
        self.campaign_data["world_state"][key] = state_update

        self.record_event("player_action", action, "normal")
        self.save_campaign()
        return {"success": True, "update": state_update}

    def generate_world_summary(self):
        """Generate an AI summary of the campaign so far."""
        summary_data = {
            "npcs": list(self.campaign_data["npcs"].keys()),
            "locations": list(self.campaign_data["locations"].keys()),
            "active_quests": len(self.get_active_quests()),
            "total_events": len(self.campaign_data["events"])
        }

        prompt = f"""Generate a brief campaign summary based on this data:
{json.dumps(summary_data, indent=2)}

Recent events: {[e['description'] for e in self.campaign_data['events'][-5:]]}

Write a 3-5 sentence summary of the current state of the world."""
        return self.generate(prompt)

    def save_campaign(self):
        """Save campaign data to JSON."""
        path = os.path.join(self.data_dir, f"{self.campaign_name}.json")
        with open(path, 'w') as f:
            json.dump(self.campaign_data, f, indent=2)

    def load_campaign(self, campaign_name):
        """Load campaign data from JSON."""
        path = os.path.join(self.data_dir, f"{campaign_name}.json")
        if os.path.exists(path):
            with open(path, 'r') as f:
                self.campaign_data = json.load(f)
            return {"success": True, "campaign": campaign_name}
        return {"success": False, "error": "Campaign not found, starting fresh"}
