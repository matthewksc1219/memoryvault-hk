#!/bin/sh
set -e
cd "$(dirname "$0")"
if [ ! -d venv ]; then python3 -m venv venv; fi
./venv/bin/pip install -q -r requirements.txt
echo "MemoryVault HK: http://127.0.0.1:${PORT:-8080}"
PORT="${PORT:-8080}" ./venv/bin/python app.py
