# Explicit work-schema diagnostic recovery

Retain all three people, all names and all outcomes from LIVE_CHECK_PLAN.md.
The first Nemotron run completed Bahman Karimi and Malin Elovsson. Hadi Ali
failed all four work attempts: each response contained 15 tools whereas the
unchanged schema accepts 2–8. The previous error combined seniority and tools
without stating the offending field or limit.

Change only the validator error messages to distinguish seniority, list type,
list length and empty entries. Keep accepted/rejected values identical. Test
the complete retry path with a 15-item response and preserve its raw receipt.
No generated output is truncated, manually edited or replaced.

Use a new run directory, exact same rows and same Nemotron model/settings.
Replay matching saved requests with source receipt hashes and current validation.
The first invalid Hadi work response is replayed; the new precise error produces
a new model request. The two completed biographies must replay unchanged.
No terminal-uncertain Gemma requests are replayed or dispatched.

Verify all names through stages, full source reconstruction, 11 final fields
and development export. Report original failures and recovery distinctly.
