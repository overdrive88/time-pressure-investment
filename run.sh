#!/usr/bin/env bash
# One-step launcher (macOS / Linux):  ./run.sh   or   ./run.sh test
set -e
cd "$(dirname "$0")"
PY=$(command -v python3 || command -v python || true)
if [ -z "$PY" ] || ! "$PY" -c 'import sys; sys.exit(sys.version_info < (3,10))'; then
  echo "Python 3.10 or newer is required: https://www.python.org/downloads/"; exit 1
fi
if [ ! -x .venv/bin/otree ]; then
  echo "First-time setup: installing oTree (a minute or two)..."
  "$PY" -m venv .venv
  .venv/bin/python -m pip install --quiet --upgrade pip
  .venv/bin/python -m pip install --quiet -r proj/requirements.txt
fi
export PATH="$PWD/.venv/bin:$PATH"
cd proj
if [ "$1" = "test" ]; then otree test time_pressure_invest
else echo "Open http://localhost:8000  (Ctrl+C to stop)"; otree devserver; fi
