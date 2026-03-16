"""
Initiative ordering tests.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from engine.core import Engine
from engine.api import spawn_token, start_combat, end_turn, get_game_state
from modules.dice_module import DiceModule
from modules.map_module import MapModule
from modules.token_module import TokenModule
from modules.combat_module import CombatModule


def setup_engine():
    engine = Engine()
    engine.load_module(DiceModule())
    engine.load_module(MapModule(20, 20))
    engine.load_module(TokenModule())
    engine.load_module(CombatModule())
    return engine


def test_initiative_order():
    """Test that initiative creates a valid order."""
    engine = setup_engine()
    for i in range(5):
        spawn_token(engine, f'Combatant{i}', 'monster', i, 0, 10, 10)

    result = start_combat(engine)
    assert result['success']
    assert len(result['initiative']) == 5
    assert len(set(result['initiative'])) == 5  # All unique
    print(f"✓ Initiative order: {result['initiative']}")


def test_turn_wraps_around():
    """Test that turns wrap around correctly."""
    engine = setup_engine()
    spawn_token(engine, 'A', 'player', 0, 0, 10, 10)
    spawn_token(engine, 'B', 'player', 1, 0, 10, 10)
    spawn_token(engine, 'C', 'player', 2, 0, 10, 10)

    start_combat(engine)
    state = get_game_state(engine)
    first = state['turn']

    # Advance through all turns
    end_turn(engine)
    end_turn(engine)
    result = end_turn(engine)

    # Should wrap back to first
    assert result['current_turn'] == first
    print(f"✓ Turn wrap: {first} → ... → {result['current_turn']}")


if __name__ == '__main__':
    test_initiative_order()
    test_turn_wraps_around()
    print("\nAll initiative tests passed!")
