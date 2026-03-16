# AI Dungeon Master - Virtual Tabletop Platform

An AI-powered tabletop RPG platform that runs campaigns with an AI Dungeon Master, featuring a modular Virtual Tabletop (VTT) engine, multi-agent narrative system, and web-based UI.

## Architecture

```
┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│  Agent Device   │────▶│   LLM Server    │     │   Web Browser   │
│  (This repo)    │◀────│  (LM Studio)    │     │   (VTT UI)      │
└────────┬────────┘     └─────────────────┘     └────────┬────────┘
         │                                               │
         │              ┌─────────────────┐              │
         └─────────────▶│   VTT Engine    │◀─────────────┘
                        │  (State + API)  │
                        └─────────────────┘
```

## Project Structure

```
vtt/
├── engine/              # Core VTT engine
│   ├── core.py          # Event dispatch, module loading
│   ├── state.py         # Global game state management
│   └── api.py           # VTT control API
├── modules/             # Gameplay modules
│   ├── dice_module.py   # Dice rolling (d4-d100, modifiers, keep rules)
│   ├── map_module.py    # Grid map, terrain, collision detection
│   ├── token_module.py  # Token CRUD, movement, conditions
│   └── combat_module.py # Combat system, initiative, turns
├── dm_agents/           # AI agent system
│   ├── base_agent.py    # Base agent with LLM integration
│   ├── system_agent.py  # Orchestrator agent
│   ├── story_agent.py   # Narrative generation
│   ├── rules_agent.py   # Mechanics resolution
│   └── world_agent.py   # Campaign memory & world state
├── web/                 # Web interface
│   ├── index.html       # VTT UI (dark RPG theme)
│   ├── renderer.js      # Canvas-based map renderer
│   ├── ui.js            # UI controller & API integration
│   └── server.py        # Python HTTP server + REST API
├── tests/               # Automated tests
├── data/                # Campaign data storage
│   ├── campaigns/       # Saved campaign JSON files
│   ├── maps/            # Map data
│   └── npcs/            # NPC data
├── main.py              # Entry point (serve, test, interact)
└── task_queue.py        # Development task tracking
```

## Setup

### Requirements
- Python 3.8+
- No pip packages needed for core (uses stdlib only)
- `requests` needed for agent LLM integration

### LM Studio Setup
1. Install [LM Studio](https://lmstudio.ai)
2. Load a model (recommended: Qwen 2.5 Coder 7B)
3. Start the local server on port 1234

### Running

```bash
# Start the web server
python main.py serve

# Or run on a custom port
python main.py serve 3000

# Interactive CLI mode
python main.py interact

# Check engine status
python main.py status

# Run tests
python main.py test
```

Then open http://localhost:8080/index.html in your browser.

## REST API

| Endpoint | Method | Description | Example Body |
|---|---|---|---|
| `/api/state` | GET | Get current game state | - |
| `/api/spawn_token` | POST | Spawn a token | `{"name":"Goblin","type":"monster","x":5,"y":6,"hp":7}` |
| `/api/move_token` | POST | Move a token | `{"token_id":"goblin","x":7,"y":8}` |
| `/api/remove_token` | POST | Remove a token | `{"token_id":"goblin"}` |
| `/api/roll_dice` | POST | Roll dice | `{"expression":"2d6+3"}` |
| `/api/apply_damage` | POST | Apply damage | `{"token_id":"goblin","amount":5}` |
| `/api/update_hp` | POST | Set HP | `{"token_id":"goblin","value":10}` |
| `/api/start_combat` | POST | Start combat | - |
| `/api/end_turn` | POST | End current turn | - |

### Example curl commands

```bash
# Spawn a fighter
curl -X POST http://localhost:8080/api/spawn_token \
  -H 'Content-Type: application/json' \
  -d '{"name":"Fighter","type":"player","x":3,"y":5,"hp":22}'

# Roll dice
curl -X POST http://localhost:8080/api/roll_dice \
  -H 'Content-Type: application/json' \
  -d '{"expression":"2d6+3"}'

# Start combat
curl -X POST http://localhost:8080/api/start_combat

# Get game state
curl http://localhost:8080/api/state
```

## Module System

Modules are pluggable gameplay systems that communicate through events.

### Creating a module

```python
from engine.core import ModuleBase

class MyModule(ModuleBase):
    def __init__(self):
        super().__init__("my_module")
        # Register event handlers
        self.register("token_moved", self.on_token_moved)

    def on_token_moved(self, data):
        # React to token movement
        pass
```

### Loading a module

```python
from engine.core import Engine
from modules.my_module import MyModule

engine = Engine()
engine.load_module(MyModule())
```

### Events

| Event | Emitted By | Data |
|---|---|---|
| `token_spawned` | API | `{"id":..., "name":..., ...}` |
| `token_removed` | API | `{"token_id":...}` |
| `token_moved` | API/TokenModule | `{"token_id":..., "from":(x,y), "to":(x,y)}` |
| `damage_applied` | API | `{"token_id":..., "damage":..., "new_hp":...}` |
| `combat_started` | CombatModule | `{"initiative":..., "rolls":...}` |
| `combat_ended` | CombatModule | `{}` |
| `turn_ended` | CombatModule | `{"previous":..., "current":...}` |
| `dice_rolled` | DiceModule | `{"expression":..., "rolls":..., "total":...}` |
| `condition_added` | TokenModule | `{"token_id":..., "condition":...}` |
| `terrain_changed` | MapModule | `{"x":..., "y":..., "terrain":...}` |

## Agent System

The DM system uses specialized AI agents:

- **System Agent**: Orchestrates gameplay flow, delegates to other agents
- **Story Agent**: Generates narrative, dialogue, environmental descriptions
- **Rules Agent**: Resolves mechanics, dice rolls, combat rules
- **World Agent**: Maintains campaign memory, NPCs, quests, world events

Agents call the LLM server at `http://192.168.0.222:1234` (configurable).

## Development

Built incrementally with subagents running on local LLM models. Each phase builds on the previous:

1. ✅ Core Engine + Dice Module
2. ✅ Map, Token, Combat Modules
3. ✅ Web UI + REST API Server
4. ✅ DM Agent System
5. ✅ Main Entry Point + Task Queue

## License

MIT
