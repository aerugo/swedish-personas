# Operational amendment before reading experimental outputs

The first two life calls took roughly 4.5–4.8 minutes. The paired Eva portraits
have completed, while Marie's life calls are in flight. The host command has a
ten-minute execution limit; the original six-job queue could outlive it.
Birgitta's two queued jobs were therefore deferred before dispatch and retain
their frozen inputs. This changes scheduling, not case selection.

If the host confirms that an in-flight process was terminated, inspect every
durable dispatch and response first. Reuse completed, validated stages exactly.
Permit at most one transport recovery for each of the two affected jobs, only
for a request with no usable response due to that termination. Keep the original
dispatch and classify its provider outcome as unknown. Count it conservatively
as an attempted call; do not claim zero provider usage. Recovery uses identical
messages/settings in a separate receipt location. No retry of model validation
failure or disappointing prose is allowed.

The maximum call cap becomes fourteen, allowing at most two lost requests.
Maximum requested output allowance is then 114,688 tokens; actual usage for
missing receipts is unknown. Quality criteria, cases, arms, prompt contents,
model, temperature and output allowance remain unchanged. Schedule subsequent
pairs individually with enough host runtime; do not silently rerun the cohort.
This amendment was written before reading or assessing either finished portrait.
