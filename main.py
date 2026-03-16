"""
AI Dungeon Master - Virtual Tabletop Platform
Entry point for running the VTT engine, web server, and agent system.
"""

import sys
import os

# Ensure vtt directory is in path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from engine.core import Engine
from engine.api import (
    spawn_token, move_token, remove_token, roll_dice,
    apply_damage, update_hp, start_combat, end_turn, get_game_state
)
from modules.dice_module import DiceModule
from modules.map_module import MapModule
from modules.token_module import TokenModule
from modules.combat_module import CombatModule


def create_engine():
    """Create and configure the VTT engine with all modules."""
    engine = Engine()
    engine.load_module(DiceModule())
    engine.load_module(MapModule(20, 20))
    engine.load_module(TokenModule())
    engine.load_module(CombatModule())
    return engine


def cmd_serve(args):
    """Start the web server."""
    from web.server import main as server_main
    port = int(args[0]) if args else 8080
    print(f"Starting VTT server on port {port}...")
    server_main()


def cmd_test(args):
    """Run all tests."""
    import subprocess
    test_dir = os.path.join(os.path.dirname(__file__), 'tests')
    result = subprocess.run(
        [sys.executable, '-m', 'pytest', test_dir, '-v'],
        capture_output=False
    )
    return result.returncode


def cmd_status(args):
    """Show engine status."""
    engine = create_engine()
    state = get_game_state(engine)
    print("=== VTT Engine Status ===")
    print(f"Map size: {state['map_size']}")
    print(f"Tokens: {len(state['tokens'])}")
    print(f"Combat active: {state['combat_active']}")
    print(f"Modules loaded: {', '.join(engine.modules.keys())}")


def cmd_interact(args):
    """Interactive CLI mode for testing."""
    engine = create_engine()
    print("=== AI Dungeon Master - Interactive Mode ===")
    print("Commands: spawn, move, damage, roll, combat, endturn, state, remove, quit")
    print()

    while True:
        try:
            cmd = input("dm> ").strip().lower()
        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye!")
            break

        if not cmd:
            continue

        parts = cmd.split()
        command = parts[0]

        try:
            if command == 'quit' or command == 'exit':
                print("Goodbye!")
                break

            elif command == 'spawn':
                name = parts[1] if len(parts) > 1 else "Token"
                x = int(parts[2]) if len(parts) > 2 else 0
                y = int(parts[3]) if len(parts) > 3 else 0
                hp = int(parts[4]) if len(parts) > 4 else 10
                result = spawn_token(engine, name, 'monster', x, y, hp)
                print(f"  {result}")

            elif command == 'move':
                tid = parts[1]
                x, y = int(parts[2]), int(parts[3])
                result = move_token(engine, tid, x, y)
                print(f"  {result}")

            elif command == 'damage':
                tid = parts[1]
                dmg = int(parts[2])
                result = apply_damage(engine, tid, dmg)
                print(f"  {result}")

            elif command == 'roll':
                expr = parts[1] if len(parts) > 1 else '1d20'
                result = roll_dice(engine, expr)
                print(f"  {result['expression']}: rolls={result['rolls']} total={result['total']}")

            elif command == 'combat':
                result = start_combat(engine)
                if result['success']:
                    print(f"  Combat started! Initiative: {result['initiative']}")
                else:
                    print(f"  {result}")

            elif command == 'endturn':
                result = end_turn(engine)
                print(f"  {result['current_turn']}'s turn")

            elif command == 'state':
                state = get_game_state(engine)
                print(f"  Tokens: {[t['id'] + f'({t[\"hp\"]}hp)' for t in state['tokens']]}")
                print(f"  Combat: {state['combat_active']}")
                if state['combat_active']:
                    print(f"  Turn: {state['turn']}")

            elif command == 'remove':
                tid = parts[1]
                result = remove_token(engine, tid)
                print(f"  {result}")

            else:
                print(f"  Unknown command: {command}")

        except Exception as e:
            print(f"  Error: {e}")


def main():
    """Main entry point."""
    if len(sys.argv) < 2:
        print("AI Dungeon Master - VTT Platform")
        print("Usage: python main.py <command> [args]")
        print()
        print("Commands:")
        print("  serve [port]    Start web server (default: 8080)")
        print("  test            Run all tests")
        print("  status          Show engine status")
        print("  interact        Interactive CLI mode")
        return 0

    command = sys.argv[1]
    args = sys.argv[2:]

    commands = {
        'serve': cmd_serve,
        'test': cmd_test,
        'status': cmd_status,
        'interact': cmd_interact,
    }

    if command in commands:
        return commands[command](args)
    else:
        print(f"Unknown command: {command}")
        return 1


if __name__ == '__main__':
    sys.exit(main() or 0)
