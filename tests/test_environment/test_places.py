"""
Four places of the game, rebuilt from their mechanics only (costs, actions, what they give), to compare the engine with the
game. The rules come from the wiki (https://woh.fandom.com/wiki/<name of the page>) and from what was seen in the game ; each
test says which one it checks. The events of these places aren't rebuilt.
"""
import random

import pytest

from environment.character import Character
from environment.conditions import Ally, Curse, Injury, Perk, Spell
from environment.event import CheckedChoice, Choice, ConditionalChoice, Event, Scene
from environment.gamestate import GameState
from environment.items import Item
from environment.location import Location, ShopLocation
from environment.modifiers import Impact, exp_change, funds_change, object_change, stat_change
from environment.moves import current_screen, possible_moves
from environment.mystery import Mystery, MysteryStep
from environment.status import ConditionsUnmet, Status
from environment.types import StatName, Stats, ThreatLevel, Timeline

STA, REA, DOOM = StatName.STA, StatName.REA, StatName.DOOM
INVESTIGATION = [stat_change(1, DOOM)]


def doom(amount):
    return [stat_change(amount, DOOM)]

def remember_in_run(flag):
    return Impact(lambda state, amount: state.flags.add(flag))


# --- Hospital (wiki : Hospital, Doctor's Office, Injuries and Curses, Pharmacy) ---

def doctor_actions(state):
    """One action per injury that can be healed : minor 1 FND, major 2, then a random treatment."""
    def heal(injury):
        return Choice(f"Heal {injury.name}", Scene("Healed.", [object_change(injury, -1), object_change(TREATMENTS, 1)]),
                      cost=[funds_change(-injury.heal_price)], condition=lambda state: state.character.funds >= injury.heal_price)
    return [heal(injury) for injury in state.character.injuries if injury.heal_price is not None]

TREATMENTS = [Status("Discharge summary", discard_effect=exp_change(20).apply), Status("Stable condition")]
PAINKILLER = Item("Painkiller", sell_price=1, usable=True, use_effect=lambda state: state.change_stat(STA, 2), consume_chance=1)

DOCTOR = Location(name="Doctor's office", investigable=False, actions=doctor_actions)
PHARMACY = ShopLocation([(PAINKILLER, 2), (Item("Bandage"), 1), (Item("Medical kit"), 3)], offer_size=3, name="Pharmacy",
                        visit_cost=doom(4))
HOSPITAL = Location([Event(1, "e", Scene("A hospital event."))], name="Hospital", sub_locations=[DOCTOR, PHARMACY],
                    visit_cost=INVESTIGATION)


# --- Police station, in Downtown (wiki : Police Station ; seen in the game : +1% Doom to enter) ---

def patrol_actions(state):
    """Patrols lower the threat level of a chosen location, then become a complaint that puts it back."""
    choices = []
    for place in state.locations:
        if f"patrols {place.name}" in state.flags:
            choices.append(Choice(f"Complain about the patrols in {place.name}", Scene("They leave.", [Impact(
                lambda state, amount, place=place: (state.change_threat(place, 1), state.flags.discard(f"patrols {place.name}")))])))
        elif state.threat(place) > ThreatLevel.SAFE:
            choices.append(Choice(f"Request more patrols in {place.name}", Scene("They will be there.", [Impact(
                lambda state, amount, place=place: (state.change_threat(place, -1), state.flags.add(f"patrols {place.name}")))])))
    choices.append(ConditionalChoice("Share information", lambda state: state.character.exp >= 11,
                                     Scene("A young policeman takes notes.", [exp_change(-11), funds_change(1)]),
                                     Scene("You have nothing they don't know.")))
    if "handcuffs" not in state.flags:
        choices.append(Choice("Open the drawer under the plant", Scene("Handcuffs.", [object_change(Item("Handcuffs"), 1),
                                                                                       remember_in_run("handcuffs")])))
    return choices

POLICE = Location(name="Police station", investigable=False, actions=patrol_actions, visit_cost=doom(1))
SHOP = ShopLocation([(Item("Tea"), 1)], name="Shop", visit_cost=doom(4))
DOWNTOWN = Location(name="Downtown", sub_locations=[SHOP, POLICE], default_sub_locations=[SHOP, POLICE], visit_cost=INVESTIGATION)


# --- School and its sub-locations (wiki : School, Library, School Nurse, History Club, Schoolyard, City Planning) ---

