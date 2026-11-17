#!/usr/bin/env python3
"""
MeridianPay - online banking portal (Web challenge: predictable reset tokens, Hard)

Looks like an ordinary banking login with a "forgot password" flow. The flaw is
in how reset tokens are generated:

    token = sha256(f"{email}:{int(time.time())}").hexdigest()[:20]

There is no secret and no randomness - only the (known) email and the current
second. An attacker requests a reset for the admin, reads the server clock from
the HTTP Date header, recomputes the token for a small time window, and resets
the admin's password without ever seeing the email. Logging in as admin reveals
the flag.

State is in-memory and mutable (passwords/tokens change), so run ONE worker:
    gunicorn -b 0.0.0.0:8006 -w 1 --threads 8 app:app
"""
import hashlib
import os
import secrets
import time

from flask import (Flask, redirect, render_template, request, session, url_for)

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", secrets.token_hex(16))
FLAG = os.environ.get("FLAG", "flag{test_flag_set_FLAG_env_var}")

ADMIN_EMAIL = "treasury.ops@meridianpay.example"

# email -> account
USERS = {
    ADMIN_EMAIL: {"name": "Treasury Operations", "password": secrets.token_hex(12),
                  "admin": True, "balance": "KES 48,120,540.00"},
    "james.mureithi@gmail.com": {"name": "James Mureithi",
                  "password": "Passw0rd!", "admin": False, "balance": "KES 86,210.55"},
}
RESET_WINDOW = 180        # seconds a predicted token stays usable after a reset request
RESETS = {}               # email -> unix time until which resets are accepted


def token_at(email, second):
    # VULNERABLE: predictable - no secret, no randomness, just email + the second.
    return hashlib.sha256(f"{email}:{int(second)}".encode()).hexdigest()[:20]


def make_reset_token(email):
    return token_at(email, int(time.time()))


@app.route("/")
def index():
    if session.get("email"):
        return redirect(url_for("dashboard"))
    return redirect(url_for("login"))


@app.route("/login", methods=["GET", "POST"])
def login():
    error = None
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        pw = request.form.get("password", "")
        u = USERS.get(email)
        if u and pw == u["password"]:
            session["email"] = email
            return redirect(url_for("dashboard"))
        error = "Incorrect email or password."
    return render_template("login.html", error=error)


@app.route("/forgot", methods=["GET", "POST"])
def forgot():
    sent = False
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        # Always claims success (no user enumeration), and opens a reset window if
        # the account is real. Multiple requests just extend the window, so
        # concurrent players never invalidate each other's token.
        if email in USERS:
            RESETS[email] = time.time() + RESET_WINDOW
        sent = True
    return render_template("forgot.html", sent=sent)


@app.route("/reset", methods=["GET", "POST"])
def reset():
    msg = None
    ok = False
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        token = request.form.get("token", "").strip()
        newpw = request.form.get("password", "")
        now = int(time.time())
        active = RESETS.get(email, 0) > time.time()      # a reset was requested recently
        # The token is still predictable; we just accept any token valid for a
        # second inside the window instead of one shared stored value, so
        # concurrent players each succeed with their own predicted token.
        valid = active and any(
            secrets.compare_digest(token_at(email, t), token)
            for t in range(now - RESET_WINDOW, now + 2))
        if not newpw or len(newpw) < 4:
            msg = "Choose a password of at least 4 characters."
        elif valid:
            USERS[email]["password"] = newpw
            ok = True
            msg = "Password updated. You can sign in now."
        else:
            msg = "Invalid or expired reset link."
    return render_template("reset.html", msg=msg, ok=ok,
                           email=request.values.get("email", ""),
                           token=request.values.get("token", ""))


@app.route("/dashboard")
def dashboard():
    email = session.get("email")
    if not email:
        return redirect(url_for("login"))
    u = USERS[email]
    return render_template("dashboard.html", u=u, email=email,
                           flag=FLAG if u["admin"] else None)


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8006, threaded=True)
