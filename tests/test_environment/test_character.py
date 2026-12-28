from environment.character import Character, ItemError, NonValidStat
from environment.items import Item, Weapon
from environment.conditions import Ally, Curse, Injury, Perk
from environment.passives import InventoryBonus, MaxStatBonus, MaxStatOverride, MaxStatPercentBonus, StatBonus
from environment.types import DamageType, Gender, PassiveScope, StatName, Stats
import pytest

@pytest.fixture
def stats():
    return Stats(STR=7, DEX=5, PER=9, KNW=3, CHA=2, REA=21, STA=21)


class TestConstructor:
    def test_init_numeric_character(self, stats):
        c = Character(stats)
        assert c.bullets == 0
        assert c.cigarettes == 0

    def test_init_default_lists_character(self, stats):
        c = Character(stats)
        assert c.spells == []
        assert c.allies == []
        assert c.curses == []
        assert c.perks == []
        assert c.spells == []

    def test_default_slot_is_empty(self, stats):
        c = Character(stats)
        assert all(c.slots[key] is None for key in c.slots)

    def test_character_slot_name(self, stats):
        c = Character(stats)
        assert list(c.slots.keys()) == ["A", "B", "C"]

    def test_brut_stats_is_a_copy(self, stats):
        c = Character(stats)
        assert c.brut_stats == c.current_stats
        assert c.brut_stats is not c.current_stats

    def test_init_keeps_given_lists(self, stats):
        ally, item = Ally("Friend"), Item("Key")
        c = Character(stats, allies=[ally], inventory=[item])
        assert c.allies == [ally]
        assert c.inventory == [item]

    def test_init_lists_are_not_shared(self, stats):
        c1, c2 = Character(stats), Character(stats)
        c1.inventory.append("x")
        assert c2.inventory == []

    def test_current_stats_is_a_copy_of_given_stats(self, stats):
        c = Character(stats)
        stats.STR = 99
        assert c.current_stats.STR == 7
        assert c.brut_stats.STR == 7


class TestBulletsAndCigarettes:
    def test_bullets_and_cigarettes_can_change(self, stats):
        c = Character(stats, bullets=3, cigarettes=2)
        c.bullets -= 1
        c.cigarettes = 0
        assert c.bullets == 2
        assert c.cigarettes == 0

    def test_negative_bullets_refused(self, stats):
        c = Character(stats)
        with pytest.raises(ValueError):
            c.bullets = -1

    def test_negative_cigarettes_refused(self, stats):
        c = Character(stats)
        with pytest.raises(ValueError):
            c.cigarettes = -1

    def test_negative_bullets_refused_at_creation(self, stats):
        with pytest.raises(ValueError):
            Character(stats, bullets=-2)


class TestSlots:
    def test_is_empty_slot(self, stats):
        c = Character(stats)
        assert c.is_empty_slot("A")

    def test_is_empty_slot_unknown_slot(self, stats):
        c = Character(stats)
        with pytest.raises(ItemError):
            c.is_empty_slot("Z")

    def test_every_character_has_slots_a_b_c(self, stats):
        assert list(Character(stats).slots) == ["A", "B", "C"]

    def test_starting_equipment(self, stats):
        knife = Item("Knife", slot="A")
        c = Character(stats, slots={"A": knife})
        assert c.slots == {"A": knife, "B": None, "C": None}

    def test_unknown_slot_refused(self, stats):
        with pytest.raises(ItemError):
            Character(stats, slots={"Z": Item("Ring", slot="Z")})

    def test_item_in_wrong_slot_refused(self, stats):
        with pytest.raises(ItemError):
            Character(stats, slots={"B": Item("Knife", slot="A")})


class TestEquip:
    def test_equip_in_empty_slot(self, stats):
        knife = Item("Knife", slot="A")
        c = Character(stats, inventory=[knife])
        c.equip(knife)
        assert c.slots["A"] is knife
        assert knife not in c.inventory

    def test_equip_swaps_with_equipped_item(self, stats):
        knife, axe, key = Item("Knife", slot="A"), Item("Axe", slot="A"), Item("Key")
        c = Character(stats, inventory=[key, knife, axe])
        c.equip(knife)
        c.equip(axe)
        assert c.slots["A"] is axe
        assert c.inventory == [key, knife]   # the knife takes the place of the axe

    def test_equip_non_equippable_item(self, stats):
        key = Item("Key")
        c = Character(stats, inventory=[key])
        with pytest.raises(ItemError):
            c.equip(key)

    def test_equip_item_not_in_inventory(self, stats):
        c = Character(stats)
        with pytest.raises(ItemError):
            c.equip(Item("Knife", slot="A"))

    def test_equip_unknown_slot(self, stats):
        ring = Item("Ring", slot="Z")
        c = Character(stats, inventory=[ring])
        with pytest.raises(ItemError):
            c.equip(ring)


