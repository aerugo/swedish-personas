# Swedish Personas: v4 Plan of Record

Status: local population and 100-biography delivery complete; automatic production implemented. Formal release acceptance is determined by the evidence-bound R01–R11 register described in [finalization](RELEASE_FINALIZATION.md). Authorized by the user on 1 December 2026. This is not a claim of publication or a completed Slurm production run. Execution owner: Codex in this chat. Product decisions: Hugi. No other person's resource commitment is assumed.

## Outcome

Deliver a maintainable, understandable successor to released v3: a documented revised pipeline, a reproducible population of exactly **10,000,000 synthetic statistical records**, exactly **100 complete Kimi K3.1 biographies** sampled from that population, and a polished interactive HTML report that explains and explores both layers. Preserve the distinction between statistical assignments, modeling assumptions and invented narrative details.

The user subsequently added automatic generation of 100,000 or more biographies on Slurm. Deliver a deterministic campaign runner with bounded validation and model repair, durable per-person stages, restart/idempotency, isolated terminal failures, and explicit request/token/concurrency controls. No Codex session, per-person approval or editorial queue may be required by that production runtime. The fixed 100 showcase retains its separate complete Codex content audit.

The campaign includes implementation, cleanup, verification and local delivery. It does not imply publication to GitHub, Hugging Face or a hosted website. Existing historical run evidence and released v3 remain available for comparison.

## Verified starting point and evidence

