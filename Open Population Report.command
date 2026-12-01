#!/bin/sh
# Double-click on macOS, or run from a terminal. Ctrl-C stops this local server.
set -eu
REPORT_ROOT=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
cd "$REPORT_ROOT"
if [ -x .venv/bin/python ]; then
  PERSONAS_REPORT_PYTHON=.venv/bin/python
elif [ -x .venv-names/bin/python ]; then
  PERSONAS_REPORT_PYTHON=.venv-names/bin/python
else
  printf '%s\n' 'Run uv sync --locked and uv run --locked python scripts/setup_data.py first. See README.md.' >&2
  exit 1
fi
printf '%s\n' 'Starting the report on an available local port. Open the URL printed below; Ctrl-C stops it.'
exec "$PERSONAS_REPORT_PYTHON" src/release_campaign.py serve --port 0 "$@"
