#!/bin/zsh

set -euo pipefail

PROJECT_DIR="/Users/ekaterina140805/Documents/оттоб/CascadeProjects/долбаеб/autonomous-qwen-agent"
PYTHON_BIN="/Library/Frameworks/Python.framework/Versions/3.13/bin/python3"

cd "$PROJECT_DIR"
exec "$PYTHON_BIN" main.py --telegram
