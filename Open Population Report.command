#!/bin/sh
# Double-click on macOS, or run from a terminal. Ctrl-C stops this local server.
set -eu
REPORT_ROOT=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
cd "$REPORT_ROOT"
if [ ! -x .venv-names/bin/python ]; then
  printf '%s\n' 'The project Python environment is missing. Follow README.md first.' >&2
  exit 1
fi
printf '%s\n' 'Starting the report on an available local port. Open the URL printed below; Ctrl-C stops it.'
exec .venv-names/bin/python src/release_campaign.py serve --port 0 "$@"
