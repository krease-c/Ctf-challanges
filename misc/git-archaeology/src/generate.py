#!/usr/bin/env python3
"""
Git Archaeology - challenge generator (Misc, Easy)

Builds dist/skyline-weather.zip: a small Python project with a realistic
Git history. The flag is a "recovery phrase" split in two:

  part 1/2 -> in a commit that was undone with `git reset --hard`. Its reflog
              and ORIG_HEAD are wiped, so it survives only as a dangling
              (unreachable) commit. Find it with `git fsck --lost-found`.
  part 2/2 -> in a forgotten `git stash`.

Noise: two authors, ~15 commits, an unmerged feature branch, and a decoy
"leaked secrets" commit with fake API keys that a quick grep will find first.
Neither part contains "flag{", so grepping for the flag format finds nothing.

Requirements: git
Usage:        python3 generate.py   (run from this folder)
"""
import os
import shutil
import subprocess
import tempfile
import zipfile
from pathlib import Path

PART1 = "g1t_n3v3r_f0rg3ts"
PART2 = "_4nyth1ng"
FLAG = "flag{" + PART1 + PART2 + "}"

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "dist" / "skyline-weather.zip"

AMINA = ("Amina Otieno", "amina.otieno@skyline.dev")
BRIAN = ("Brian Mwangi", "brian.mwangi@skyline.dev")

FILES = {
    "README.md": "# skyline-weather\n\nTiny CLI that prints the weather for a city.\n\n```\nskyline Nairobi\n```\n",
    ".gitignore": "__pycache__/\n*.pyc\n.venv/\n",
    "skyline/__init__.py": '__version__ = "0.1.0"\n',
    "skyline/cli.py": (
        "import argparse\n\nfrom skyline.api import get_weather\n\n\n"
        "def main():\n    p = argparse.ArgumentParser(prog=\"skyline\")\n"
        "    p.add_argument(\"city\")\n    args = p.parse_args()\n"
        "    w = get_weather(args.city)\n"
        "    print(f\"{args.city}: {w['temp']}C, {w['desc']}\")\n\n\n"
        "if __name__ == \"__main__\":\n    main()\n"
    ),
    "skyline/api.py": (
        "import os\n\nimport requests\n\n"
        "BASE = \"https://api.openweathermap.org/data/2.5/weather\"\n\n\n"
        "def get_weather(city):\n"
        "    r = requests.get(BASE, params={\"q\": city, \"appid\": os.environ[\"OWM_KEY\"], \"units\": \"metric\"}, timeout=10)\n"
        "    r.raise_for_status()\n    d = r.json()\n"
        "    return {\"temp\": d[\"main\"][\"temp\"], \"desc\": d[\"weather\"][0][\"description\"]}\n"
    ),
    "skyline/cache.py": (
        "import json\nimport time\nfrom pathlib import Path\n\n"
        "CACHE = Path.home() / \".cache\" / \"skyline.json\"\nTTL = 600\n\n\n"
        "def load(city):\n    if not CACHE.exists():\n        return None\n"
        "    data = json.loads(CACHE.read_text()).get(city)\n"
        "    if data and time.time() - data[\"ts\"] < TTL:\n        return data[\"value\"]\n"
        "    return None\n\n\n"
        "def save(city, value):\n    CACHE.parent.mkdir(parents=True, exist_ok=True)\n"
        "    data = json.loads(CACHE.read_text()) if CACHE.exists() else {}\n"
        "    data[city] = {\"ts\": time.time(), \"value\": value}\n"
        "    CACHE.write_text(json.dumps(data))\n"
    ),
}


def run(repo, *args, author=None, date=None, check=True):
    env = dict(os.environ)
    env.update({"GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_SYSTEM": "/dev/null"})
    if author:
        env.update({"GIT_AUTHOR_NAME": author[0], "GIT_AUTHOR_EMAIL": author[1],
                    "GIT_COMMITTER_NAME": author[0], "GIT_COMMITTER_EMAIL": author[1]})
    if date:
        env.update({"GIT_AUTHOR_DATE": date, "GIT_COMMITTER_DATE": date})
    return subprocess.run(["git", *args], cwd=repo, env=env, check=check,
                          capture_output=True, text=True).stdout


def write(repo, path, text):
    p = repo / path
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text)


def commit(repo, who, date, msg, files=None, delete=()):
    for path, text in (files or {}).items():
        write(repo, path, text)
    for path in delete:
        run(repo, "rm", "-q", path)
    run(repo, "add", "-A")
    run(repo, "commit", "-q", "-m", msg, author=who, date=date)


