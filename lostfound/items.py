"""Posting items, finding matches and claiming found items."""
from datetime import date

import pymysql
from flask import Blueprint, abort, flash, redirect, render_template, request, session, url_for

from . import forms
from .auth import login_required
from .db import execute, fetch_all, fetch_one, transaction
from .matching import CATEGORIES, COLOURS, PLACES, find_matches

bp = Blueprint("items", __name__)


def get_item(item_id):
    item = fetch_one("SELECT * FROM items WHERE id = %s", (item_id,))
    if item is None:
        abort(404)
    return item


@bp.get("/items")
def browse():
    sql, params = "SELECT * FROM items WHERE status = 'open'", []
    kind, category = request.args.get("kind", ""), request.args.get("category", "")
    search = request.args.get("q", "").strip()
    if kind in ("lost", "found"):
        sql += " AND kind = %s"
        params.append(kind)
    if category in CATEGORIES:
        sql += " AND category = %s"
        params.append(category)
    if search:
        sql += " AND (LOCATE(%s, title) OR LOCATE(%s, description))"
        params += [search, search]
    items = fetch_all(sql + " ORDER BY item_date DESC, id DESC LIMIT 100", params)
    return render_template("browse.html", items=items, categories=CATEGORIES)


@bp.route("/items/new", methods=["GET", "POST"])
@login_required
def new():
    if request.method == "POST":
        try:
            item = forms.read_item(request.form)
            execute(
                "INSERT INTO items (user_id, kind, title, category, colour, place, item_date,"
                " description, question) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)",
                (session["user_id"], *item.values()),
            )
            flash("Item posted. Likely matches are shown on its page.")
            return redirect(url_for("items.mine"))
        except ValueError as error:
            flash(str(error), "error")
    return render_template("new_item.html", categories=CATEGORIES, colours=COLOURS,
                           places=PLACES, today=date.today())


@bp.get("/items/mine")
@login_required
def mine():
    items = fetch_all(
        "SELECT i.*, COALESCE(SUM(c.status = 'pending'), 0) AS pending"
        " FROM items i LEFT JOIN claims c ON c.item_id = i.id"
        " WHERE i.user_id = %s GROUP BY i.id ORDER BY i.id DESC",
        (session["user_id"],),
    )
    # The finder's contact details appear only once the claim is accepted
    claims = fetch_all(
        "SELECT c.status, i.id AS item_id, i.title,"
        " IF(c.status = 'accepted', u.name, NULL) AS finder,"
        " IF(c.status = 'accepted', u.phone, NULL) AS phone"
        " FROM claims c JOIN items i ON i.id = c.item_id JOIN users u ON u.id = i.user_id"
        " WHERE c.user_id = %s ORDER BY c.id DESC",
        (session["user_id"],),
    )
    return render_template("mine.html", items=items, claims=claims)


@bp.get("/items/<int:item_id>")
def detail(item_id):
    item = get_item(item_id)
    user_id = session.get("user_id")
    is_owner = item["user_id"] == user_id
    matches, claims, my_claim = [], [], None
    if is_owner:
        if item["status"] == "open":
            others = fetch_all(
                "SELECT * FROM items WHERE status = 'open' AND kind <> %s AND category = %s AND user_id <> %s",
                (item["kind"], item["category"], user_id),
            )
            matches = find_matches(item, others)
        claims = fetch_all(
            "SELECT c.*, u.name, IF(c.status = 'accepted', u.phone, NULL) AS phone"
            " FROM claims c JOIN users u ON u.id = c.user_id WHERE c.item_id = %s ORDER BY c.id",
            (item_id,),
        )
    elif user_id:
        my_claim = fetch_one("SELECT * FROM claims WHERE item_id = %s AND user_id = %s", (item_id, user_id))
    return render_template("detail.html", item=item, is_owner=is_owner, matches=matches,
                           claims=claims, my_claim=my_claim)


@bp.post("/items/<int:item_id>/claim")
@login_required
def claim(item_id):
    item = get_item(item_id)
    if item["kind"] != "found" or item["status"] != "open" or item["user_id"] == session["user_id"]:
        abort(400, "This item can't be claimed.")
    try:
        answer = forms.text(request.form, "answer", "Your answer", 300)
        execute("INSERT INTO claims (item_id, user_id, answer) VALUES (%s, %s, %s)",
                (item_id, session["user_id"], answer))
        flash("Claim sent. The finder will check your answer.")
    except ValueError as error:
        flash(str(error), "error")
    except pymysql.err.IntegrityError:
        flash("You have already claimed this item.", "error")
    return redirect(url_for("items.detail", item_id=item_id))


@bp.post("/claims/<int:claim_id>/<any(accept, reject):decision>")
@login_required
def decide(claim_id, decision):
    row = fetch_one(
        "SELECT c.item_id, i.user_id FROM claims c JOIN items i ON i.id = c.item_id WHERE c.id = %s",
        (claim_id,),
    )
    if row is None:
        abort(404)
    if row["user_id"] != session["user_id"]:
        abort(403)
    item_id = row["item_id"]
    if decision == "reject":
        execute("UPDATE claims SET status = 'rejected' WHERE id = %s AND status = 'pending'", (claim_id,))
    else:
        with transaction():
            # Closing the item first means only one claim can ever be accepted
            closed = execute("UPDATE items SET status = 'returned' WHERE id = %s AND status = 'open'", (item_id,))
            accepted = closed and execute(
                "UPDATE claims SET status = 'accepted' WHERE id = %s AND status = 'pending'", (claim_id,))
            if not accepted:
                abort(400, "This claim can't be accepted any more.")
            execute("UPDATE claims SET status = 'rejected' WHERE item_id = %s AND status = 'pending'", (item_id,))
        flash("Claim accepted. You can now see each other's contact details.")
    return redirect(url_for("items.detail", item_id=item_id))


@bp.post("/items/<int:item_id>/close")
@login_required
def close(item_id):
    """Let a student mark their own lost item as recovered."""
    item = get_item(item_id)
    if item["user_id"] != session["user_id"]:
        abort(403)
    if item["kind"] != "lost":
        abort(400, "Accept a claim to close a found item.")
    execute("UPDATE items SET status = 'returned' WHERE id = %s", (item_id,))
    flash("Marked as recovered.")
    return redirect(url_for("items.mine"))
