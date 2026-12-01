# Family23 reliability repair — unapplied proposal

This is a narrow proposal, not an implemented recipe or a new prose experiment. No model calls are required to establish the defects below. The original Gemma v1 writer, sampling, classifier threshold, and permission to invent compatible everyday detail stay unchanged.

## Observed failures

1. `rich_pipeline.LIFE_SYSTEM` literally suggests `base:-id` twice. In the child22 Elias receipt, the model uses that exact nonexistent anchor. The validator correctly rejects it; the instruction is misleading. Replace only those two occurrences with real examples such as `base:background`, `base:kommun`, and `base:age`.
2. Robin's family23 life ledger labels `child_registered_family_type` as `empirical_assignment`. The actual component is `model_prior_assignment`: published counts have been restricted and renormalized across an unmeasured household join. `validate_life` currently checks that the referenced ID exists, but does not check its origin. The family arrangement itself is not an error.
3. Ellen's editor repeatedly proposes changes to fixed base occupation fields. The three proposals differ: occupation plus code, occupation only, then code only. Each becomes `Unknown or repeated edited component`, consuming three attempts without an actionable terminal classification. The model's claim that her age, education and job are incompatible is its judgment, not an established impossibility. The pipeline must neither silently change those facts nor call that disagreement resolved.

The exact files, source hashes, and receipt paths are in `source_bindings.json`. `proposal_helpers.py` contains executable candidate logic; `test_proposal.py` exercises it offline against the actual records and the current StageRunner.

## Exact proposed production changes

Use a new recipe with opt-in reconstruction branches; do not alter the historical `LIFE_SYSTEM` or `EDITOR_SYSTEM` constants. Names below are proposed interfaces, not current APIs.

### Life references and origins

Add `reliable_references=False` to `life_system`. After composing the existing material, timeline and relationship instructions, the new recipe calls `proposed_life_system(system)` from the candidate helper. Its two exact replacements and one short provenance paragraph are the complete prompt change.

Add `require_source_origins=False` to `validate_life`. When enabled, append `empirical_origin_errors(life, assignments)` after the existing ledger/reference validation. This checks explicit linked input origins, not the semantic truth of prose. An empirical ledger item cannot promote a modeled, model-edited or derived input to empirical evidence. An item citing mixed support must conservatively label its combined claim `model_prior_assignment`, retaining its source IDs and their original provenance in `reason`. This does not establish that every part of the claim is unsupported: the schema currently has no distinction between contextual references and evidential support, so this is a conservative ledger convention. Current validation accepts `derived` and `model_plausibility_edit` too; the proposed instruction explicitly recommends `model_prior_assignment` for this combined case rather than an ambiguous instruction to copy a label.

Do not relabel anything automatically. New significant modeled facts remain `model_prior_assignment`; ordinary compatible actions remain allowed as `fictional_elaboration`, including empty anchors. This check does not require new fiction to have a statistical source, certify that a claim follows semantically from an empirical ID, or validate every interpretation of a base field. It leaves existing malformed/unknown-reference errors to the existing validator.

### Explicit editor dead end

Add `editor_system(report_fixed_conflicts=False)`, returning the exact existing constant by default and appending `EDITOR_INSTRUCTION` in the new recipe. The existing input already contains `base`, allowed editable component IDs, and fixed derived component IDs. No duplicate fact ledger or additional call is needed.

The new optional response field is:

```json
{"unresolved_fixed_conflicts":[{"ids":["base:age","base:occupation"],"reason":"the combination the model questions"}]}
```

Before `edited_assignments` is called, run `fixed_base_conflict(value, base_context(row['base']), initial)`. It recognizes only explicit declarations and edit IDs that name actual fixed base keys. It does not parse prose, infer a stereotypical occupation rule, or trigger solely from classifier score 1. Unknown non-base component IDs and malformed declarations remain ordinary schema errors.

If a fixed-base conflict is returned, persist `stages/<id>/editor_conflict.json` with the diagnostic plus `base_sha256`, `initial_components_sha256`, and `proposal_sha256`, using `write_fixed_json` to reject a changed existing sidecar. Then raise `FixedBaseConflict`, a `RuntimeError`, before applying any edits:

