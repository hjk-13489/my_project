#!/usr/bin/env bash
# One-click launcher for macOS / Linux.
set -e
cd "$(dirname "$0")"

PY=".venv/bin/python"

echo "=========================================="
echo " Campus Second-hand Book Platform"
echo " One-click launcher (macOS / Linux)"
echo "=========================================="

if [ ! -x "$PY" ]; then
  echo "[1/3] Creating virtual environment .venv ..."
  python3 -m venv .venv
else
  echo "[1/3] Virtual environment found, skip creation."
fi

echo "[2/3] Installing dependencies from requirements.txt ..."
"$PY" -m pip install -q -r requirements.txt

echo "[3/3] Applying migrations and starting dev server ..."
"$PY" manage.py migrate --noinput

echo
echo "Server: http://127.0.0.1:8000/    (Ctrl+C to stop)"
"$PY" manage.py runserver 127.0.0.1:8000