- Repository: `swedish-personas`, remote `RenaissanceLabs-EU/swedish-personas`.
- Last local commit: `52f3388`, “v3: rewritten healthcare texts (vårdcentral 51% to 17%), site data rebuilt”. No local version tags were present at inspection. Record its full SHA and preserve its tree as the comparison baseline.
- The working tree includes substantial uncommitted rich-pipeline development. Preserve a hashed source snapshot and its original diff before cleanup; do not mistake this inherited work for changes authored by this campaign.
- [Pipeline inner workings](thread://01a22ee2-a790-7980-aded-de05f35dcb5a?hostId=local), read on 1 December: historical Eva/Gemma trace with 47 steps, exact request receipts, 12 issue classes and 75 findings. Priority probability does not equal achieved mention probability.
- [Map Swedish Personas pipeline](thread://01a22e12-ea0b-7af3-b764-1f787305ee38?hostId=local), latest turns read on 1 December: names-only pairing and opt-in joint family-birthplace sampling. The latter preserves demographic targets; name-conditioned real-world probabilities remain uncalibrated. Unsupported parental countries remain unresolved.
- Current implementation and stored source evidence take precedence over chat descriptions when they differ. Historical test results are evidence of earlier runs, not current acceptance.

## Decisions and design

1. Use one explicit release configuration. Include the latest joint name/family-birthplace mechanism and record its assumptions. Do not silently change historical recipes or receipts.
2. Materialize all 10M statistical records. Aggregates must be computed from that actual draw, not from 100 bios, extrapolated sample counts, or an imagined population. The 10M is a chosen synthetic population size, not a claim about Sweden's exact population.
3. Use bounded batches, durable checkpoints and indexed local storage. Do not load 10M richly nested records into a browser. The HTML report may use a documented local query service for full-population exploration and lookup; provide a launch command and a useful static summary when the service is absent.
4. Choose 100 stable population IDs before prose generation, using a recorded reproducible sampling rule. Never replace failed or awkward personas with easier ones. Preserve every fixed field and save per-stage prompts, responses, model IDs, usage and acceptance checks.
5. Verify the available Kimi K3.1 model identifier on the existing inference service before generation. No silent substitution with Kimi K3, Gemma or another model. Keep credentials outside deliverables.
6. Separate mechanical restructuring from behavioral revisions in the change ledger and, where possible, commits or patch sets. Preserve a v3-to-v4 migration map, removed-code rationale, and reproducible commands.
7. Retain active source evidence, accepted pipeline methods, tests and reproducibility inputs. Consolidate working notes into an indexed historical archive and concise current documentation. Remove obsolete alternative implementations only after establishing they are unused by the active pipeline and preserving their historical context.

## Requirements and acceptance

| ID | Deliverable and measure | Completion evidence |
| --- | --- | --- |
| R01 | Baseline and change trace | Full v3 SHA, initial working-tree diff, hashed snapshot, inherited-versus-campaign change ledger; reproducible v3 comparison |
| R02 | Coherent project structure | Clear entry points and module boundaries, concise README, dependency/reference checks, obsolete-code disposition list, relevant regression suite passing |
| R03 | Revised pipeline report | Ordered graph and stage descriptions; statistical and LLM stages distinguished; inspectable prompts/context; old Eva trace labeled historical; one new complete Kimi trace; all 75 historical findings linked with truthful status |
| R04 | Exactly 10M statistical records | Exact count and unique IDs; declared seed/config/source hashes; schema and constraints checks; all intended statistical properties covered; batch-resume determinism |
| R05 | Statistical fidelity | Counts computed from the 10M draw; eligible denominators and missing/unresolved categories; measured margins compared with source targets using declared tolerances; assumption-based joints labeled; no unsupported calibration claim |
| R06 | Exactly 100 complete Kimi K3.1 records | 100 preselected distinct population IDs, every required text field and list, successful request receipts confirming model, zero hidden failures, fixed-record equality before/after writing, review of complete portraits |
| R07 | Full population exploration | Search full names, name fragments and IDs, Unicode/diacritics handling, pagination and duplicate-name disambiguation; any returned record inspectable; property explorer, filters, cross-tabs and useful denominators |
| R08 | Illustrated HTML report | Clear visual explanation of draws and narrative generation; population charts and relationships; explanations for every exposed property; 100 biographies browsable; loading/empty/error states; keyboard use and responsive desktop/mobile checks |
| R09 | Release notes and methodology | Complete v3 change narrative, structural versus behavioral changes, data sources, probability/selection semantics, assumptions, limits, migration/reproduction commands, verification evidence and known issues |
| R10 | Operational delivery | Clean run/serve/rebuild instructions, no secrets in artifacts, local startup/restart smoke test, checked links, final manifest and acceptance register with no required gate left open |
| R11 | Automatic production generation for 100,000+ selected people | Offline proof of deterministic complete shard coverage, immutable fixed draws and source/config freezes; bounded stage/quality repair and request/token/concurrency controls; durable restart without duplicate dispatch; signal/drain/requeue behavior; isolated accepted/quarantined/pending outcomes and collector lineage. No Codex or per-person editorial approval in runtime. A real Slurm submission or 100k inference run is not required for this implementation gate. |

## Work packages and order

| Package | Owner | Depends on | Work and exit condition |
| --- | --- | --- | --- |
| A. Establish baseline | Codex | None | Read both chats; snapshot inherited source and diff; record source/config inventory; finish this POR |
| B. Architecture and cleanup | Codex + audit subagent | A | Trace dependencies; choose canonical configuration; restructure safely; retire proven unused alternatives; consolidate notes; regression checks |
| C. Population engine | Codex + population subagent | A, canonical decisions from B | Benchmark, optimize without changing distributions, generate resumable 10M rows, build indexes/aggregates, validate complete draw |
| D. Prose generation | Codex | Canonical configuration, verified model access, stable population IDs | Pilot same configuration, then complete fixed 100; inspect failures and repair generator rather than replacing people; preserve receipts |
| E. Documentation | Codex + documentation subagent | A; update from B–D | Revised pipeline report and release notes; archive/index old notes; link methods and proof |
| F. Interactive report | Codex | C and D interfaces; E | Design population/property/search/biography views, pipeline illustrations, local server; verify all interactions and screen sizes |
| G. Release verification | Codex + independent review | B–F and H | Run acceptance register, resolve actionable findings, record evidence, deliver artifacts and final status |
| H. Automatic production | Codex + runtime/review subagents | B and fixed generation contracts | Campaign freeze, deterministic shards, unattended workers, bounded automatic quality, signal/restart and streamed collection; offline fixtures and 100k preparation proof. Document the separate site pilot. |

Work starts immediately. Timing is dependency-driven; population benchmark and Kimi throughput establish runtime estimates before the expensive full runs. Documentation and independent audits proceed in parallel. There is no invented fixed completion date or cost promise.

## Resources, risks and controls

- Existing local Python environments, statistical inputs, saved inference client and available disk are the starting resources. At initial inspection approximately 504 GiB was free; dataset size must be estimated before materialization.
- Local storage/query dependencies may be added when needed and recorded. Prefer standard, inspectable formats (Parquet and a documented indexed database).
- Name/family-country associations are experimental. Preserve full uncertainty and source boundaries; show unresolved values rather than fabricated parental countries.
- Rich record generation may be slow at 10M scale. Benchmark each stage, cache invariant calculations and use compact typed records. Any approximation requires an explicit method change and validation; do not silently reduce population or property coverage.
- Model availability, throttling or network approval can block biographies. Record precise blocker; continue independent work. Never label substituted or partial biographies complete.
- Prior rich runs contain source-meaning, chronology and prose-quality problems. Tests alone do not establish narrative quality. Review all 100 final portraits and track consequential defects.
- Cleanup can break historical replay and source hashes. Preserve frozen artifacts, avoid rewriting receipts, and test active and historical boundaries separately.
- User edits and unrelated work remain authoritative. Snapshot and record paths before moves/deletions; avoid blanket deletion of artifacts or data.

## Completion and maintenance

Maintain `docs/RELEASE_V4_STATUS.md` as the execution and acceptance register. Update it after material milestones with commands, artifact paths, measured results, open defects and next action. The autonomous goal is complete only when R01–R11 pass and every requested artifact exists and works. A partial demo, 100 generated texts without full-population lookup, or 10M base records without the intended statistical fields does not meet completion.

Record deviations here with date, reason, affected requirements and validation. Keep the final release notes focused on the resulting implementation, with historical experiments discoverable through the archive rather than repeated throughout current instructions.

## Execution decisions discovered during validation

- 1 December: pilot content review found final-writer family-scope and age-wording errors plus minor Swedish wording defects. Add an explicitly recorded narrative-polish layer for identified findings. Preserve original profiles and receipts; store revised fields and Kimi revision receipts separately. Verify all fixed demographics/components remain identical. Codex reviews are labeled as such, never described as human review. This affects R06/R08/R09 and does not authorize replacing any of the fixed 100 IDs.
- 1 December: service returned an explicit HTTP429 rejection. Retry the unchanged request only through a separate authenticated recovery ledger; preserve original budget, dispatch and failure files. A separate explicitly invoked policy covers complete HTTP500 error responses, retaining unknown prior generation/usage. Transport timeouts or missing outcomes remain ineligible for these recovery routes. No absent usage is counted as zero.
- 1 December: validate and materialize already-saved, authenticated provider responses strictly offline when their frozen stage contracts pass. Preserve original evidence and record every promoted file; this makes no new model request and does not confer editorial acceptance. The promotion receipts under `artifacts/releases/v4/offline-validation-01/` and `offline-validation-02/` bind this R06/R10 execution path.
- 1 December: a saved life response contains a circular detail reference. Codex accepted only an exact one-edge repair specification after a disposable frozen-export proof, recorded in `artifacts/releases/v4/life-reference-repair-01/authorization.json`. The original response and frozen runtime remain unchanged. After separately recorded endpoint approval, the exact repair was executed, verified and promoted through the frozen export path. The resulting portrait and its three narrative corrections received complete editorial acceptance. This isolated historical repair is not the automatic production procedure.

- 1 December, added production scope: R11 implements automatic Slurm execution for 100,000+ selected people. Machine quality acceptance is separately labeled and fallible; the fixed 100 Codex audit does not become an operational dependency. A site pilot for filesystem locks, endpoint access, scheduler signals/requeue and resource/throughput measurements is deferred deployment work, not an unperformed claim or a prerequisite to this local implementation gate. See [Slurm operations](RUNNING_ON_SLURM.md).
