from environment.character import Character
import pytest

stats = {"STR" : 7, "DEX" : 5, "PER" : 9, "KNW" : 3, "CHR" : 2, "REA" : 21, "STA" : 21}

def test_init_numeric_character():
    c = Character(stats)
    assert c.bullets == 0
    assert c.cigarets == 0
    assert c.inCombat == False
    assert c.isDead == False

def test_init_default_lists_character():
    c = Character(stats)
    assert c.spells == []
    assert c.allies == []
    assert c.curses == []
    assert c.perks == []
    assert c.spells == []

def test_default_slot_is_empty():
    c = Character(stats)
    assert (c.slots[key] == None for key in c.slots.keys())

def test_character_slot_name():
    c = Character(stats)
    assert (list(c.slots.keys()) == ["A","B","C"])