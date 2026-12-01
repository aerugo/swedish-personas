# Explicit family classification retry diagnostic

Retain the same two sampled people and names from LIVE_PLAN.md. Behnam Hussaini
completed; Karl Theander failed three life attempts because null child-status
fields conflicted with completeness=true. Keep the failed run intact.

Change only the validator error wording: identify member IDs with missing/null
classification and explain that false means known not to be in the category,
while unknown classification requires an incomplete list where sampled counts
permit it. Do not coerce values, edit outputs, relax validation or change counts.

Use a new run directory and exact prior request replay. The first invalid life
response is reused; the more specific diagnostic creates a new retry request.
Completed stage outputs and Behnam's biography must replay unchanged. Record
all old failures and new requests, then run ordinary development export.
