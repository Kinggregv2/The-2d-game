#!/bin/sh
# Builds dist/1d-game-linux.tar.gz: one program that needs no Python installed.
# Needs uv. Its Python runs on old systems, so the program does too.
set -e
here=$(cd "$(dirname "$0")" && pwd)
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
uv venv -q --managed-python --python 3.13 "$work/venv"
uv pip install -q --python "$work/venv/bin/python" -r "$here/requirements.txt" pyinstaller
cp -r "$here"/*.py "$here/sounds" "$work/"
cd "$work"
venv/bin/pyinstaller --log-level WARN --onefile --windowed --name 1d-game \
  --exclude-module numpy --exclude-module tkinter --add-data sounds:sounds main.py
mkdir -p "$here/dist"
tar -czf "$here/dist/1d-game-linux.tar.gz" -C dist 1d-game