class TestStorage:
    def test_send_storage(self, stats):
        key = Item("Key")
        c = Character(stats, inventory=[key])
        c.send_storage(key)
        assert c.inventory == []
        assert c.storage == [key]

    def test_send_storage_item_not_in_inventory(self, stats):
        c = Character(stats)
        with pytest.raises(ItemError):
            c.send_storage(Item("Key"))

    def test_transfer_to_inventory(self, stats):
        key = Item("Key")
        c = Character(stats, storage=[key])
        c.transfer_to_inventory(key)
        assert c.storage == []
        assert c.inventory == [key]

    def test_transfer_to_inventory_item_not_in_storage(self, stats):
        c = Character(stats)
        with pytest.raises(ItemError):
            c.transfer_to_inventory(Item("Key"))


class TestComputedStats:
    """Bonuses of the equipped items."""

    def test_stat_without_equipped_items(self, stats):
        c = Character(stats)
        assert c.stat(StatName.STR) == 7

    def test_stat_counts_bonuses_of_equipped_items(self, stats):
        ring = Item("Ring", slot="B", passives=[StatBonus(1, StatName.STR), StatBonus(-2, StatName.REA)])
        knife = Item("Knife", slot="A", passives=[StatBonus(2, StatName.STR)])
        c = Character(stats, inventory=[ring, knife])
        c.equip(ring)
        c.equip(knife)
        assert c.stat(StatName.STR) == 10    # 7 + 1 + 2
        assert c.stat(StatName.REA) == 19    # 21 - 2
        assert c.stat(StatName.DEX) == 5     # no bonus on DEX

    def test_passives_never_change_own_stats(self, stats):
        ring = Item("Ring", slot="B", passives=[StatBonus(1, StatName.STR)])
        c = Character(stats, inventory=[ring])
        c.equip(ring)
        assert c.current_stats.STR == 7

    def test_items_in_inventory_give_no_bonus(self, stats):
        ring = Item("Ring", slot="B", passives=[StatBonus(1, StatName.STR)])
        c = Character(stats, inventory=[ring])
        assert c.stat(StatName.STR) == 7

    def test_unequipped_item_bonus_disappears(self, stats):
        ring = Item("Ring", slot="B", passives=[StatBonus(3, StatName.STR)])
        other = Item("Other ring", slot="B")
        c = Character(stats, inventory=[ring, other])
        c.equip(ring)
        c.equip(other)                       # the first ring goes back to the inventory
        assert c.stat(StatName.STR) == 7

    def test_equipped_items(self, stats):
        ring, knife = Item("Ring", slot="B"), Item("Knife", slot="A")
        c = Character(stats, inventory=[ring, knife])
        c.equip(ring)
        c.equip(knife)
        assert c.equipped_items() == [knife, ring]   # in the order of the slots A, B, C


class TestInventorySize:
    def test_base_inventory_size(self, stats):
        c = Character(stats)
        assert c.inventory_size == 4

    def test_equipped_backpack_adds_inventory_places(self, stats):
        backpack = Item("Backpack", slot="B", passives=[InventoryBonus(2)])
        c = Character(stats, inventory=[backpack])
        assert c.inventory_size == 4          # not equipped yet
        c.equip(backpack)
        assert c.inventory_size == 6

    def test_item_without_passive(self, stats):
        key = Item("Key", slot="C")
        c = Character(stats, inventory=[key])
        c.equip(key)
        assert c.stat(StatName.STR) == 7
        assert c.inventory_size == 4


class TestPassiveScope:
    """Equipped or carried."""

    def test_carried_item_passives_count_in_inventory(self, stats):
        statuette = Item("Statuette", passives=[StatBonus(1, StatName.KNW)], passive_scope=PassiveScope.CARRIED)
        c = Character(stats, inventory=[statuette])
        assert c.stat(StatName.KNW) == 4     # 3 + 1, without being equipped

    def test_equipped_scope_passives_dont_count_in_inventory(self, stats):
        flashlight = Item("Flashlight", slot="B", passives=[StatBonus(1, StatName.PER)])
        c = Character(stats, inventory=[flashlight])
        assert c.stat(StatName.PER) == 9

    def test_carried_item_passives_dont_count_in_storage(self, stats):
        statuette = Item("Statuette", passives=[StatBonus(1, StatName.KNW)], passive_scope=PassiveScope.CARRIED)
        c = Character(stats, storage=[statuette])
        assert c.stat(StatName.KNW) == 3

    def test_carried_item_counted_once_when_equipped(self, stats):
        charm = Item("Charm", slot="C", passives=[StatBonus(1, StatName.LCK)], passive_scope=PassiveScope.CARRIED)
        c = Character(stats, inventory=[charm])
        c.equip(charm)
        assert c.stat(StatName.LCK) == 1     # 0 + 1, not counted twice


