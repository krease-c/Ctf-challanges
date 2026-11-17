#!/usr/bin/env python3
"""
DevConf Badge Forge - Web challenge (Server-Side Template Injection, Medium)

The vulnerability: the "badge message" field is rendered with
render_template_string, so a user-supplied Jinja2 template is evaluated on the
server (SSTI). A keyword blacklist blocks the laziest payloads (config, os,
popen, class/subclass traversal, request, self), so the intended solution is a
clean Jinja builtins file-read gadget that reads the flag file.

Flag is written to /tmp/flag.txt at startup from the FLAG env var.

Run: FLAG='flag{...}' gunicorn -b 0.0.0.0:8003 app:app
"""
import os

from flask import Flask, render_template, render_template_string, request

app = Flask(__name__)
FLAG_PATH = os.environ.get("FLAG_PATH", "/tmp/flag.txt")

# Write the flag to a file the SSTI must read (keeps it out of app.config), then
# make it read-only so a malicious player's template (SSTI ~= code execution)
# can't truncate or delete it and grief everyone else. 'os' is blocked in the
# user filter, and 0444 blocks open(...,'w'), so the file survives attacks.
def _init_flag():
    try:
        with open(FLAG_PATH, "w") as _f:
            _f.write(os.environ.get("FLAG", "flag{test_flag_set_FLAG_env_var}") + "\n")
        os.chmod(FLAG_PATH, 0o444)
    except OSError:
        pass          # already written and locked by another worker


_init_flag()

DEFAULT_MSG = "Hello {{ name }}, welcome to DevConf 2026!"

# Case-insensitive substrings that are rejected before rendering.
BLOCKLIST = ["config", "request", "self", "os", "popen", "system",
             "subprocess", "import", "eval", "exec", "posix",
             "subclass", "mro"]


def blocked(tpl):
    low = tpl.lower()
    return next((w for w in BLOCKLIST if w in low), None)


@app.route("/", methods=["GET", "POST"])
def index():
    name = request.form.get("name", "Ada") or "Ada"
    message = request.form.get("message", DEFAULT_MSG) or DEFAULT_MSG
    rendered, warn = None, None
    if request.method == "POST":
        hit = blocked(message)
        if len(message) > 400:
            warn = "Badge message too long (max 400 chars)."
        elif hit:
            warn = "Badge message contains a blocked keyword: %r" % hit
        else:
            try:
                # --- VULNERABILITY: user template rendered server-side ---
                rendered = render_template_string(message, name=name)
            except Exception as e:
                warn = "Template error: %s" % e.__class__.__name__
    return render_template("index.html", name=name, message=message,
                           rendered=rendered, warn=warn)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8003)
