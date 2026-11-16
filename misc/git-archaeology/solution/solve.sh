#!/usr/bin/env bash
# Reference solver for Git Archaeology. Usage: ./solve.sh ../dist/skyline-weather.zip
set -euo pipefail
work=$(mktemp -d)
unzip -q "$1" -d "$work"
cd "$work/skyline-weather"

echo "[*] part 1: dangling commit"
for c in $(git fsck --lost-found 2>/dev/null | awk '/dangling commit/ {print $3}'); do
  git show "$c" | grep -o "part 1/2): .*" || true
done

echo "[*] part 2: stash"
git stash show -p stash@{0} | grep -o "part 2/2): .*"