class TestWeaponDamageType:
    def test_weapon_damage_type(self):
        katana = Weapon("Katana", 9, DamageType.SHARP, StatName.DEX, 2, 70, 105)
        assert katana.damage_type is DamageType.SHARP

    def test_weapon_damage_type_as_string_refused(self):
        with pytest.raises(TypeError):
            Weapon("Katana", 9, "sharp", StatName.DEX, 2, 70, 105)


class TestStatusPassives:
    def test_injury_and_curse_passives_count(self, stats):
        c = Character(stats, injuries=[Injury(1, "Sprain", passives=[StatBonus(-1, StatName.DEX)])],
                      curses=[Curse("Hunger", passives=[StatBonus(-1, StatName.CHA)])])
        assert c.stat(StatName.DEX) == 4     # 5 - 1
        assert c.stat(StatName.CHA) == 1     # 2 - 1

    def test_ally_passives_count(self, stats):
        c = Character(stats, allies=[Ally("Friend", passives=[StatBonus(2, StatName.PER)])])
        assert c.stat(StatName.PER) == 11

    def test_active_passives_filters_by_kind(self, stats):
        cut = Injury(2, "Deep cut", passives=[MaxStatPercentBonus(-10, StatName.STA), StatBonus(-1, StatName.STR)])
        c = Character(stats, injuries=[cut])
        assert c.active_passives(MaxStatPercentBonus) == [MaxStatPercentBonus(-10, StatName.STA)]
        assert c.stat(StatName.STR) == 6     # the percentage isn't a stat bonus

    def test_max_stat_percent_bonus_describe(self):
        assert MaxStatPercentBonus(-10, StatName.STA).describe() == "-10% max STA"


class TestMaxStats:
    def test_max_stats_start_at_given_stats(self, stats):
        c = Character(stats)
        assert c.max_stat(StatName.STA) == 21
        assert c.max_stat(StatName.REA) == 21

    def test_stat_without_maximum(self, stats):
        c = Character(stats)
        with pytest.raises(NonValidStat):
            c.max_stat(StatName.STR)

    def test_max_stat_order_of_calculation(self):
        # 17 - 4 - 1 - 1 : each 10% of the starting 17 removes 1
        mask = Item("Mask", slot="B", passives=[MaxStatBonus(-4, StatName.STA)])
        c = Character(Stats(STA=17, REA=10), inventory=[mask],
                      injuries=[Injury(2, "Cut", passives=[MaxStatPercentBonus(-10, StatName.STA)]),
                                Injury(2, "Blood loss", passives=[MaxStatPercentBonus(-10, StatName.STA)])])
        c.equip(mask)
        assert c.max_stat(StatName.STA) == 11

    def test_blood_loss_measured_in_game(self):
        c = Character(Stats(STA=17), injuries=[Injury(2, "Blood loss", passives=[MaxStatPercentBonus(-10, StatName.STA)])])
        assert c.max_stat(StatName.STA) == 16

    def test_flesh_regrowth_measured_in_game(self):
        c = Character(Stats(STA=17))
        for _ in range(22):
            c.add(Curse("Price of the spell", passives=[MaxStatPercentBonus(-20, StatName.STA)]))
        assert c.max_stat(StatName.STA) == -49

    def test_max_stat_can_go_below_zero(self):
        c = Character(Stats(STA=3), injuries=[Injury(3, "Ribs", passives=[MaxStatBonus(-10, StatName.STA)])])
        assert c.max_stat(StatName.STA) == -7

    def test_fixed_maximum_ignores_the_other_changes(self):
        cut = Injury(2, "Cut", passives=[MaxStatPercentBonus(-50, StatName.STA), MaxStatBonus(-3, StatName.STA)])
        perk = Perk("Fixed", passives=[MaxStatOverride(8, StatName.STA)])
        c = Character(Stats(STA=10, REA=10), injuries=[cut], perks=[perk])
        assert c.max_stat(StatName.STA) == 8 and c.max_stat(StatName.REA) == 10
        c.remove(perk)
        assert c.max_stat(StatName.STA) == 2   # 10 - 3 - 5

    def test_equipping_lowers_current_stat_above_new_maximum(self):
        mask = Item("Mask", slot="B", passives=[MaxStatBonus(-4, StatName.STA)])
        c = Character(Stats(STA=10), inventory=[mask])
        c.equip(mask)
        assert c.current_stats.STA == 6

    def test_lost_stamina_doesnt_come_back_after_unequipping(self):
        mask = Item("Mask", slot="B", passives=[MaxStatBonus(-4, StatName.STA)])
        hat = Item("Hat", slot="B")
        c = Character(Stats(STA=10), inventory=[mask, hat])
        c.equip(mask)
        c.equip(hat)                         # the mask goes back to the inventory
        assert c.max_stat(StatName.STA) == 10
        assert c.current_stats.STA == 6