SPELLS = [Spell(name, use_effect=lambda state: None) for name in ("Spell A", "Spell B", "Spell C")]

LIBRARY = Location(name="Library", investigable=False, action_required=True, actions=[
    Choice("Study old tomes", Scene("You learn a spell.", [object_change(SPELLS, 1)]), cost=doom(3)),
    Choice("Make notes", Scene("You take notes.", [exp_change(5)]), cost=doom(2))])

def heal_minor_injuries(state, amount):
    for injury in [injury for injury in state.character.injuries if injury.severity == 1]:
        state.character.remove(injury)

NURSE = Location(name="School nurse", investigable=False, visit_cost=doom(3) + [Impact(heal_minor_injuries, name="Minor injuries healed")])

def club_actions(state):
    """Purchases : the fourth one kills the character."""
    bought = sum(flag.startswith("club purchase") for flag in state.flags)
    def buy(thing, price):
        if bought == 3:
            return Choice(f"Buy {thing.name}", Scene("The president was waiting for this one.", [Impact(lambda state, amount: state.end("death"))]))
        return Choice(f"Buy {thing.name}", Scene("Done.", [object_change(thing, 1), remember_in_run(f"club purchase {bought + 1}")]),
                      cost=[funds_change(-price)], condition=lambda state: state.character.funds >= price)
    return [buy(Spell("Club spell", use_effect=lambda state: None), 2), buy(Perk("Club perk"), 3), buy(Item("Club item"), 1)]

CLUB = Location(name="History club", investigable=False, actions=club_actions, visit_cost=doom(1))

STUDENTS = [Ally(f"Student {i}", tags={"HUMAN"}) for i in range(4)]
SCHOOLYARD = Location(name="Schoolyard", investigable=False, actions=[Choice("Recruit a student", Scene("A student joins you.", [object_change(STUDENTS, 1)]))])

SCHOOL = Location([Event(2, "e", Scene("A school event."))], name="School", sub_locations=[LIBRARY, SCHOOLYARD, NURSE, CLUB],
                  default_sub_locations=[LIBRARY, SCHOOLYARD], visit_cost=INVESTIGATION, threat=ThreatLevel.LOW)


def game(funds=5, exp=0, injuries=(), seed=0, **character):
    place = Location(name="Elsewhere")
    state = GameState(Character(Stats(STA=10, REA=10, KNW=6), funds=funds, exp=exp, injuries=list(injuries), **character), seed=seed,
                      home=Location(name="Apartment", investigable=False), locations=[HOSPITAL, DOWNTOWN, SCHOOL],
                      mysteries=[Mystery("m", {Timeline.A: [MysteryStep([place], [Event(9, "end", Scene("end"))])]})])
    state.close_city_planning()
    state.set_mystery(state.mysteries[0])
    return state

def texts(state):
    return [move.text for move in possible_moves(state)]

def play(state, *starts):
    for start in starts:
        next(move for move in possible_moves(state) if move.text.startswith(start)).play(state)

def stats(state):
    current = state.character.current_stats
    return current.STA, current.REA, current.DOOM


class TestHospital:
    def test_hospital_has_a_doctor_and_a_pharmacy(self):
        state = game()
        assert [m.text for m in possible_moves(state) if m.menu == ("Hospital",)] == \
               ["Investigate Hospital (+1 DOOM)", "Go to Doctor's office", "Go to Pharmacy (+4 DOOM)"]

    @pytest.mark.parametrize("injury, price", [(Injury(1, "Cut", heal_price=1), 1), (Injury(2, "Broken arm", heal_price=2), 2)])
    def test_doctor_heals_minor_for_1_and_major_for_2_with_a_treatment(self, injury, price):
        state = game(injuries=[injury])
        play(state, "Go to Doctor's office")
        assert stats(state)[2] == 0                                       # entering the doctor costs nothing (seen in the game)
        play(state, f"Heal {injury.name}")
        assert state.character.funds == 5 - price and state.character.injuries == [] and len(state.character.effects) == 1

    def test_doctor_cant_heal_without_funds_or_a_curse(self):
        state = game(funds=1, injuries=[Injury(2, "Broken arm", heal_price=2)], curses=[Curse("Curse")])
        play(state, "Go to Doctor's office")
        assert texts(state)[0] == "Leave Doctor's office" and not any(t.startswith("Heal") for t in texts(state))

    def test_pharmacy_costs_4_doom_and_sells_one_item(self):
        state = game()
        play(state, "Go to Pharmacy")
        assert stats(state)[2] == 4 and current_screen(state) == "place"
        play(state, "Buy Painkiller")
        assert state.location is HOSPITAL and [i.name for i in state.character.inventory] == ["Painkiller"]


