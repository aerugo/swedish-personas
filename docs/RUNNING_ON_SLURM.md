# Automatic biography generation on Slurm

The current rich pipeline can be split into deterministic shards for 100,000 or
more selected people. Each shard samples its assigned population indices, runs
the same work → life → prose pipeline, performs automatic quality assessment and
at most one prose correction with a second assessment, then records an outcome.
No Codex session, per-person approval or editorial queue is part of this runtime.

The release's 100 portraits have a separate, complete Codex editorial audit. Its
historical frozen runtime and one-off repairs remain reproducible evidence; they
are not the production execution procedure. Machine acceptance in a large run
is fallible and is not equivalent to that editorial audit.

## Prepare once, without inference

Use a shared filesystem accessible to every compute node and a Python environment
with the project's generation dependencies. Use the same Python and NumPy
versions throughout a campaign. The current model endpoint can be NVIDIA
inference or a model server on the compute node's loopback interface. The Slurm
templates do not install or launch a GPU model server; configure that as part of
the allocation if using local inference. No GPUs are needed for remote API use.

Prepare the checkout and its locked environment once on the login/setup node
with network access (or use the [offline asset procedure](SETUP.md)):

```bash
uv sync --locked
uv run --locked python scripts/setup_data.py
uv run --locked python scripts/setup_data.py --check
export PERSONAS_PYTHON="$PWD/.venv/bin/python"
export CAMPAIGN=/shared/personas/campaign-100k
export PERSONAS_KEY_FILE=/private/path/to/provider-key.txt

"$PERSONAS_PYTHON" src/rich_campaign.py prepare \
  --campaign "$CAMPAIGN" --count 100000 --population-size 10000000 \
  --seed 2026120101 --sample-seed 2026120102 --shard-size 100 --workers 1
```

Preparation chooses all indices once, without replacement, and freezes the code,
statistical source files, work catalogue, review examples and configuration.
It makes no provider request. Changing shard size changes only the partition,
not the selected people. The default produces 1,000 tasks of 100 people. Choose
a larger shard size if the site's `MaxArraySize` cannot accommodate that many
tasks. Existing campaigns are never overwritten by `prepare`.

Keep the credential outside the campaign directory. It is read at dispatch via
`PERSONAS_KEY_FILE`; its value is not placed in manifests or command lines. A
local model server can instead be selected with
`--base-url http://127.0.0.1:8000/v1 --model SERVED_MODEL_NAME` during preparation.
Model-specific context and output limits still apply; do not assume one model's
validated settings transfer to another.

## Submit the array and automatic collection

```bash
job_id=$(sbatch --parsable --array=0-999%8 \
  --account=YOUR_ACCOUNT --partition=YOUR_PARTITION \
  "$CAMPAIGN/runtime/slurm/rich_campaign.sbatch")
job_id=${job_id%%;*}
sbatch --dependency="afterany:$job_id" \
  --account=YOUR_ACCOUNT --partition=YOUR_PARTITION \
  "$CAMPAIGN/runtime/slurm/rich_collect.sbatch"
```

The `%8` cap and one worker per task limit ordinary simultaneous inference calls
to eight. Tune this cap to the endpoint's quota or the local model server's
capacity. CPU, memory, account, partition, GPU requests and wall time are site
settings, not validated cluster defaults. Start with a small array to measure
throughput, disk use, model acceptance and service throttling before submitting
the full range. The batch files use Slurm's documented
[array concurrency](https://slurm.schedmd.com/job_array.html) and
[signals and requeue controls](https://slurm.schedmd.com/sbatch.html).

The default time limit is 12 hours. A signal 40 minutes before that limit stops
new person submissions and lets in-flight work drain. Exit 75 triggers an
automatic requeue, capped by `MAX_REQUEUES` (default 8). A hard kill or node loss
may leave a request's provider outcome unknown; the next worker preserves and
quarantines that request rather than blindly submitting it again. Site Slurm
preemption/requeue policy can differ; verify it during the cluster pilot.

The shared filesystem must support cross-node POSIX advisory locks and atomic
rename/link publication. Test this on the actual mount. Worker locks are released
on process exit; submitting the same task twice cannot create two active owners.
Immutable statistical source files are hard-linked into shard evidence where
possible, avoiding one full source-data copy per shard; cross-device copies are
the fallback. Stage receipts and person outputs remain separately inspectable.

## Automatic recovery and honest outcomes

- Schema, family, chronology, reference and work-contract errors receive bounded
  validation feedback within the stage budget. Circular references are rejected
  before prose generation. Invalid attempts and corrected responses are retained.
- Successful stage receipts survive restart. A crash after receiving a response
  but before publishing an accepted stage can be recovered from the saved
  response without another provider call.
- Explicit HTTP 429 rejections have at most three transport attempts with bounded
  backoff and `Retry-After` handling. A cooldown longer than 60 seconds is recorded
  as a terminal rejection. Timeouts and server errors with uncertain generation
  outcomes are never automatically resent by this production transport policy.
- Model review checks the fixed input, life record and prose. At most one
  prose-only correction is attempted, followed by another review. The statistical
  record and life record are immutable during this correction.
- Exhausted validation, ambiguous transport outcomes and failed quality gates
  are quarantined. Other people continue. A quarantined ID is never replaced by
  an easier draw, and repeatedly resubmitting a task does not reset its request
  budget. Changing the code or policy requires a new campaign.

The supported production delivery is the campaign collector. It verifies
`automatic_quality_accepted` lineage and writes accepted records without a
manual editorial gate. The legacy `rich_export` strict-acceptance contract still
expects `assessment_status="model_reviewed"` and a separate life audit; using it
on these automatic records reports diagnostic acceptance issues. That older
exporter contract is not the production acceptance path.

Collection streams three files under `collection/`: `accepted.jsonl`,
`quarantined.jsonl` and `pending.jsonl`. `summary.json` records their hashes and
counts. **Complete** means every selected ID has a terminal outcome;
**all accepted** means every selected ID passed the configured gates. These are
different results. Keep quarantine records for failure analysis and monitoring
selection bias; filtering them out does not leave an unbiased population sample.

```bash
"$PERSONAS_PYTHON" "$CAMPAIGN/runtime/src/rich_campaign.py" verify --campaign "$CAMPAIGN"
"$PERSONAS_PYTHON" "$CAMPAIGN/runtime/src/rich_campaign.py" collect --campaign "$CAMPAIGN"
```

## Acceptance evidence and deployment boundary

The release acceptance covers offline 100,000-index partitioning, bounded work
admission, cycle feedback and exhaustion, durable receipt restart, duplicate
worker exclusion, quality correction limits and outcome accounting. It must not
be described as a completed 100,000-person inference run or a throughput test on
a real Slurm cluster. The production pilot must additionally demonstrate shared
filesystem locking, signal delivery/requeue, endpoint access and measured
resource use on the intended cluster before a full allocation is commissioned.
