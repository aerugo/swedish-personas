"""Narrow, replayable correction of explicit life-ledger provenance metadata."""
import copy

VERSION = "major-attribute-origin-repair-0.2"
HEALTH_REFERENCE_POLICY = "exact-positive-health-reference-0.1"
NONEMPIRICAL = frozenset(("model_prior_assignment", "model_plausibility_edit", "derived"))
BASE_FACT_FIELDS = frozenset(("background", "education_level", "country_of_birth",
                             "marital_status", "occupation", "sex", "kommun", "lan"))


def repair_origin_labels(life, assignments, base=None):
    """Return a copy and exact changes; never infer anything from biographical text.

    Correct an empirical label contradicted by an explicitly cited component.
    Also recover a misplaced base reference only when the whole reason is that
    reference, the reference list is empty, and the value is an exact string
    match to a supported fixed base value (apart from case/outer whitespace).
    This repairs serialization, not the semantic meaning of the attribute.
    """
    result = copy.deepcopy(life)
    changes = []
    if not isinstance(result, dict) or not isinstance(result.get("major_attributes"), list):
        return result, changes
    items = assignments.get("items", []) if isinstance(assignments, dict) else assignments
    if not isinstance(items, list):
        return result, changes
    origins = {item["id"]: item.get("origin") for item in items
               if isinstance(item, dict) and isinstance(item.get("id"), str)}
    for index, item in enumerate(result["major_attributes"]):
        if not isinstance(item, dict) or item.get("origin") != "empirical_assignment":
            continue
        ids = item.get("component_ids")
        if not isinstance(ids, list) or not all(isinstance(ident, str) for ident in ids):
            continue
        if not isinstance(item.get("reason"), str):
            continue
        reason = item["reason"].strip()
        # The life prompt exposes these observations under this exact base key.
        # Recover only a misplaced reference to one verbatim positive endpoint;
        # do not interpret diagnoses, negative answers or combined statements.
        if (ids == [] and reason in {"base:health_observations", "Sourced from base:health_observations"}
                and isinstance(base, dict) and isinstance(item.get("value"), str)):
            from rich_health_crime import base_health_context
            # Generation supplies the full base; receipt reconstruction supplies
            # its already-frozen projection. Both must yield the identical log.
            observations = (base_health_context(base) if "grounded_dossier" in base
                            else base.get("health_observations", []))
            if not isinstance(observations, list):
                observations = []
            matches = [observation for observation in observations
                       if isinstance(observation, dict) and observation.get("value") is True
                       and isinstance(observation.get("indicator"), str)
                       and observation["indicator"].strip().casefold() == item["value"].strip().casefold()]
            if len(matches) == 1:
                item["component_ids"] = ["base:health_observations"]
                changes.append({"policy": HEALTH_REFERENCE_POLICY,
                                "kind": "recover_exact_positive_health_reference",
                                "index": index, "path": "major_attributes[%d].component_ids" % index,
                                "before": [], "after": item["component_ids"].copy(),
                                "basis": {"reason": item["reason"], "indicator": matches[0]["indicator"],
                                          "value": True, "ledger_value": item["value"],
                                          "comparison": "exact positive endpoint, case and outer whitespace only"},
                                "meaning": "Only the explicit reference is restored; no health value, origin or life text changes"})
                continue
        field = reason.removeprefix("base:")
        value = base.get(field) if isinstance(base, dict) else None
        if (ids == [] and reason == "base:" + field and field in BASE_FACT_FIELDS
                and isinstance(value, str) and value.strip()
                and isinstance(item.get("value"), str)
                and item["value"].strip().casefold() == value.strip().casefold()):
            item["component_ids"] = [reason]
            changes.append({"policy": VERSION, "kind": "recover_explicit_base_reference",
                            "index": index, "attribute": item.get("attribute"),
                            "path": "major_attributes[%d].component_ids" % index,
                            "before": [], "after": [reason],
                            "basis": {"reason": item["reason"], "base_field": field,
                                      "base_value": value, "ledger_value": item["value"],
                                      "comparison": "casefold and outer whitespace only"},
                            "meaning": "Explicit reference relocated; no value, origin, reason or life text changed"})
            continue
        unsupported = {ident: origins[ident] for ident in ids if origins.get(ident) in NONEMPIRICAL}
        if not unsupported:
            continue
        before = {"origin": item["origin"], "reason": item["reason"]}
        item["origin"] = "model_prior_assignment"
        item["reason"] = (item["reason"].rstrip() + " Ursprungsnormalisering: " +
                          ", ".join(ident + "=" + unsupported[ident] for ident in sorted(unsupported)) +
                          "; komponentvärden och sakuppgift oförändrade.")
        changes.append({"index": index, "attribute": item.get("attribute"),
                        "component_origins": unsupported, "before": before,
                        "after": {"origin": item["origin"], "reason": item["reason"]}})
    return result, changes
