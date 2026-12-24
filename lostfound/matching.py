"""Decides how likely it is that a lost item and a found item are the same."""

CATEGORIES = ["Bag", "Book", "Bottle", "Clothing", "Electronics", "ID card", "Keys", "Wallet", "Other"]
COLOURS = ["Black", "White", "Grey", "Blue", "Red", "Green", "Yellow", "Brown", "Pink", "Other"]
PLACES = ["Library", "Canteen", "Classroom", "Lab", "Auditorium", "Sports ground", "Hostel", "Parking", "Other"]

MINIMUM_SCORE = 55  # the category plus at least one more matching detail


def match_score(lost, found):
    """Return a score from 0 to 100."""
    days = (found["item_date"] - lost["item_date"]).days
    if lost["category"] != found["category"] or days < 0:
        return 0  # a different thing, or found before it was lost
    score = 40
    if lost["colour"] == found["colour"]:
        score += 25
    if lost["place"] == found["place"]:
        score += 20
    if days <= 7:
        score += 15
    return score


def find_matches(item, others):
    """Return (score, other) pairs for likely matches, best first."""
    matches = []
    for other in others:
        lost, found = (item, other) if item["kind"] == "lost" else (other, item)
        score = match_score(lost, found)
        if score >= MINIMUM_SCORE:
            matches.append((score, other))
    return sorted(matches, key=lambda match: match[0], reverse=True)
