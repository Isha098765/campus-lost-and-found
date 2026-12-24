"""Turns form text into checked Python values."""
import re
from datetime import date

from .matching import CATEGORIES, COLOURS, PLACES


def text(form, field, label, max_length=100, required=True):
    value = form.get(field, "").strip()
    if required and not value:
        raise ValueError(f"{label} is required.")
    if len(value) > max_length:
        raise ValueError(f"{label} must be at most {max_length} characters.")
    return value


def choice(form, field, label, options):
    value = form.get(field, "")
    if value not in options:
        raise ValueError(f"Choose a {label} from the list.")
    return value


def email(form, domain=""):
    value = text(form, "email", "Email", 190).lower()
    if not re.fullmatch(r"[^@\s]+@[^@\s]+", value):
        raise ValueError("Enter a valid email address.")
    if domain and not value.endswith("@" + domain):
        raise ValueError(f"Use your @{domain} email address.")
    return value


def phone(form):
    value = re.sub(r"[\s-]", "", form.get("phone", ""))
    if not re.fullmatch(r"\+?\d{10,14}", value):
        raise ValueError("Enter a valid phone number.")
    return value


def read_item(form):
    kind = choice(form, "kind", "type", ["lost", "found"])
    try:
        item_date = date.fromisoformat(form.get("item_date", ""))
    except ValueError:
        raise ValueError("Enter a valid date.") from None
    if item_date > date.today():
        raise ValueError("The date can't be in the future.")
    return {
        "kind": kind,
        "title": text(form, "title", "Item name"),
        "category": choice(form, "category", "category", CATEGORIES),
        "colour": choice(form, "colour", "colour", COLOURS),
        "place": choice(form, "place", "place", PLACES),
        "item_date": item_date,
        "description": text(form, "description", "Description", 500, required=False),
        # Only a found item needs a question, to check who the owner is
        "question": text(form, "question", "Secret question", 200) if kind == "found" else None,
    }
