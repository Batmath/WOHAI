import random

import pytest

from environment.items import Item
from environment.location import ShopLocation

STOCK = [(Item(f"Item {i}", sell_price=1), 1 + i % 3) for i in range(12)]
BOTTLE, GEM = Item("Empty bottle", sell_price=0), Item("Blue gem")


def shop():
    return ShopLocation(STOCK, discount_items=[BOTTLE, GEM], name="Shop")


def test_offer_without_duplicates_and_with_prices():
    offer = shop().restock(random.Random(0))
    assert len(offer) == 5 and len({id(item) for item, _ in offer}) == 5
    assert all(pair in STOCK for pair in offer)

def test_yakuza_card_offers_one_more_item():
    assert len(shop().restock(random.Random(0), yakuza_card=True)) == 6

def test_same_seed_same_offer_and_global_random_untouched():
    random.seed(123)
    expected = random.random()
    random.seed(123)
    a, b = shop().restock(random.Random(7)), shop().restock(random.Random(7))
    assert a == b and random.random() == expected

def test_small_stock():
    assert len(ShopLocation(STOCK[:2]).restock(random.Random(0))) == 2

def test_discount_item_doesnt_change_the_item():
    item, price = shop().draw_discount_item(random.Random(0))
    assert price == 1 and item in (BOTTLE, GEM)
    assert BOTTLE.sell_price == 0 and GEM.sell_price is None
    assert ShopLocation(STOCK).draw_discount_item(random.Random(0)) is None

@pytest.mark.parametrize("kwargs", [dict(stock=[(Item("x"), -1)]), dict(stock=STOCK, offer_size=0),
                                    dict(stock=STOCK, discount_price=-1)])
def test_refused(kwargs):
    with pytest.raises(ValueError):
        ShopLocation(**kwargs)
