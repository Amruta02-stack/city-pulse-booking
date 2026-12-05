#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"
mkdir -p data scripts
if [ ! -d .venv ]; then
    python -m venv .venv
fi
if [ -f .venv/Scripts/activate ]; then
    source .venv/Scripts/activate
else
    source .venv/bin/activate
fi
python -m pip install -r requirement.txt