class TestInventoryLimit:
    def test_add_item_goes_to_inventory_while_there_is_room(self, stats):
        c = Character(stats)
        key = Item("Key")
        assert c.add_item(key) is True
        assert c.inventory == [key]

    def test_add_item_overflows_to_storage(self, stats):
        c = Character(stats, inventory=[Item(f"Item {i}") for i in range(4)])
        extra = Item("Extra")
        assert c.add_item(extra) is False
        assert extra in c.storage
        assert len(c.inventory) == 4

    def test_backpack_raises_the_limit(self, stats):
        backpack = Item("Backpack", slot="B", passives=[InventoryBonus(2)])
        c = Character(stats, inventory=[backpack])
        c.equip(backpack)
        for i in range(6):
            assert c.add_item(Item(f"Item {i}")) is True
        assert c.add_item(Item("Seventh")) is False

    def test_transfer_to_full_inventory_refused(self, stats):
        key = Item("Key")
        c = Character(stats, inventory=[Item(f"Item {i}") for i in range(4)], storage=[key])
        with pytest.raises(ItemError):
            c.transfer_to_inventory(key)
        assert key in c.storage

    def test_unequipping_backpack_sends_overflow_to_storage(self, stats):
        backpack = Item("Backpack", slot="B", passives=[InventoryBonus(2)])
        flashlight = Item("Flashlight", slot="B")
        others = [Item(f"Item {i}") for i in range(5)]
        c = Character(stats, inventory=[backpack, flashlight])
        c.equip(backpack)                        # inventory : flashlight, 6 places
        for item in others:
            c.add_item(item)                     # inventory : flashlight + 5 items = 6
        c.equip(flashlight)                      # the backpack takes the flashlight's place : 6 items, 4 places
        assert len(c.inventory) == 4
        assert c.storage == [others[4], others[3]]   # the last two items of the inventory


class TestChangeStat:
    def test_change_stat(self, stats):
        c = Character(stats)
        c.change_stat(StatName.STR, 2)
        assert c.current_stats.STR == 9      # no maximum for STR
        assert c.brut_stats.STR == 7

    def test_change_stat_capped_at_maximum(self):
        c = Character(Stats(STA=10), injuries=[Injury(2, "Cut", passives=[MaxStatPercentBonus(-10, StatName.STA)])])
        c.change_stat(StatName.STA, -5)
        c.change_stat(StatName.STA, 20)
        assert c.current_stats.STA == 9

    def test_change_stat_has_no_floor(self):
        c = Character(Stats(STA=2))
        c.change_stat(StatName.STA, -7)
        assert c.current_stats.STA == -5

    def test_change_stat_works_for_every_stat(self, stats):
        for name in StatName:
            c = Character(stats)
            before = getattr(c.current_stats, name.value)
            amount = 1 if name == StatName.DOOM else -1      # Doom starts at 0, its minimum
            c.change_stat(name, amount)
            assert getattr(c.current_stats, name.value) == before + amount


class TestExperienceFundsLevelGender:
    def test_experience_funds_and_level_defaults(self, stats):
        c = Character(stats)
        assert (c.exp, c.funds, c.level, c.level_up_exp, c.gender) == (0, 0, 1, 100, None)

    @pytest.mark.parametrize("exp, can", [(99, False), (100, True), (250, True)])
    def test_can_level_up(self, stats, exp, can):
        assert Character(stats, exp=exp).can_level_up() is can

    def test_character_specific_threshold(self, stats):
        c = Character(stats, exp=120, level_up_exp=140, gender=Gender.MALE)
        assert not c.can_level_up() and c.gender is Gender.MALE

    @pytest.mark.parametrize("name", ["exp", "funds"])
    def test_negative_exp_or_funds_refused(self, stats, name):
        c = Character(stats)
        with pytest.raises(ValueError):
            setattr(c, name, -1)

    @pytest.mark.parametrize("kwargs", [dict(level=0), dict(level_up_exp=0), dict(exp=-1), dict(funds=-1)])
    def test_invalid_creation_refused(self, stats, kwargs):
        with pytest.raises(ValueError):
            Character(stats, **kwargs)

    def test_total_exp_counts_gains_and_losses_but_not_the_levels(self):
        c = Character(Stats(STA=10, REA=10), exp=20, level_up_exp=50)
        assert c.total_exp_gained == 20
        c.exp += 100
        c.level_up()
        assert (c.level, c.exp, c.total_exp_gained) == (2, 70, 120)
        c.exp -= 30                                                     # lost, and not spent on a level
        assert (c.exp, c.total_exp_gained) == (40, 90)
        with pytest.raises(ValueError):
            c.level_up()
        assert (c.level, c.exp, c.total_exp_gained) == (2, 40, 90)
