from datetime import date

import pytest

from lostfound.matching import find_matches, match_score

LOST = {"kind": "lost", "category": "Bottle", "colour": "Blue", "place": "Library", "item_date": date(2027, 1, 10)}
FOUND = {**LOST, "kind": "found", "item_date": date(2027, 1, 11)}


@pytest.mark.parametrize("change,score", [
    ({}, 100),
    ({"place": "Canteen"}, 80),
    ({"colour": "Red"}, 75),
    ({"item_date": date(2027, 1, 17)}, 100),
    ({"item_date": date(2027, 1, 18)}, 85),
    ({"category": "Bag"}, 0),
    ({"item_date": date(2027, 1, 9)}, 0),
])
def test_match_score(change, score):
    assert match_score(LOST, {**FOUND, **change}) == score


def test_matches_are_sorted_and_weak_ones_are_left_out():
    good, best = {**FOUND, "place": "Lab"}, FOUND
    weak = {**FOUND, "colour": "Red", "place": "Lab", "item_date": date(2027, 2, 20)}
    assert find_matches(LOST, [weak, good, best]) == [(100, best), (80, good)]


def test_matching_works_from_the_found_item_too():
    assert find_matches(FOUND, [LOST]) == [(100, LOST)]
