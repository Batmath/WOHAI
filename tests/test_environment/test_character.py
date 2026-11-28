from environment.character import Character
from environment.types import Stats
import pytest

@pytest.fixture
def stats():
    return Stats(STR=7, DEX=5, PER=9, KNW=3, CHA=2, REA=21, STA=21)

def test_init_numeric_character(stats):
    c = Character(stats)
    assert c.bullets == 0
    assert c.cigarettes == 0
    assert c.inCombat == False
    assert c.isDead == False

def test_init_default_lists_character(stats):
    c = Character(stats)
    assert c.spells == []
    assert c.allies == []
    assert c.curses == []
    assert c.perks == []
    assert c.spells == []

def test_default_slot_is_empty(stats):
    c = Character(stats)
    assert all(c.slots[key] is None for key in c.slots)

def test_character_slot_name(stats):
    c = Character(stats)
    assert list(c.slots.keys()) == ["A", "B", "C"]

def test_brut_stats_is_a_copy(stats):
    c = Character(stats)
    assert c.brutStats == c.currentStats
    assert c.brutStats is not c.currentStats