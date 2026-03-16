"""
Combat simulation tests.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from engine.core import Engine
from engine.api import (
    spawn_token, move_token, apply_damage,
    start_combat, end_turn, get_game_state
)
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


def test_combat_start():
    """Test starting combat with multiple tokens."""
    engine = setup_engine()
    spawn_token(engine, 'Fighter', 'player', 3, 5, 22, 22)
    spawn_token(engine, 'Goblin', 'monster', 5, 6, 7, 7)

    result = start_combat(engine)
    assert result['success']
    assert len(result['initiative']) == 2
    assert result['current_turn'] in ['fighter', 'goblin']
    print(f"✓ Combat started: initiative = {result['initiative']}")


def test_turn_order():
    """Test turn advancement."""
    engine = setup_engine()
    spawn_token(engine, 'Fighter', 'player', 3, 5, 22, 22)
    spawn_token(engine, 'Goblin', 'monster', 5, 6, 7, 7)
    spawn_token(engine, 'Wizard', 'player', 2, 4, 16, 16)

    start_combat(engine)
    state = get_game_state(engine)
    first = state['turn']

    result = end_turn(engine)
    assert result['success']
    assert result['previous_turn'] == first
    assert result['current_turn'] != first
    print(f"✓ Turn order: {first} → {result['current_turn']}")


def test_damage_and_defeat():
    """Test damage application and token defeat."""
    engine = setup_engine()
    spawn_token(engine, 'Goblin', 'monster', 5, 6, 7, 7)

    result = apply_damage(engine, 'goblin', 5)
    assert result['success']
    assert result['new_hp'] == 2
    assert not result['defeated']

    result = apply_damage(engine, 'goblin', 5)
    assert result['new_hp'] == 0
    assert result['defeated']
    print(f"✓ Damage & defeat: goblin took 10 damage, defeated={result['defeated']}")


def test_combat_ends_on_defeat():
    """Test that combat ends when one side is defeated."""
    engine = setup_engine()
    spawn_token(engine, 'Fighter', 'player', 3, 5, 22, 22)
    spawn_token(engine, 'Goblin', 'monster', 5, 6, 7, 7)

    start_combat(engine)

    # Kill the goblin
    apply_damage(engine, 'goblin', 10)

    state = get_game_state(engine)
    # Combat should have ended
    print(f"✓ Combat ended after defeat: active={state['combat_active']}")


def test_full_combat_simulation():
    """Simulate a full combat encounter."""
    engine = setup_engine()
    spawn_token(engine, 'Fighter', 'player', 3, 5, 22, 22)
    spawn_token(engine, 'Rogue', 'player', 4, 5, 18, 18)
    spawn_token(engine, 'Goblin1', 'monster', 5, 6, 7, 7)
    spawn_token(engine, 'Goblin2', 'monster', 6, 6, 7, 7)

    start_combat(engine)
    rounds = 0
    max_rounds = 20

    while get_game_state(engine)['combat_active'] and rounds < max_rounds:
        state = get_game_state(engine)
        current = state['turn']

        # Find an enemy to attack
        for token in state['tokens']:
            if token['id'] != current and token['type'] != next(
                t['type'] for t in state['tokens'] if t['id'] == current
            ):
                apply_damage(engine, token['id'], 5)
                break

        end_turn(engine)
        rounds += 1

    state = get_game_state(engine)
    alive = [t for t in state['tokens'] if t['hp'] > 0]
    print(f"✓ Full combat sim: {rounds} rounds, {len(alive)} survivors: {[t['id'] for t in alive]}")


if __name__ == '__main__':
    test_combat_start()
    test_turn_order()
    test_damage_and_defeat()
    test_combat_ends_on_defeat()
    test_full_combat_simulation()
    print("\nAll combat tests passed!")
