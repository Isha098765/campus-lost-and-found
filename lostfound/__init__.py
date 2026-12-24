"""Creates and configures the Flask application."""
import os
import secrets

from dotenv import load_dotenv
from flask import Flask, abort, redirect, render_template, request, session, url_for

from . import auth, db, items


def create_app(config=None):
    load_dotenv()
    app = Flask(__name__)
    app.config.update(
        # Without SECRET_KEY, everyone is logged out when the server restarts
        SECRET_KEY=os.environ.get("SECRET_KEY") or secrets.token_hex(32),
        SESSION_COOKIE_SAMESITE="Lax",
        DB_HOST=os.environ.get("DB_HOST", "127.0.0.1"),
        DB_PORT=int(os.environ.get("DB_PORT", 3306)),
        DB_USER=os.environ.get("DB_USER", "root"),
        DB_PASSWORD=os.environ.get("DB_PASSWORD", ""),
        DB_NAME=os.environ.get("DB_NAME", "lost_and_found"),
        EMAIL_DOMAIN=os.environ.get("EMAIL_DOMAIN", "").strip().lower(),
    )
    if config:
        app.config.update(config)

    app.teardown_appcontext(db.close_db)
    app.cli.add_command(db.init_db_command)
    app.register_blueprint(auth.bp)
    app.register_blueprint(items.bp)

    @app.before_request
    def check_csrf_token():
        """Reject forms that were not submitted from our own pages."""
        if request.method == "POST":
            expected = session.get("csrf_token", "")
            received = request.form.get("csrf_token", "")
            if not expected or not secrets.compare_digest(expected.encode(), received.encode()):
                abort(400, "This form has expired. Go back, refresh the page and try again.")

    @app.context_processor
    def add_csrf_token():
        def csrf_token():
            if "csrf_token" not in session:
                session["csrf_token"] = secrets.token_hex(16)
            return session["csrf_token"]
        return {"csrf_token": csrf_token}

    @app.get("/")
    def home():
        return redirect(url_for("items.browse"))

    @app.errorhandler(400)
    @app.errorhandler(403)
    @app.errorhandler(404)
    def show_error(error):
        return render_template("error.html", error=error), error.code

    return app
