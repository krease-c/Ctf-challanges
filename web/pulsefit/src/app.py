#!/usr/bin/env python3
"""
PulseFit - fitness app GraphQL backend (Web challenge: GraphQL abuse, Medium)

Presented as a normal fitness dashboard. The web UI calls /graphql with a demo
member's bearer token and only ever asks for `me` and `workouts`. Two realistic
misconfigurations make the flag reachable:

  1. Introspection is enabled in production, so the full schema (including a
     `user(id)` query and a sensitive `recoveryToken` field the UI never uses)
     can be discovered.
  2. The `user(id)` resolver has no object-level authorization - any logged-in
     member can fetch any user, including the coach/admin whose recoveryToken is
     the flag (broken access control / IDOR over GraphQL).

Run: FLAG='flag{...}' gunicorn -b 0.0.0.0:8005 app:app
"""
import os

from ariadne import QueryType, graphql_sync, make_executable_schema
from ariadne.explorer import ExplorerGraphiQL
from flask import Flask, jsonify, render_template, request

FLAG = os.environ.get("FLAG", "flag{test_flag_set_FLAG_env_var}")

# --- fake data ---------------------------------------------------------------
USERS = {
    "1": {"id": "1", "username": "coach_amina", "email": "amina@pulsefit.example",
          "role": "admin", "recoveryToken": FLAG},
    "7": {"id": "7", "username": "sam_k", "email": "sam.k@pulsefit.example",
          "role": "member", "recoveryToken": "RT-member-7-7a1c9e"},
    "8": {"id": "8", "username": "diana_w", "email": "diana.w@pulsefit.example",
          "role": "member", "recoveryToken": "RT-member-8-3b9f21"},
}
WORKOUTS = {
    "7": [{"id": "w1", "title": "Morning 5k", "minutes": 28},
          {"id": "w2", "title": "Upper body", "minutes": 45}],
}
# token -> user id. The demo token is embedded in the dashboard JS (realistic SPA).
TOKENS = {"pf_demo_6f3a9c21b74e": "7"}

type_defs = """
    type Query {
        me: User
        user(id: ID!): User
        workouts: [Workout!]!
    }
    type User {
        id: ID!
        username: String!
        email: String!
        role: String!
        recoveryToken: String
    }
    type Workout {
        id: ID!
        title: String!
        minutes: Int!
    }
"""

query = QueryType()


def current_user_id(ctx_request):
    auth = ctx_request.headers.get("Authorization", "")
    token = auth[7:] if auth.lower().startswith("bearer ") else ""
    return TOKENS.get(token)


@query.field("me")
def resolve_me(_, info):
    uid = current_user_id(info.context)
    return USERS.get(uid)


@query.field("workouts")
def resolve_workouts(_, info):
    uid = current_user_id(info.context)
    return WORKOUTS.get(uid, [])


@query.field("user")
def resolve_user(_, info, id):
    # Requires a valid session... but never checks that `id` is the caller's own.
    if not current_user_id(info.context):
        return None
    return USERS.get(id)            # <-- broken object-level authorization


schema = make_executable_schema(type_defs, query)  # introspection ON by default
explorer_html = ExplorerGraphiQL().html(None)

app = Flask(__name__)


@app.route("/")
def index():
    return render_template("index.html", token=list(TOKENS)[0])


@app.route("/graphql", methods=["GET"])
def graphql_explorer():
    return explorer_html, 200


@app.route("/graphql", methods=["POST"])
def graphql_server():
    data = request.get_json()
    success, result = graphql_sync(schema, data, context_value=request,
                                   introspection=True)
    return jsonify(result), (200 if success else 400)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8005)
