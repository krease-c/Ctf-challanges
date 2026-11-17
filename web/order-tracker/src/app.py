#!/usr/bin/env python3
"""
Northwind Order Tracker - Web challenge (Boolean-based Blind SQL Injection, Medium)

The vulnerability: /track builds its SQL by string-concatenating the `ref`
parameter. The page never echoes any queried data - it only says whether an
order was found. That boolean is the oracle: players extract the flag (stored
in another table) one character at a time.

    SELECT id FROM orders WHERE reference = '<ref>'      # <ref> injectable
    -> row found  : "Your order is on its way."
    -> no row     : "No order matches that reference."

The flag lives in app_config(key='recovery_flag', val=FLAG). There is no
direct output path, so only blind extraction works.

Run: FLAG='flag{...}' gunicorn -b 0.0.0.0:8002 app:app
"""
import os
import sqlite3

from flask import Flask, render_template, request

app = Flask(__name__)
FLAG = os.environ.get("FLAG", "flag{test_flag_set_FLAG_env_var}")

# Build a fresh in-memory-style DB on disk (tmpfs) at startup so the flag is
# injected from the environment and never lives in source control.
DB_PATH = os.environ.get("DB_PATH", "/tmp/tracker.db")


def init_db():
    con = sqlite3.connect(DB_PATH)
    c = con.cursor()
    c.executescript("""
        DROP TABLE IF EXISTS orders;
        DROP TABLE IF EXISTS app_config;
        CREATE TABLE orders (id INTEGER PRIMARY KEY, reference TEXT, status TEXT);
        CREATE TABLE app_config (key TEXT, val TEXT);
    """)
    c.executemany("INSERT INTO orders (reference, status) VALUES (?,?)", [
        ("NW-5A91C2", "packed"),
        ("NW-7F30BB", "shipped"),
        ("NW-1C8E40", "delivered"),
        ("NW-9920AD", "processing"),
        ("NW-44B7E1", "shipped"),
    ])
    c.execute("INSERT INTO app_config (key, val) VALUES ('schema_version', '7')")
    c.execute("INSERT INTO app_config (key, val) VALUES ('recovery_flag', ?)", (FLAG,))
    con.commit()
    con.close()


@app.route("/", methods=["GET"])
def index():
    return render_template("index.html", result=None, ref="")


@app.route("/track", methods=["GET"])
def track():
    ref = request.args.get("ref", "")
    result = None
    if ref:
        con = sqlite3.connect(DB_PATH)
        try:
            # --- VULNERABILITY: ref concatenated straight into the query ---
            query = "SELECT id FROM orders WHERE reference = '%s'" % ref
            row = con.execute(query).fetchone()
            # Only a boolean leaks: found vs not found. No queried data echoed.
            result = "found" if row else "notfound"
        except Exception:
            # Malformed injection -> generic failure (no SQL errors leaked).
            result = "notfound"
        finally:
            con.close()
    return render_template("index.html", result=result, ref=ref)


init_db()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8002)