```python
def check_editor(value):
    if report_fixed_conflicts:
        conflict = fixed_base_conflict(value, base_context(row['base']), initial)
        if conflict:
            write_fixed_json(folder / 'editor_conflict.json', {
                **conflict,
                'base_sha256': digest(base_context(row['base'])),
                'initial_components_sha256': digest(initial),
                'proposal_sha256': digest(value),
            })
            raise FixedBaseConflict(conflict)
    try:
        edited_assignments(initial, value)
        return []
    except (ValueError, TypeError, KeyError) as error:
        return [str(error)]
```

The current StageRunner archives the raw response before validation and does not catch `RuntimeError` as a JSON-format problem. Consequently this produces one preserved editor attempt, no accepted editor result, and no work/life/writer dispatch. The CLI already captures the exception as a person failure. A resume reads that same receipt and stops again without another call. A mixed proposal containing both permitted edits and a fixed-base conflict is stopped before applying either. The sidecar labels this `model_judgment_not_fact`, preserving the original facts.

An unusual case with no edits and no declared conflict remains valid. This design does not make the model detect every hidden inconsistency. A missing declaration without a recognizable fixed-field edit cannot be inferred reliably by this bounded check.

## Version and replay boundary

- Introduce an explicit new editor-policy contract and new life-validation contract only for the new recipe. Bind the new prompt policy too; `life_prompt` currently identifies only the timeline extension, so do not quietly redefine its historical meaning. Root should choose the final version/key names once integrating.
- Keep all old `life_system` and `validate_life` defaults exact. Historical .23 reconstruction must still accept Robin's archived ledger as it did then; a new run would reject that origin label. This is compatibility, not retroactive approval of its provenance.
- `rich_export._revision_route` currently checks editor base/components and resulting assignments, but not the entire editor input or exact system text. For the new recipe, reconstruct the full existing editor payload, compare it and the new system exactly, and reject terminal conflict sidecars/declared conflicts in an alleged completed profile. Leave historical reconstruction unchanged.
- Update the new recipe branch in `_writer_route`: use the new life prompt and validation flags rather than its current forced `context-references-timeline-0.2`. Add only the new declared contract keys for the new recipe. `rich_run_inputs` needs the new recipe in the existing request-representation map; serialization and context limits do not change.
- Bind the validation-policy version in the stage signature. A versioned system change already changes the current signature; a separate policy identifier makes the saved meaning explicit rather than relying on incidental source hashes.
- Retain failures in cohort accounting. Do not export an incomplete cohort as complete or call an uneditable model disagreement a repaired persona. Historical raw responses, biographies, and source assignments are not rewritten.

## Focused integration tests to add if accepted

1. Actual Robin ledger: old policy reproduces old acceptance; new policy rejects only the empirical-origin promotion; changing that ledger origin preserves the family value and all ordinary fiction. Mixed empirical/modeled support is rejected. Genuine empirical support remains valid.
2. Actual Elias anchor regression: initial new prompt contains real base examples and no `base:-id`. The old invalid response still fails the existing ID check; no output is auto-repaired. A corrected real ID passes that part of validation.
3. Actual Ellen first response: new editor handling archives the untouched response, writes a model-disagreement diagnostic, makes one call, does not create an accepted editor or downstream stages, and makes no new call on resume. No empirical claim of impossibility is introduced.
4. Valid editable-component proposal and unchanged unusual case still work. Malformed ordinary editor JSON still uses the existing bounded format retry. An unknown non-base ID is not reclassified as a fixed-base disagreement.
5. Full pipeline fake-client test verifies a fixed-base conflict stops before work/life/writer, while a corrected provenance-only life response retains its text and passes to the unchanged v1 writer. Keep the actual 8192 writer limit.
6. Exact export/replay tests: old .18–.23 inputs reconstruct as before; new completed runs reconstruct the new editor/life contracts; self-consistently rehashed wrong policy, empirical-origin promotion, or terminal-conflict-as-success is rejected. Original writer system, model settings, and raw final texts remain exact.

The included offline checks demonstrate the candidate logic and current StageRunner terminal behavior. They do not establish production integration, prose improvement, lower failure rates on a new cohort, or complete semantic provenance validation.
