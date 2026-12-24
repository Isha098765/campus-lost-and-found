"""Registration, login and logout."""
import functools

import pymysql
from flask import Blueprint, current_app, flash, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

from . import forms
from .db import execute, fetch_one

bp = Blueprint("auth", __name__)


def login_required(view):
    @functools.wraps(view)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in first.")
            return redirect(url_for("auth.login"))
        return view(*args, **kwargs)
    return wrapped


@bp.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        try:
            password = request.form.get("password", "")
            if len(password) < 8:
                raise ValueError("Password must have at least 8 characters.")
            execute(
                "INSERT INTO users (name, email, phone, password_hash) VALUES (%s, %s, %s, %s)",
                (
                    forms.text(request.form, "name", "Name"),
                    forms.email(request.form, current_app.config["EMAIL_DOMAIN"]),
                    forms.phone(request.form),
                    generate_password_hash(password),
                ),
            )
            flash("Account created. Please log in.")
            return redirect(url_for("auth.login"))
        except ValueError as error:
            flash(str(error), "error")
        except pymysql.err.IntegrityError:
            flash("An account with this email already exists.", "error")
    return render_template("register.html")


@bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        user = fetch_one("SELECT * FROM users WHERE email = %s", (email,))
        if user and check_password_hash(user["password_hash"], request.form.get("password", "")):
            session.clear()
            session.update(user_id=user["id"], name=user["name"])
            return redirect(url_for("home"))
        flash("Wrong email or password.", "error")
    return render_template("login.html")


@bp.post("/logout")
def logout():
    session.clear()
    return redirect(url_for("auth.login"))
