#!/usr/bin/env bash
set -e

cd "$(dirname "$0")/.."

if [ ! -x .venv/bin/python ]; then
    echo "Create the virtual environment and install dependencies using the README." >&2
    exit 1
fi

exec .venv/bin/python -m src.app.main