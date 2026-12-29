import pytest

from environment.character import Character
from environment.conditions import Perk
from environment.gamestate import GameState
from environment.items import Item
from environment.location import Location, ShopLocation
from environment.modifiers import stat_change
from environment.status import ConditionsUnmet, Rule, Status
from environment.types import BLACK_MARKET, StatName, Stats, Trigger

STOCK = [(Item(f"Item {i}", sell_price=1), 1 + i % 3) for i in range(12)]
BOTTLE, GEM = Item("Empty bottle", sell_price=0), Item("Blue gem")


def shop(**kw):
    return ShopLocation(STOCK, discount_items=[BOTTLE, GEM], name="Shop", **kw)

def yakuza_card():
    return Perk("Yakuza Card", tags={BLACK_MARKET})

def inside(place, funds=10, seed=0, **kw):
    state = GameState(Character(Stats(STA=8, REA=8), funds=funds, **kw), seed=seed)
    state.visit(place)
    return state

def names(objects):
    return [obj.name for obj in objects]

def price_rule(amount, condition=None):
    def change(state):
        state.context.amount += amount
    return Rule(Trigger.BEFORE_PRICE, change, condition)


class TestOffer:
    def test_five_different_items_at_their_price(self):
        place = shop()
        offer = place.visible_offer(inside(place))
        assert len({item.name for item, _ in offer}) == 5 and all(pair in STOCK for pair in offer)

    def test_hidden_item_only_seen_with_the_card(self):
        place = shop()
        for seed in range(20):
            without, with_card = inside(place, seed=seed), inside(place, seed=seed, perks=[yakuza_card()])
            seen, all_items = place.visible_offer(without), place.visible_offer(with_card)
            assert len(seen) == 5 and len(all_items) == 6 and all_items[:5] == seen      # one more, at the bottom
            with pytest.raises(ValueError):
                place.buy(without, all_items[5][0])
            place.buy(with_card, all_items[5][0])

    def test_card_gained_during_the_visit_shows_the_hidden_item(self):
        place = shop()
        state = inside(place)
        state.gain(yakuza_card())
        assert len(place.visible_offer(state)) == 6

    def test_vending_machine_never_changes(self):
        machine = ShopLocation(STOCK[:4], offer_size=4, reroll_doom=None, hidden_item=False)
        state = inside(machine, perks=[yakuza_card()])
        assert {item.name for item, _ in machine.visible_offer(state)} == set(names(item for item, _ in STOCK[:4]))
        with pytest.raises(ConditionsUnmet):
            machine.reroll(state)

    def test_runs_dont_share_their_offer(self):
        place = shop()
        a, b = inside(place, seed=1), inside(place, seed=1)
        before = place.visible_offer(b)
        assert place.visible_offer(a) == before                      # same seed, same offer
        place.reroll(a)
        assert place.visible_offer(b) == before


class TestBuying:
    def test_buying_an_item_leaves_the_shop(self):
        place = shop()
        downtown = Location(name="Downtown", sub_locations=[place])
        state = inside(place)
        (item, price), (other, _) = place.visible_offer(state)[:2]
        place.buy(state, item)
        c = state.character
        assert c.funds == 10 - price and names(c.inventory) == [item.name] and c.inventory[0] is not item
        assert state.location is downtown
        with pytest.raises(ConditionsUnmet):
            place.buy(state, other)

    def test_new_offer_at_each_visit_even_without_buying(self):
        place = shop()
        state = inside(place)
        offers = []
        for _ in range(5):
            state.visit(place)
            offers.append(names(item for item, _ in place.visible_offer(state)))
        assert len({tuple(offer) for offer in offers}) > 1

    def test_not_enough_funds(self):
        place = shop()
        state = inside(place, funds=0)
        for action in (lambda: place.buy(state, place.visible_offer(state)[0][0]), lambda: place.buy_discount(state)):
            with pytest.raises(ConditionsUnmet):
                action()
        assert state.character.funds == 0 and state.character.inventory == [] and state.location is place

    def test_discount_items_have_no_limit(self):
        place = shop()
        state = inside(place)
        funds = state.character.funds
        got = {place.buy_discount(state).name for _ in range(funds)}
        assert state.character.funds == 0 and got == {"Empty bottle", "Blue gem"}
        with pytest.raises(ConditionsUnmet):
            place_without = ShopLocation(STOCK)
            place_without.buy_discount(inside(place_without))

    def test_outside_the_shop(self):
        place = shop()
        state = inside(place)
        state.visit(Location(name="Street"))
        for action in (lambda: place.visible_offer(state), lambda: place.reroll(state), lambda: place.buy_discount(state)):
            with pytest.raises(ConditionsUnmet):
                action()


class TestReroll:
    def test_entering_costs_4_doom_and_each_reroll_3(self):
        place = shop(visit_cost=[stat_change(4, StatName.DOOM)])
        state = inside(place)
        first = place.visible_offer(state)
        place.reroll(state); place.reroll(state)
        assert state.character.current_stats.DOOM == 10 and place.visible_offer(state) != first

    def test_reroll_at_the_limit_ends_the_run(self):
        place = shop()
        state = inside(place)
        state.character.change_stat(StatName.DOOM, 98)
        place.reroll(state)
        assert state.end_reason == "doom"


class TestPrices:
    def test_town_status_and_difficulty_add_up(self):
        place = shop()
        state = inside(place)
        normal = [price for _, price in place.visible_offer(state)]
        state.add_town_status(Status("Price Hike", rules=[price_rule(1)]))
        state.add_town_status(Status("Hardest difficulty", rules=[price_rule(1)]))
        assert [price for _, price in place.visible_offer(state)] == [price + 2 for price in normal]
        place.buy_discount(state)
        assert state.character.funds == 10 - 3

    def test_perk_lowering_prices_except_those_at_one(self):
        tattoo = Perk("Tattoo", rules=[price_rule(-1, lambda s: s.context.base > 1)])
        place = shop()
        state = inside(place, perks=[tattoo])
        base = {item.name: price for item, price in STOCK}
        for item, price in place.visible_offer(state):
            assert price == max(1, base[item.name] - 1)

    @pytest.mark.parametrize("kwargs", [dict(stock=[(Item("x"), -1)]), dict(stock=STOCK, offer_size=0),
                                        dict(stock=STOCK, discount_price=-1)])
    def test_refused(self, kwargs):
        with pytest.raises(ValueError):
            ShopLocation(**kwargs)
