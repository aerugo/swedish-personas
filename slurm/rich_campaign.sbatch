#!/usr/bin/env bash
#SBATCH --job-name=personas-rich
#SBATCH --cpus-per-task=2
#SBATCH --mem=8G
#SBATCH --time=12:00:00
#SBATCH --signal=B:USR1@2400
#SBATCH --requeue
#SBATCH --output=personas-%A_%a.log
# Submit with --array=0-999%8 for the default 100,000 / 100 campaign.
# Site-specific account, partition and GPU/model-server setup are caller options.
set -euo pipefail
: "${CAMPAIGN:?Set CAMPAIGN to the prepared campaign directory}"
: "${PERSONAS_PYTHON:?Set PERSONAS_PYTHON to the cluster virtualenv python}"
: "${SLURM_ARRAY_TASK_ID:?Submit as a Slurm array}"
MAX_REQUEUES=${MAX_REQUEUES:-8}
[[ "$MAX_REQUEUES" =~ ^[0-9]+$ ]] || { echo "MAX_REQUEUES must be nonnegative" >&2; exit 2; }
worker_pid=
draining=0
drain() { draining=1; if [[ -n "$worker_pid" ]]; then kill -USR1 "$worker_pid" 2>/dev/null || true; fi; }
trap drain USR1 TERM
"$PERSONAS_PYTHON" "$CAMPAIGN/runtime/src/rich_campaign.py" worker \
  --campaign "$CAMPAIGN" --task "$SLURM_ARRAY_TASK_ID" &
worker_pid=$!
if [[ "$draining" == 1 ]]; then drain; fi
# A trapped signal interrupts wait; keep waiting until the draining worker exits.
set +e
while true; do
  wait "$worker_pid"
  result=$?
  if ! kill -0 "$worker_pid" 2>/dev/null; then
    # A trap can interrupt wait just as the child exits. Reap its actual status.
    wait "$worker_pid"
    result=$?
    break
  fi
done
set -e
# The worker itself may receive the signal before Python installs its handlers.
if [[ "$draining" == 1 && ( "$result" == 138 || "$result" == 143 ) ]]; then result=75; fi
if [[ "$result" == 75 && "${SLURM_RESTART_COUNT:-0}" -lt "$MAX_REQUEUES" ]]; then
  scontrol requeue "${SLURM_ARRAY_JOB_ID}_${SLURM_ARRAY_TASK_ID}"
  exit 0
fi
exit "$result"
