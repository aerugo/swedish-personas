# PGSI labels: screening class, not diagnosis absence

Implemented offline on 2026-11-29. No inference or biography edits were made.

## Source and problem

[CAN, *Vanor och konsekvenser 2025*, report 242](https://www.can.se/app/uploads/2026/03/can-rapport-242-vanor-och-konsekvenser-2025.pdf), printed/PDF pages 49 and 56, defines PGSI through nine self-reported questions about the preceding twelve months. Scores are grouped as 0, 1–2, 3–7 and 8+. The questions include financial, health and social consequences; an aggregate band does not identify which questions contributed points. This measurement does not assign the person's clinical diagnosis status.

The cached primary text is `research/rich_personas/health_crime/raw/can242_2025.txt`, lines 2701–2708 and 3129–3137; the questionnaire is at lines 4247–4275. The numerical adapter uses participation table 61 and age-by-gender PGSI tables 64/65. No new prevalence estimate or source was introduced.

The previous adapter appended “ingen beroendediagnos” or “ingen klinisk diagnos” to positive PGSI bands. This could be read as a negative fact about the person, despite the separate rule explaining that screening is not a diagnosis. That wording reached both the statistical frame and selected priority summaries. In the latest notes experiment, Martin's life detail d12 describes his gambling as a sporadic expense rather than a problem. This is a useful regression example, but does not prove that the label caused the prose. His compatible casino detail remains editable fiction; no financial harm, addiction or miserable ending is required.

## Narrow implementation and compatibility

`rich_health_crime.py` now reports adapter version `rich-health-crime-0.2`. The three positive PGSI labels state the score band and screening classification only. New gambling assignments carry `measurement_semantics_version: pgsi-screening-scope-0.1` and an explicit source-scope note.

`rich_context.py` recognizes that exact marker with the existing reviewed ID, states, person unit and twelve-month period. It emits the measurement label and the shared `pgsi_diagnosis_scope` rule: clinical diagnosis status is unassigned; a risk band does not establish absence of consequences or require invented particular consequences. Unknown markers, states, units or periods keep the full assignment fallback.

The outer context contracts remain 0.2/0.3: the new rule is selected by an explicit, versioned input contract, while unmarked historical inputs retain their previous projection exactly. There is no retroactive repair of archived labels or priority plans. New labels flow through the existing salience code; probabilities, draws, eligibility and selection rules do not change. The experimental order comparison uses archived inputs and receives no correction from this change.

## Verification actually run

Commands used `.venv/bin/python -m unittest discover -s tests -p '<filename>'` for:

| Test file | Passed |
|---|---:|
| `test_rich_pgsi_scope.py` | 5 |
| `test_rich_health_crime.py` | 10 |
| `test_rich_context.py` | 21 |
| `test_rich_salience.py` | 28 |
| `test_rich_styleguide.py` | 17 |
| `test_rich_export.py` | 62 |
| **Total** | **143** |

The export suite's first invocation reached its ten-second process timeout; the complete rerun passed in 17.1 seconds. PyArrow emitted sandbox CPU-cache-query warnings without test failures.

An independent comparison against the frozen pre-change modules in `artifacts/rich/gemma_continuous_life_v1_four/code_snapshot/src/` checked 1,838 distributions across all eligible ages 18–84 and both published gender categories. Every distribution was identical after excluding the intended PGSI label and scope-note changes. Thirty same-seed samples preserved every sampled state, numerical receipt and RNG continuation. All eight archived `gemma_notes_work_v1_replay8` profiles produced exactly the old default and precise statistical projections: sixteen comparisons passed. The new writer regression retains the actual problematic Martin draft verbatim while delivering corrected measurement labels and the explicit scope rule.

These checks establish deterministic semantics and archive compatibility, not improved prose, a diagnosis, or a complete account of consequences. PGSI zero means zero points on the measured items; it must not become an unrestricted claim that gambling never affects money or wellbeing. New inference would be needed to assess writing effects.

## Evidence hashes

- Cached CAN PDF: `e1a47a24bd7639b88519c1ad50989a096b81badb506f6d51563a3c13d6cb1a6d`.
- Cached CAN text: `0adcf3f96608adb35c358d539ec1fb7c0548402cb978c9bc6f245444da5d0742`.
- Cached numerical cells: `c28eb80d3dc743a271b4e454563d4e899b9081ad53d160865489753486e032ef`.
- Compared archived health adapter: `4b21f7de766414ad5bd931cba9ad7783aa8b1dfdee62ad51532c908e89034cec`.
- Compared archived context: `de9cc7a642d93fb11b8fe5dd80cb528cd9027178dc9f1721d4718075838618bb`.