def build(repo: Path):
    run(repo, "init", "-q", "-b", "main")
    run(repo, "config", "core.autocrlf", "false")

    commit(repo, AMINA, "2026-08-03T09:12:00+03:00", "Initial commit",
           {k: FILES[k] for k in ("README.md", ".gitignore", "skyline/__init__.py")})
    commit(repo, AMINA, "2026-08-03T11:40:00+03:00", "Add CLI entrypoint",
           {"skyline/cli.py": FILES["skyline/cli.py"]})
    commit(repo, AMINA, "2026-08-04T10:05:00+03:00", "Add OpenWeather client",
           {"skyline/api.py": FILES["skyline/api.py"]})
    commit(repo, BRIAN, "2026-08-06T14:22:00+03:00", "Add response caching",
           {"skyline/cache.py": FILES["skyline/cache.py"]})
    commit(repo, AMINA, "2026-08-07T16:48:00+03:00", "Add dev config",
           {"config/dev.env": "OWM_KEY=3f9c2a7e81d44b0c9a6e5f1d2b7c8a90\n"
                              "SENTRY_DSN=https://a81f0c@o44120.ingest.sentry.io/552\n"
                              "AWS_ACCESS_KEY_ID=AKIAQX7RZ4M2N8WLD3PE\n"
                              "AWS_SECRET_ACCESS_KEY=kq8Zt2Lw9Vb0Xr7Yp4Nc1Md6Fs3Gh5Jj0Ka2Lb8\n"})
    commit(repo, AMINA, "2026-08-07T17:02:00+03:00", "Remove leaked secrets (keys rotated)",
           {".gitignore": FILES[".gitignore"] + "config/*.env\n"}, delete=["config/dev.env"])
    commit(repo, BRIAN, "2026-08-10T10:31:00+03:00", "Wire cache into API client",
           {"skyline/api.py": FILES["skyline/api.py"].replace(
               "import requests\n", "import requests\n\nfrom skyline import cache\n").replace(
               "def get_weather(city):\n",
               "def get_weather(city):\n    hit = cache.load(city)\n    if hit:\n        return hit\n")})
    commit(repo, BRIAN, "2026-08-11T09:15:00+03:00", "Add requirements.txt",
           {"requirements.txt": "requests==2.32.3\n"})

    # unmerged feature branch (noise)
    run(repo, "checkout", "-q", "-b", "feature/alerts")
    commit(repo, BRIAN, "2026-08-12T15:40:00+03:00", "WIP: severe weather alerts",
           {"skyline/alerts.py": "def check_alerts(city):\n    raise NotImplementedError\n"})
    commit(repo, BRIAN, "2026-08-13T11:02:00+03:00", "Alerts: parse OWM alert payload",
           {"skyline/alerts.py": "def check_alerts(payload):\n    return [a[\"event\"] for a in payload.get(\"alerts\", [])]\n"})
    run(repo, "checkout", "-q", "main")

    commit(repo, AMINA, "2026-08-14T13:20:00+03:00", "Add unit tests for cache",
           {"tests/test_cache.py": "from skyline import cache\n\n\ndef test_miss_when_empty(tmp_path, monkeypatch):\n"
                                   "    monkeypatch.setattr(cache, \"CACHE\", tmp_path / \"c.json\")\n"
                                   "    assert cache.load(\"Nairobi\") is None\n"})

    # part 1: committed, then undone with reset --hard -> dangling commit
    commit(repo, AMINA, "2026-08-15T22:47:00+03:00", "Add admin notes",
           {"docs/ADMIN_NOTES.md":
            "# Admin notes (DO NOT COMMIT)\n\n"
            "- staging box: wx-stg-02, deploy user `skyline`\n"
            "- rotate OWM key every 90 days\n"
            "- vault recovery phrase (part 1/2): " + PART1 + "\n"
            "- part 2 is with Brian\n"})
    run(repo, "reset", "-q", "--hard", "HEAD~1")

    commit(repo, AMINA, "2026-08-16T08:55:00+03:00", "Add --units flag",
           {"skyline/cli.py": FILES["skyline/cli.py"].replace(
               "    p.add_argument(\"city\")\n",
               "    p.add_argument(\"city\")\n    p.add_argument(\"--units\", default=\"metric\")\n")})
    commit(repo, BRIAN, "2026-08-18T12:10:00+03:00", "Bump version to 0.2.0",
           {"skyline/__init__.py": '__version__ = "0.2.0"\n'})
    commit(repo, AMINA, "2026-08-19T10:00:00+03:00", "README: install instructions",
           {"README.md": FILES["README.md"] + "\n## Install\n\n```\npip install -e .\n```\n"})

    # part 2: forgotten stash
    write(repo, "skyline/cache.py", FILES["skyline/cache.py"].replace(
        "def load(city):\n",
        "# TODO remove before push\n"
        "# vault recovery phrase (part 2/2): " + PART2 + "\n\n"
        "def load(city):\n    print(f\"[debug] cache lookup {city} in {CACHE}\")\n"))
    run(repo, "stash", "push", "-q", "-m", "debugging cache misses",
        author=BRIAN, date="2026-08-19T18:33:00+03:00")

    # cover tracks: wipe reflogs (except the stash's own log) and ORIG_HEAD
    git = repo / ".git"
    for p in [git / "logs" / "HEAD", git / "logs" / "refs" / "heads", git / "ORIG_HEAD",
              git / "COMMIT_EDITMSG", git / "hooks", git / "description"]:
        if p.is_dir():
            shutil.rmtree(p)
        elif p.exists():
            p.unlink()


def zip_dir(src: Path, out: Path):
    out.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(src.rglob("*")):
            info = zipfile.ZipInfo(str(f.relative_to(src.parent)), (2026, 8, 19, 18, 40, 0))
            if f.is_dir():
                info.filename += "/"
                z.writestr(info, "")
            else:
                info.compress_type = zipfile.ZIP_DEFLATED
                info.external_attr = 0o644 << 16
                z.writestr(info, f.read_bytes())


def main():
    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp) / "skyline-weather"
        repo.mkdir()
        build(repo)
        zip_dir(repo, OUT)
    print(f"[+] wrote {OUT}  (flag: {FLAG})")


if __name__ == "__main__":
    main()
