# Family accounting and linked chronology

Implemented on 2026-11-29 in `src/rich_family.py`, version `rich-family-0.1`.
New `connected-life-1.1` generation requires the extension; archived
`connected-life-1.0` remains readable without retroactive reconstruction.

## Why another prose instruction was insufficient

Fresh8 Fredrik (`19a83db5769a9e637dd6ada04fcb4f97`, age40) had one sampled
registered own child and no resident children. His life timeline said
“Blir far till ett barn” at32, but the register listed only his wife. The writer
later described “ett vuxet barn som flyttat ut”. The existing life prompt already
asked for coherent ages. The validator could only check that32 lay between0 and40:
there was no relative ID, current child age, or explicit birth link to compare.

The new contract makes those choices explicit. It does not turn every family
detail into mandatory biography content.

## Recorded structure

`family_accounting` contains `version`, `own_children_complete` and
`resident_children_complete`. Each `household.members` record has a stable `id`
and two independent flags: `registered_own_child` and `household_child_position`.
Relevant nonresident relatives share this register. `self` identifies the focal
person and is required when the sampled position is `BBarn`.

The own-child measure counts registered childbearing history, including children
who no longer live there or are deceased. Its adoption coverage remains
unresolved in the reviewed source; social or step-parenthood is not silently
converted into registered parity. The resident measure counts people in child
position, including adults and the focal child. Neither measure supplies the
other.

Exact categories require complete enumerations: own0/1/2/3 and resident0/1/2.
Own4+ and resident3+ permit explicitly partial lists; complete lists must meet
the minimum, with no artificial maximum. Missing source counts are not zero.

An optional `timeline[].family_event` has `type` and `person_id`. Allowed types
are `birth`, `adoption`, `became_social_parent`, `joined_household` and
`left_household`. The prompt requires a link when one of these events is stated.
`birth` means the referenced person's birth, not the start of parenthood.

## What code can establish

- Unique IDs, resolved links and consistent classification flags.
- Agreement between explicit enumerations and sampled count categories.
- Birth arithmetic from focal/current relative ages, with one year allowed for
  unknown birthdays; contradictory repeated birth-event ages are rejected.
- Adoption, social parenthood and household moves occur after the linked
  person's birth. They need not occur at birth.

There are no fertility-age thresholds, partner age-gap rules, inferred parenthood
from a surname, or regex judgments about free prose. An older adopted relative
and unusual but arithmetically compatible families are deliberately accepted.

Null age is allowed for an unknown/deceased relative, rather than misreading an
age at death as a current age. Living fictional children should receive coherent
ages. `family_diagnostics` separately reports linked, checkable and uncheckable
events, with reasons. A censored focal age also leaves exact arithmetic
uncheckable. “Checkable” does not mean the arithmetic passed; errors are separate.

## Limits and verification

Nineteen focused tests pass, including the Fredrik regression, nonresident own
children, adult/focal child positions, open categories, death/unknown ages,
adoption and moves, malformed links, uncommon compatible families, legacy
compatibility and nonmutation. This proves the deterministic contract, not model
obedience or overall portrait quality.

An unlinked birth sentence is intentionally not detected by prose parsing.
Likewise, a finished biography can still call a recorded8-year-old “adult”, invent
grandchildren, or imply a relationship missing from the register. The prompt and
editorial comparison must establish that the model actually uses the links and
preserves their meaning. No genealogical graph or automatic prose semantic
judge is claimed here. New live outputs must therefore be read across all eleven
fields against their explicit family records before declaring the issue fixed.
