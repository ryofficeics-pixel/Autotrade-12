#!/usr/bin/env bash
# Linux/macOS equivalent of run_collector.ps1
set -euo pipefail
cd "$(dirname "$0")/.."
DATA_DIR="${1:-$HOME/.autotrade12/data}"
[ -d .venv ] || { python3 -m venv .venv && .venv/bin/pip install -e .; }
mkdir -p "$DATA_DIR"
exec .venv/bin/python -m autotrade collect --data-dir "$DATA_DIR"
