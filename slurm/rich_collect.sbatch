#!/usr/bin/env bash
#SBATCH --job-name=personas-collect
#SBATCH --cpus-per-task=1
#SBATCH --mem=4G
#SBATCH --time=02:00:00
#SBATCH --output=personas-collect-%j.log
# Submit afterany:<array job ID>; reports failed and unfinished IDs explicitly.
set -euo pipefail
: "${CAMPAIGN:?}" "${PERSONAS_PYTHON:?}"
exec "$PERSONAS_PYTHON" "$CAMPAIGN/runtime/src/rich_campaign.py" collect --campaign "$CAMPAIGN"
