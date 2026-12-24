"""Database connection and small helpers for running SQL."""
from contextlib import contextmanager

import click
import pymysql
from flask import current_app, g
from flask.cli import with_appcontext


def connect(database=True):
    config = current_app.config
    return pymysql.connect(
        host=config["DB_HOST"],
        port=config["DB_PORT"],
        user=config["DB_USER"],
        password=config["DB_PASSWORD"],
        database=config["DB_NAME"] if database else None,
        charset="utf8mb4",
        cursorclass=pymysql.cursors.DictCursor,
        autocommit=True,
    )


def get_db():
    """Return one connection per request, opened when first needed."""
    if "db" not in g:
        g.db = connect()
    return g.db


def close_db(error=None):
    connection = g.pop("db", None)
    if connection is not None:
        connection.close()


def fetch_all(sql, params=()):
    with get_db().cursor() as cursor:
        cursor.execute(sql, params)
        return cursor.fetchall()


def fetch_one(sql, params=()):
    with get_db().cursor() as cursor:
        cursor.execute(sql, params)
        return cursor.fetchone()


def execute(sql, params=()):
    """Run an INSERT or UPDATE and return the number of affected rows."""
    with get_db().cursor() as cursor:
        return cursor.execute(sql, params)


@contextmanager
def transaction():
    """Save every change inside the block, or none of them if something fails."""
    connection = get_db()
    connection.begin()
    try:
        yield
        connection.commit()
    except BaseException:
        connection.rollback()
        raise


def init_db():
    """Create the database and any missing tables. Existing data is kept."""
    name = current_app.config["DB_NAME"].replace("`", "")
    with current_app.open_resource("schema.sql", "r") as file:
        statements = [s.strip() for s in file.read().split(";") if s.strip()]
    connection = connect(database=False)
    try:
        with connection.cursor() as cursor:
            cursor.execute(f"CREATE DATABASE IF NOT EXISTS `{name}` CHARACTER SET utf8mb4")
            cursor.execute(f"USE `{name}`")
            for statement in statements:
                cursor.execute(statement)
    finally:
        connection.close()


@click.command("init-db")
@with_appcontext
def init_db_command():
    """Create the database tables."""
    init_db()
    click.echo("Database is ready.")
