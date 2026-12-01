# Preserve fictional action attached to negative anchors

Status on 2026-11-29: selector 0.3 implemented after the fresh8 inference/export
freeze lifted; no model outputs changed. Model-level retention remains untested.

Fresh profile `efb5ebbcacb7983850909e61fd81a7e4` (Asha, 3) contains this
`fictional_elaboration` passage, d03:

> I vardagen är Asha nyfiken och rörlig. Hon har precis börjat bemästra konsten att ta på sig sina egna skor, även om hon ofta råkar byta höger och vänster, något som alltid leder till ett skratt från föräldrarna innan de hjälper henne att rätta till dem. Hon har inte upplevt någon förlust av föräldrar och känner sig trygg i den stabila miljö som hennes föräldrar skapat åt henne och hennes syskon.

Its only anchor is `parental_loss_by_current_age=none`. Selector 0.2 excludes the
entire passage as `only_constraint_anchors_no_affirmative_material_anchor`;
`rich_styleguide.build_payload` consequently removes it from the writer's
editable material. This loses the shoe mistake and the parents' help, not just
the unnecessary negative-history statement. All eleven finished fields omit
the shoe incident. This is a reproducible selection/interface loss before the
writer can decide what to use.

The exact source values, original 0.2 plans and file hashes are captured in
`tests/fixtures/rich_salience/asha_mixed_absence_passage.json`. They are synthetic
records; the fixture preserves the original passage without editing it.

## Implemented criterion

* A detail with explicit `origin=fictional_elaboration` remains eligible as
  provisional story material even if all its known anchors are negative.
* It receives the ordinary significance-based passage probability. Negative
  anchors confer no rarity bonus and do not become protected narrative facts.
  An unselected eligible passage remains visible to the guide writer, as other
  eligible unselected drafts already do.
* Derived, unknown and other provenance values remain excluded when all resolved
  anchors are negative. Positive facts, unanchored fiction and ordinary
  dependency handling retain their existing behavior.
* Negative component values stay in the writer's silent constraints. No
  assignment, sampling probability or statistical meaning changes.

This uses an existing provenance distinction, not a regex pretending to classify
the content. A pure absence passage mislabeled as fiction could become visible;
the criterion does not claim to detect that semantic error. The writer must
still omit absence inventories while being allowed to use affirmative action.
Tests should expose this limitation rather than assert semantic suppression
that the implementation cannot guarantee.

## Reproducibility and checks

Increment selector policy to `rich-narrative-salience-0.3`; retain
`DRAW_VERSION=rich-narrative-salience-0.1`. Already drawn positive priorities
must not change. `prompt_selection` should consume supported archived 0.2 and
new 0.3 plans without rewriting or rerolling them. A new selection call should
require the current anchor-plan version, preventing accidental mixed-policy
construction.

Verification requirements:

1. Original Asha 0.2 plans replay unchanged and still reproduce the old exclusion.
2. New 0.3 plans keep every assignment unchanged and make exact d03 visible in
   the guide payload. At seed0 its ordinary draw is above the supporting
   threshold, so it is visible but unselected; do not force its selection merely
   to make the example pass.
3. Derived/unknown/model-prior absence-only details remain excluded, including
   when another selected passage refers to them.
4. Negative anchors remain absent from narrative priorities; no false rarity
   probability is attached to fictional passages.
5. Archived 0.2 fresh8 export remains supported with its recorded plans and
   generation contract. Export must compare recorded selector versions with
   those plans, rather than require old runs to claim the latest version.
6. A subsequent model writer call, if performed, is a separate retention
   observation. Payload availability alone does not establish that the shoe
   interaction reaches the biography.

The **28 salience tests and 17 guide tests pass**. They verify the original Asha
0.2 payload still excludes d03, the new 0.3 payload includes its exact unselected
fiction, every positive anchor decision remains unchanged, all input objects
remain unchanged, and derived absence-only passages remain excluded even through
dependencies. They also explicitly demonstrate the limitation that a pure
absence passage mislabeled as fiction can remain eligible. Archived-run export
compatibility is a separate export test; no claim about that check is made here.
