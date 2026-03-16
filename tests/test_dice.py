"""
Dice probability and functionality tests.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from engine.core import Engine
from engine.api import roll_dice
from modules.dice_module import DiceModule


def setup_engine():
    engine = Engine()
    engine.load_module(DiceModule())
    return engine


def test_basic_roll():
    """Test basic dice rolling."""
    engine = setup_engine()
    result = roll_dice(engine, '1d20')
    assert 'total' in result
    assert 1 <= result['total'] <= 20
    assert len(result['rolls']) == 1
    print(f"✓ Basic roll 1d20: {result['total']}")


def test_multiple_dice():
    """Test rolling multiple dice."""
    engine = setup_engine()
    result = roll_dice(engine, '3d6')
    assert len(result['rolls']) == 3
    assert 3 <= result['total'] <= 18
    print(f"✓ Multiple dice 3d6: {result['total']}")


def test_modifier():
    """Test dice with modifiers."""
    engine = setup_engine()
    result = roll_dice(engine, '1d20+5')
    assert result['modifier'] == 5
    assert result['total'] == sum(result['rolls']) + 5
    print(f"✓ Modifier 1d20+5: {result['total']}")


def test_negative_modifier():
    """Test dice with negative modifier."""
    engine = setup_engine()
    result = roll_dice(engine, '1d8-2')
    assert result['modifier'] == -2
    print(f"✓ Negative modifier 1d8-2: {result['total']}")


def test_keep_highest():
    """Test keep highest mechanic."""
    engine = setup_engine()
    result = roll_dice(engine, '4d6kh3')
    assert len(result['rolls']) == 4
    assert len(result['kept']) == 3
    assert sorted(result['kept'], reverse=True) == result['kept']
    print(f"✓ Keep highest 4d6kh3: rolls={result['rolls']} kept={result['kept']} total={result['total']}")


def test_probability_distribution():
    """Test that dice roll distribution is roughly uniform."""
    engine = setup_engine()
    results = []
    for _ in range(1000):
        result = roll_dice(engine, '1d20')
        results.append(result['total'])

    avg = sum(results) / len(results)
    # Expected average for 1d20 is 10.5
    assert 9.0 <= avg <= 12.0, f"Average {avg} outside expected range"
    print(f"✓ Distribution test: avg={avg:.1f} (expected ~10.5)")


if __name__ == '__main__':
    test_basic_roll()
    test_multiple_dice()
    test_modifier()
    test_negative_modifier()
    test_keep_highest()
    test_probability_distribution()
    print("\nAll dice tests passed!")
