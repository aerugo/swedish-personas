# Birthplace and residence ground: an exposed joint-sampling gap

The matched development sample contains Sofia, a fictional person born in the
United States whose latest recorded Swedish residence ground is
`flykting/skyddsbehövande`. The base and residence-ground values are separate
SCB-based draws, not an observed joint cell. In `src/rich_households.py`, country
of birth is sampled conditional on age band and registered sex; cumulative time
in Sweden and latest residence ground are jointly sampled conditional on the
same age band and sex **without conditioning on the sampled country**. The
assignment's own notes say that this relation is unmodeled. The short
believability classifier did not rate this sampled combination in its lowest
class. The result may be possible for an individual; its frequency and whether
the current sampler overproduces it are not established by the two separate
tables. Do not silently delete the person or infer religion/behaviour from the
birth country.

An official, more relevant joint source exists: [SCB's population stock table
by birth region, residence ground, cumulative registered time, sex and age,
2001–2024](https://www.statistikdatabasen.scb.se/pxweb/sv/ssd/START__LE__LE0105__LE0105X/LE0105Demogr01N/).
SCB states that birth region uses registered birth countries, residence ground
is the **latest** recorded permit basis and may be old, registered time is
cumulative, and counts of five or fewer are suppressed. It groups birthplaces
into seven regions, so it cannot directly identify a US-country cell. A
[housing stock table with the same key axes](https://www.statistikdatabasen.scb.se/pxweb/sv/ssd/START__LE__LE0105__LE0105B/LE0105Boende04N/)
may offer a 2025 cross-check, subject to its own reference year and housing
definition. Neither table licenses converting a regional zero or suppression
marker into an individual impossibility.

Next: fetch and freeze selected SCB joint cells with exact query/response
receipts, validate disjoint categories and denominators, then estimate
`P(residence ground, duration | birth region, age, sex)` with a documented
fallback for sparse/suppressed cells. Map the already sampled country to its
SCB birth region, but keep the country itself drawn from its country-level
table. Reconcile the new regional joint with existing 2025 age/sex/duration
margins and audit how often rare country-ground pairs occur before and after.
The classifier can still consider a genuinely exceptional combination; this
statistical dependency should not be left entirely to an LLM judgment that
may pass every case.