class TestPoliceStation:
    def test_police_station_costs_1_doom(self):
        state = game()
        play(state, "Go to Police station")
        assert stats(state)[2] == 1

    def test_patrols_make_a_location_safer_then_a_complaint_puts_it_back(self):
        state = game()
        play(state, "Go to Police station")
        assert state.threat(SCHOOL) == ThreatLevel.LOW and "Request more patrols in School" in texts(state)
        assert "Request more patrols in Hospital" not in texts(state)                # already at 0
        play(state, "Request more patrols in School")
        assert state.threat(SCHOOL) == ThreatLevel.SAFE and SCHOOL.threat == ThreatLevel.LOW             # the location itself doesn't change
        play(state, "Complain about the patrols in School")
        assert state.threat(SCHOOL) == ThreatLevel.LOW

    def test_safer_location_changes_its_skill_checks(self):
        for patrols, threshold in ((False, 5), (True, 6)):
            passed = 0
            for seed in range(600):
                state = game(seed=seed)
                if patrols:
                    state.change_threat(SCHOOL, -1)
                state.location = SCHOOL
                passed += state.pick(CheckedChoice("Check", StatName.KNW, Scene("ok"), Scene("ko"))).text == "ok"
            assert abs(passed / 600 - threshold / 12) < 0.07                   # KNW 6 : 1d12 + 1 when the school is at LOW

    def test_sharing_information_trades_11_exp_for_1_fund(self):
        for exp, funds, left in ((15, 6, 4), (10, 5, 10)):
            state = game(exp=exp)
            play(state, "Go to Police station", "Share information")
            assert (state.character.funds, state.character.exp) == (funds, left)

    def test_free_handcuffs_once(self):
        state = game()
        play(state, "Go to Police station", "Open the drawer")
        assert not any(t.startswith("Open the drawer") for t in texts(state))
        play(state, "Leave Police station", "Go to Police station")
        assert not any(t.startswith("Open the drawer") for t in texts(state)) and len(state.character.inventory) == 1


class TestSchool:
    def test_school_shows_two_of_its_four_sub_locations(self):
        state = game()
        assert [m.text for m in possible_moves(state) if m.menu == ("School",)] == \
               ["Investigate School [low] (+1 DOOM)", "Go to Library", "Go to Schoolyard"]

    def test_library_gives_a_spell_or_exp_and_cant_be_left_before(self):
        state = game()
        play(state, "Go to Library")
        assert texts(state)[:2] == ["Study old tomes (+3 DOOM)", "Make notes (+2 DOOM)"]       # no "Leave" yet
        play(state, "Study old tomes")
        assert len(state.character.spells) == 1 and stats(state)[2] == 3
        assert texts(state)[0] == "Leave Library"                                              # now it can be left...
        play(state, "Make notes")                                                              # ... or used again
        assert state.character.exp == 5 and stats(state)[2] == 5
        play(state, "Leave Library", "Go to Library")
        assert texts(state)[0] != "Leave Library"                                              # a new visit

    def test_school_nurse_heals_minor_injuries_for_3_doom(self):
        state = game(injuries=[Injury(1, "Cut"), Injury(2, "Broken arm")])
        state.city_planning_open = True
        state.toggle_sub_location(SCHOOLYARD); state.toggle_sub_location(NURSE)
        state.close_city_planning()
        play(state, "Go to School nurse")
        assert stats(state)[2] == 3 and [i.name for i in state.character.injuries] == ["Broken arm"]

    def test_history_club_fourth_purchase_kills(self):
        state = game(funds=20)
        state.city_planning_open = True
        state.toggle_sub_location(SCHOOLYARD); state.toggle_sub_location(CLUB)
        state.close_city_planning()
        play(state, "Go to History club")
        assert stats(state)[2] == 1
        play(state, "Buy Club spell", "Buy Club perk", "Buy Club item")
        assert not state.is_over and state.character.funds == 14
        play(state, "Buy Club spell")
        assert state.end_reason == "death"

    def test_schoolyard_gives_a_random_student(self):
        names = set()
        for seed in range(40):
            state = game(seed=seed)
            play(state, "Go to Schoolyard", "Recruit a student")
            names.add(state.character.allies[0].name)
        assert len(names) == 4
