#!/usr/bin/env python3
"""
Northwind Rewards - points store (Web challenge: Race Condition / TOCTOU, Hard)

Presented as an ordinary rewards storefront. The vulnerability is hidden in the
normal "apply promo code" flow: /promo checks whether the member has already
redeemed the code, then credits points in a separate later step with no lock
(TOCTOU). Redeeming the welcome promo once tops the balance at 3,000; the
Platinum reward costs 10,000, so it is reachable only by applying the promo many
times concurrently (double-spend), after which checkout issues the reward's
redemption code - the flag.

State is per-member (cookie) and in-memory, so run ONE worker, many threads:
    gunicorn -b 0.0.0.0:8004 -w 1 --threads 24 --worker-class gthread app:app
"""
import os
import time
import uuid

from flask import Flask, make_response, render_template, request

app = Flask(__name__)
FLAG = os.environ.get("FLAG", "flag{test_flag_set_FLAG_env_var}")

PROMO_CODE = "WELCOME2026"
PROMO_VALUE = 1000
START_POINTS = 2000

CATALOG = [
    {"id": "airtime-500",  "name": "500 Airtime Top-up",     "cost": 500,
     "blurb": "Instant mobile airtime, any network."},
    {"id": "data-2gb",     "name": "2 GB Data Bundle",       "cost": 1500,
     "blurb": "Valid 30 days nationwide."},
    {"id": "giftcard-5k",  "name": "KES 5,000 Gift Card",    "cost": 5000,
     "blurb": "Redeemable at 40+ partner stores."},
    {"id": "platinum",     "name": "Platinum Mystery Reward","cost": 10000,
     "blurb": "Our most exclusive members-only drop.", "premium": True},
]
ITEMS = {i["id"]: i for i in CATALOG}


def dummy_code(item_id):
    return "NW-" + item_id.split("-")[0].upper() + "-" + uuid.uuid4().hex[:8].upper()


MEMBERS = {}
MEMBER_TTL = 3600          # drop idle members after 1h
MAX_MEMBERS = 5000         # bound memory over a long event


def prune_members():
    now = time.time()
    for sid in [s for s, m in MEMBERS.items() if now - m.get("seen", now) > MEMBER_TTL]:
        MEMBERS.pop(sid, None)
    if len(MEMBERS) > MAX_MEMBERS:
        for sid in sorted(MEMBERS, key=lambda s: MEMBERS[s].get("seen", 0))[:len(MEMBERS) - MAX_MEMBERS]:
            MEMBERS.pop(sid, None)


def get_member():
    sid = request.cookies.get("sid")
    if not sid or sid not in MEMBERS:
        return None, None
    return sid, MEMBERS[sid]


def ensure_member(resp_needed=True):
    sid, m = get_member()
    created = False
    if m is None:
        prune_members()
        sid = uuid.uuid4().hex
        MEMBERS[sid] = {"points": START_POINTS, "promo_used": False, "seen": time.time()}
        m = MEMBERS[sid]
        created = True
    m["seen"] = time.time()
    return sid, m, created


def dashboard(message=None, tone="info", code=600):
    sid, m, created = ensure_member()
    html = render_template("store.html", member=m, catalog=CATALOG,
                           message=message, tone=tone)
    resp = make_response(html, code if message else 200)
    resp.set_cookie("sid", sid, httponly=True, samesite="Lax")
    return resp


@app.route("/")
def index():
    return dashboard()


@app.route("/promo", methods=["POST"])
def promo():
    sid, m, _ = ensure_member()
    code = request.form.get("code", "").strip()
    if code != PROMO_CODE:
        return dashboard("That promo code isn't valid.", "bad", 400)

    # time-of-CHECK: has this member already redeemed the welcome promo?
    if m["promo_used"]:
        return dashboard("You've already redeemed this promo code.", "bad", 409)

    # a real app verifies + records the redemption against the DB here; that
    # round-trip is a window, and no lock is held across it.
    time.sleep(0.05)

    # time-of-USE: credit the points and mark the promo redeemed.
    m["points"] += PROMO_VALUE
    m["promo_used"] = True
    return dashboard(f"Promo applied. {PROMO_VALUE} points added.", "good")


@app.route("/checkout", methods=["POST"])
def checkout():
    sid, m, _ = ensure_member()
    item = ITEMS.get(request.form.get("item", ""))
    if not item:
        return dashboard("That reward is no longer available.", "bad", 404)
    if m["points"] < item["cost"]:
        return dashboard(f"You need {item['cost']} points for {item['name']}; "
                         f"you have {m['points']}.", "bad", 402)
    m["points"] -= item["cost"]
    code = FLAG if item.get("premium") else dummy_code(item["id"])
    sid2, _, _ = ensure_member()
    resp = make_response(render_template("order.html", item=item, code=code,
                                         points=m["points"]))
    resp.set_cookie("sid", sid, httponly=True, samesite="Lax")
    return resp


@app.route("/reset")
def reset():
    # start a fresh demo membership (also happens automatically with a new cookie)
    prune_members()
    sid = uuid.uuid4().hex
    MEMBERS[sid] = {"points": START_POINTS, "promo_used": False, "seen": time.time()}
    resp = make_response(render_template("store.html", member=MEMBERS[sid],
                                         catalog=CATALOG, message=None, tone="info"))
    resp.set_cookie("sid", sid, httponly=True, samesite="Lax")
    return resp


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8004, threaded=True)
