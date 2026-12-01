"""Opt-in reference provenance and terminal fixed-base editor diagnostics.

These checks constrain explicit references, not the semantics of ordinary fiction.
Historical recipes do not invoke them. No facts or model responses are repaired.
"""
import copy
import json

REFERENCE_POLICY = "concrete-base-references-and-origin-0.1"
EDITOR_POLICY = "explicit-fixed-base-conflict-0.1"

ANCHOR_REPLACEMENTS = (
    ("Använd base:-id för grundfakta.",
     "För grundfakta används base: följt av den faktiska nyckeln i base, "
     "till exempel base:background eller base:kommun."),
    ("anchor_ids hänvisar till befintliga komponenter, base:-id eller andra detaljer, aldrig till sig själv.",
     "anchor_ids hänvisar till befintliga komponent-id, grundfakta som base:age "
     "eller base:background, eller andra detaljer, aldrig till sig själv."),
)
ORIGIN_INSTRUCTION = (
    "En post i major_attributes med origin empirical_assignment får inte citera en "
    "komponent vars origin är model_prior_assignment, model_plausibility_edit eller "
    "derived som om den vore en empirisk tilldelning. Om stödet för hela den "
    "sammanförda uppgiften är blandat eller modellbaserat, använd försiktigt "
    "model_prior_assignment och behåll component_ids samt förklaringen av "
    "källornas ursprung i reason. En ny betydande modelluppgift är också model_prior_assignment. "
    "Vanliga förenliga handlingar får fortfarande utvecklas som fictional_elaboration i details."
)
EDITOR_INSTRUCTION = (
    "Alla nycklar i base, även occupation och occupation_code, är fasta i denna etapp. "
    "edits får endast använda id från allowed_values. Om ditt modellomdöme gäller "
    "en konflikt som skulle kräva ändrade grunduppgifter, redovisa den separat i "
    "unresolved_fixed_conflicts som [{\"ids\":[\"base:age\",\"base:occupation\"],"
    "\"reason\":\"vilken kombination modellen ifrågasätter\"}]. Detta är ett "
    "modellomdöme, inte bevis för att kombinationen är omöjlig. Försök inte ändra "
    "grunduppgifter genom edits. Använd en tom lista om ingen sådan olöst fråga finns."
)


def apply_life_reference_policy(historical_system):
    """Apply the new policy without changing historical prompt constants."""
    result = historical_system
    for before, after in ANCHOR_REPLACEMENTS:
        if result.count(before) != 1:
            raise ValueError("Historical life prompt changed; review the versioned reference policy")
        result = result.replace(before, after)
    return result + "\n\n" + ORIGIN_INSTRUCTION


def empirical_origin_errors(life, assignments):
    """No semantic inference: reject only explicit nonempirical support promotion.

    Existing validate_life remains responsible for malformed/unknown references.
    Base references keep their existing treatment. This does not certify that a
    quoted claim's meaning follows from an otherwise acceptable empirical ID.
    """
    by_id = {a["id"]: a for a in assignments}
    errors = []
    items = life.get("major_attributes", [])
    if not isinstance(items, list):
        return errors  # Existing validator reports the malformed ledger.
    for item in items:
        if not isinstance(item, dict) or item.get("origin") != "empirical_assignment":
            continue
        ids = item.get("component_ids")
        if not isinstance(ids, list) or not all(isinstance(i, str) for i in ids):
            continue  # Existing schema errors must be reported as schema errors.
        bad = {ident: by_id[ident].get("origin") for ident in ids
               if ident in by_id and by_id[ident].get("origin") in
               {"model_prior_assignment", "model_plausibility_edit", "derived"}}
        if bad:
            errors.append("major_attributes " + str(item.get("attribute")) +
                          ": empirical_assignment cannot promote modeled/derived input origins " +
                          json.dumps(bad, ensure_ascii=False, sort_keys=True) +
                          ". Conservatively label this combined claim model_prior_assignment; "
                          "retain component_ids and explain the original source origins in reason. "
                          "This does not mean every part of the claim lacks empirical support. "
                          "Do not change source values.")
    return errors


class FixedBaseConflict(RuntimeError):
    """Terminal model disagreement, intentionally not a JSON-format ValueError."""
    def __init__(self, diagnostic):
        self.diagnostic = copy.deepcopy(diagnostic)
        super().__init__("editor unresolved fixed-base conflict (model judgment, not a proven contradiction); "
                         "original facts preserved; no life/writer dispatched: " +
                         json.dumps(diagnostic, ensure_ascii=False, sort_keys=True))


def fixed_base_conflict(proposal, base_context, assignments):
    """Detect explicit declarations or attempted fixed-field edits, never prose.

    A model can still retain an unusual case or make a permitted component edit.
    An unknown non-base component ID remains an ordinary schema error/retry.
    """
    if not isinstance(proposal, dict):
        return None  # Existing editor schema validation handles this.
    known_components = {a["id"] for a in assignments}
    fixed_ids = {"base:" + key for key in base_context}
    conflicts = []
    edits = proposal.get("edits")
    for edit in edits if isinstance(edits, list) else []:
        if not isinstance(edit, dict) or not isinstance(edit.get("id"), str):
            continue
        ident = edit["id"]
        canonical = ident if ident.startswith("base:") else "base:" + ident
        if ident not in known_components and canonical in fixed_ids:
            conflicts.append({"ids": [canonical], "reason": edit.get("reason"),
                              "proposed_edit": copy.deepcopy(edit),
                              "detection": "attempted_fixed_base_edit"})
    # Recognized immutable edits stop even if the model omits the new field.
    # Otherwise use ordinary schema validation for a malformed declaration.
    declared = proposal.get("unresolved_fixed_conflicts", [])
    if not conflicts:
        if not isinstance(declared, list):
            raise ValueError("unresolved_fixed_conflicts must be an array")
        for item in declared:
            if (not isinstance(item, dict) or not isinstance(item.get("ids"), list)
                    or not item["ids"] or not all(isinstance(i, str) and i in fixed_ids for i in item["ids"])
                    or not isinstance(item.get("reason"), str) or not item["reason"].strip()):
                raise ValueError("Fixed-base conflict needs existing base: IDs and a model reason")
            conflicts.append({**copy.deepcopy(item), "detection": "declared_unresolved_fixed_base"})
    if not conflicts:
        return None
    return {"version": EDITOR_POLICY, "status": "unresolved_fixed_base_conflict",
            "assessment_type": "model_judgment_not_fact", "original_facts_changed": False,
            "downstream_generation_allowed": False, "conflicts": conflicts}
