# Recipe 0.26 predeclared pilot

Goal: determine whether Swedish-survey-grounded Big Five variation plus a scores-only
Gemma temperament sketch produces richer, less uniformly calm/ordered portraits
without turning five traits into a prose checklist. This is a development test,
not population or editorial acceptance.

Source: OECD PIAAC Cycle 2 Sweden PUF (2023), 3,338 complete age/sex/weight/five-domain
respondents. Derivation in `build_piaac_model.py`, raw CSV SHA-256
`ef813901bbb79435e25b91e9eac852db3b12f27f566414a752149e11b52c439c`.
The ten 16–65 age/sex cells retain weighted means and covariances; a correlated
normal model draws five relative T-scores. Age 66+ uses a labeled 55–65 proxy;
under-16 gets no adult score. Reported survey gender is mapped from registered
sex as a declared proxy, not evidence about gender identity. Volatility is not a
separate measured facet in Sweden's 15-item form.

Frozen selection: pool `--size 12 --seed 2026112960`, development indices
`1,8,10`: Lena Blixt (69, low extraversion/high neuroticism), Lena Ek (53,
higher conscientiousness/lower neuroticism), Sven Johansson (81, higher
extraversion/higher neuroticism). Same original components and demographics as
recipe 0.25 at the same seed; only recipe 0.26's personality component is added.
Use Gemma 4 31B on NVIDIA, Swedish guide v1, concrete notes, work before life,
relationship context, origin repair, editor on, no independent review or rewrite.
No sample replacement after reading. Save all prompts, attempts, receipts and
source hashes. Record failures as failures.

Read all 33 finished fields, the six lists and the score-only sketches. Compare
the sketches with the scores, life details and final prose. Count person-level
mentions of calm/secure, order/routine/structure, precision and woodworking.
Check for score contradiction, excessive adjectives, fabricated diagnostic or
causal claims, age-transport overreach, lost relationships, weird Swedish and
the v1 prose/detail benchmark. A strong result would vary conduct and small
friction without forcing distress, and preserve concrete work/family material.
Three cases cannot estimate population frequency or demonstrate consistency;
broader held-out evaluation is required before adoption.
