#!/usr/bin/env python3
"""
Northwind Payroll Portal - Web challenge (Broken Access Control, Easy)

The vulnerability: /payslip trusts the client-supplied hidden form field
`account_id` to decide whose payslip to return, and only checks that the
requester is logged in - never that the account belongs to them (IDOR via a
weak ownership check). A logged-in employee can read anyone's payslip,
including the CEO's, which carries the flag.

The CEO's account id (EXEC-0001) is discoverable on the staff directory page.

Run: FLAG='flag{...}' gunicorn -b 0.0.0.0:8001 app:app
"""
import os

from flask import (Flask, redirect, render_template, request, session, url_for)

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "northwind-portal-session-key")

FLAG = os.environ.get("FLAG", "flag{test_flag_set_FLAG_env_var}")

# Demo credentials shown on the login page (the player's own account).
DEMO_USER = "emp2041"
DEMO_PASS = "Payroll#2026"

# account_id -> record. Only EXEC-0001's payslip holds the flag.
ACCOUNTS = {
    "EMP-2041": {
        "name": "Samuel Kiptoo", "title": "Software Engineer II", "login": DEMO_USER,
        "payslip": {"period": "October 2026", "gross": "KES 412,000",
                    "net": "KES 311,540", "note": "Overtime x12h included."},
    },
    "EMP-2042": {
        "name": "Diana Wanjiru", "title": "Software Engineer II", "login": "emp2042",
        "payslip": {"period": "October 2026", "gross": "KES 405,000",
                    "net": "KES 306,210", "note": "Standard."},
    },
    "EMP-2098": {
        "name": "Peter Omondi", "title": "Support Lead", "login": "emp2098",
        "payslip": {"period": "October 2026", "gross": "KES 358,000",
                    "net": "KES 272,900", "note": "On-call allowance added."},
    },
    "HR-1120": {
        "name": "Amina Otieno", "title": "HR Business Partner", "login": "hr1120",
        "payslip": {"period": "October 2026", "gross": "KES 520,000",
                    "net": "KES 388,600", "note": "Standard."},
    },
    "EXEC-0001": {
        "name": "Grace Mwangi", "title": "Chief Executive Officer", "login": "gmwangi",
        "payslip": {"period": "October 2026", "gross": "KES 3,900,000",
                    "net": "KES 2,730,000",
                    "note": "Board-approved retention bonus. Portal recovery code: " + FLAG},
    },
}


def current():
    return session.get("account_id")


@app.route("/")
def index():
    if not current():
        return redirect(url_for("login"))
    return redirect(url_for("portal"))


@app.route("/login", methods=["GET", "POST"])
def login():
    error = None
    if request.method == "POST":
        if request.form.get("username") == DEMO_USER and request.form.get("password") == DEMO_PASS:
            session["account_id"] = "EMP-2041"
            return redirect(url_for("portal"))
        error = "Invalid credentials."
    return render_template("login.html", error=error, demo_user=DEMO_USER, demo_pass=DEMO_PASS)


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/portal")
def portal():
    acc = current()
    if not acc:
        return redirect(url_for("login"))
    return render_template("portal.html", acc=acc, me=ACCOUNTS[acc])


@app.route("/directory")
def directory():
    if not current():
        return redirect(url_for("login"))
    people = [{"id": aid, "name": r["name"], "title": r["title"]}
              for aid, r in ACCOUNTS.items()]
    return render_template("directory.html", people=people)


@app.route("/payslip", methods=["POST"])
def payslip():
    # --- auth check: are you logged in? ---
    if not current():
        return redirect(url_for("login"))
    # --- VULNERABILITY: trusts the submitted account_id, not the session ---
    account_id = request.form.get("account_id", "")
    record = ACCOUNTS.get(account_id)
    if not record:
        return render_template("error.html", msg="No payslip found for that account."), 404
    return render_template("payslip.html", acc=account_id, rec=record)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8001)
