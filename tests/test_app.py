from datetime import date, timedelta

import pytest

from lostfound.db import fetch_all

PHONES = {"asha": "9000000001", "ravi": "9000000002", "meena": "9000000003"}


def query(app, sql):
    with app.app_context():
        return fetch_all(sql)


def item_form(**changes):
    form = {"kind": "found", "title": "Steel bottle", "category": "Bottle", "colour": "Blue",
            "place": "Library", "item_date": date.today().isoformat(), "description": "",
            "question": "What sticker is on it?"}
    return {**form, **changes}


@pytest.fixture
def user(browser):
    def make(name):
        person = browser()
        person.post("/register", {"name": name.title(), "email": f"{name}@example.com",
                                  "phone": PHONES[name], "password": "password123"})
        person.login(f"{name}@example.com")
        return person
    return make


@pytest.fixture
def found_item(app, user):
    finder = user("asha")
    finder.post("/items/new", item_form())
    return finder, query(app, "SELECT id FROM items")[0]["id"]


def test_claim_flow_shares_contacts_only_after_acceptance(app, user, found_item):
    finder, item_id = found_item
    owner = user("ravi")
    assert b"Claim sent" in owner.post(f"/items/{item_id}/claim", {"answer": "A cat"}).data
    assert PHONES["asha"].encode() not in owner.get("/items/mine").data
    page = finder.get(f"/items/{item_id}").data
    assert b"A cat" in page and PHONES["ravi"].encode() not in page

    claim_id = query(app, "SELECT id FROM claims")[0]["id"]
    assert PHONES["ravi"].encode() in finder.post(f"/claims/{claim_id}/accept").data
    assert PHONES["asha"].encode() in owner.get("/items/mine").data
    assert query(app, "SELECT status FROM items")[0]["status"] == "returned"


def test_only_one_claim_can_be_accepted(app, user, found_item):
    finder, item_id = found_item
    for name in ("ravi", "meena"):
        user(name).post(f"/items/{item_id}/claim", {"answer": "A cat"})
    first, second = [c["id"] for c in query(app, "SELECT id FROM claims ORDER BY id")]
    finder.post(f"/claims/{first}/accept")
    assert finder.post(f"/claims/{second}/accept").status_code == 400
    assert [c["status"] for c in query(app, "SELECT status FROM claims ORDER BY id")] == ["accepted", "rejected"]


def test_rejected_claim_cannot_be_accepted_and_item_stays_open(app, user, found_item):
    finder, item_id = found_item
    user("ravi").post(f"/items/{item_id}/claim", {"answer": "No idea"})
    claim_id = query(app, "SELECT id FROM claims")[0]["id"]
    finder.post(f"/claims/{claim_id}/reject")
    assert finder.post(f"/claims/{claim_id}/accept").status_code == 400
    assert query(app, "SELECT status FROM items")[0]["status"] == "open"


def test_other_students_cannot_see_answers_or_decide(app, user, found_item):
    _, item_id = found_item
    user("ravi").post(f"/items/{item_id}/claim", {"answer": "A cat"})
    stranger = user("meena")
    assert b"A cat" not in stranger.get(f"/items/{item_id}").data
    claim_id = query(app, "SELECT id FROM claims")[0]["id"]
    assert stranger.post(f"/claims/{claim_id}/accept").status_code == 403


def test_cannot_claim_twice_or_claim_own_item(app, user, found_item):
    finder, item_id = found_item
    assert finder.post(f"/items/{item_id}/claim", {"answer": "x"}).status_code == 400
    owner = user("ravi")
    owner.post(f"/items/{item_id}/claim", {"answer": "x"})
    assert b"already claimed" in owner.post(f"/items/{item_id}/claim", {"answer": "y"}).data
    assert len(query(app, "SELECT id FROM claims")) == 1


def test_lost_item_shows_matches_and_can_be_closed(app, user, found_item):
    owner = user("ravi")
    owner.post("/items/new", item_form(kind="lost", title="My bottle", question=""))
    lost_id = query(app, "SELECT id FROM items WHERE kind = 'lost'")[0]["id"]
    page = owner.get(f"/items/{lost_id}").data
    assert b"100% match" in page and b"Steel bottle" in page
    owner.post(f"/items/{lost_id}/close")
    assert b"My bottle" not in owner.get("/items").data


def test_only_the_owner_can_close_an_item(app, user):
    user("asha").post("/items/new", item_form(kind="lost"))
    item_id = query(app, "SELECT id FROM items")[0]["id"]
    assert user("ravi").post(f"/items/{item_id}/close").status_code == 403


def test_search_and_filters(user, found_item):
    finder, _ = found_item
    assert b"Steel bottle" in finder.get("/items?q=steel&kind=found&category=Bottle").data
    assert b"Steel bottle" not in finder.get("/items?kind=lost").data
    assert b"Steel bottle" not in finder.get("/items?q=%25").data


@pytest.mark.parametrize("change", [
    {"question": ""}, {"category": "Spaceship"}, {"title": " "}, {"kind": "stolen"},
    {"item_date": (date.today() + timedelta(days=1)).isoformat()}, {"item_date": "soon"}])
def test_bad_items_are_rejected(app, user, change):
    user("asha").post("/items/new", item_form(**change))
    assert query(app, "SELECT id FROM items") == ()


def test_posting_needs_login_and_csrf_token(app, browser):
    assert b"Please log in" in browser().post("/items/new", item_form()).data
    assert app.test_client().post("/login", data={}).status_code == 400


def test_college_email_rule(app, browser):
    app.config["EMAIL_DOMAIN"] = "college.edu"
    form = {"name": "A", "phone": "9000000009", "password": "password123"}
    browser().post("/register", {**form, "email": "a@college.edu.fake.com"})
    assert query(app, "SELECT id FROM users") == ()
    browser().post("/register", {**form, "email": "a@college.edu"})
    assert len(query(app, "SELECT id FROM users")) == 1


def test_user_text_is_escaped(user):
    page = user("asha").post("/items/new", item_form(title="<script>x</script>")).data
    assert b"<script>x" not in page
