"""Opt-in recipe 0.29: fixed-history conditioning with reconstructable evidence."""
import copy
from pathlib import Path

import rich_personality as broad
import rich_personality_aspects as aspects
import rich_personality_integration as occupation
from rich_crime_history import PARENT, FRAUD
from rich_personality_history import HistoryPersonalitySampler
from rich_personality_joint import read_frozen

ROOT = Path(__file__).resolve().parents[1]
POLICY = "history-kandler-danish-co-source-reference-0.1"
EFFECT_ID = "bader_2025_single_co_all_background"
LOCK = "fixed-conditioning-history-anchor-0.1"
MODELS = {
    "research/rich_personas/personality/history_measurement_mappings_2026-11-29.json":
        "3bf3d3b550e40d6f9d7593dd050ee1a617cdace563e1f51096f30622a0b7b48f",
    "research/rich_personas/personality/crime_relationship_extraction_2026-11-29.json":
        "a2228c4f18b99fa11816491072defb90a047b471a602c5f888369ef45127a49d",
}
ASSUMPTIONS = [
    "Danish nontraffic conviction coefficient transported to Swedish broader cumulative lagforing: unvalidated outcome/window assumption.",
    "Background-adjusted effect transported across unmeasured differences in adjustment sets and source selection.",
    "History marginal calibrated within each occupation/education/source-history cell; direct job/education history independence retained by design, not established empirically.",
    "Existing Brå cohort/residence/survival transport labels remain; no inferred actual residence history.",
    "Fraud has no further personality relationship conditional on parent history; indirect associations can emerge.",
]


def load(joint, root):
    mapping_file, effect_file = [read_frozen(root / p, sha) for p, sha in MODELS.items()]
    mapping = mapping_file["mappings"]["kandler2019"]
    effect = next(e for e in effect_file["effects"] if e["domain"] == "CO")
    sampler = HistoryPersonalitySampler(joint, mapping, coefficient=effect["b_log_odds"],
        strength=1, effect_source=EFFECT_ID, assumptions=ASSUMPTIONS)
    return sampler, effect_file, effect


def prepare(joint, registry, root=ROOT):
    sampler, source, effect = load(joint, root)
    registry["input_hashes"].update(MODELS)
    registry["personality_history_module"] = {
        "policy": POLICY, "editor_lock": LOCK, "production_active": False,
        "sampler": sampler.receipt, "effect": effect, "input_hashes": dict(MODELS)}
    registry["sources"][EFFECT_ID] = {
        "id": EFFECT_ID, "url": source["source"]["institutional_url"], "year": 2025,
        "population": source["population"], "outcome": source["outcome"],
        "model": source["model"], "effect": effect, "limitations": list(ASSUMPTIONS)}
    mapping = sampler.mapping
    registry["sources"][mapping["source_id"]] = {
        "id": mapping["source_id"], "url": mapping["source_url"], "year": 2019,
        "population": "German self-report sample; not Swedish population norms",
        "reported_n": mapping["reported_n"], "instruments": mapping["instruments"],
        "limitations": mapping["assumptions"]}
    return sampler


def history_bundle(assignments):
    """Canonical source history without the integration-only editorial lock."""
    result = []
    for a in assignments:
        if a["id"] in {PARENT, FRAUD}:
            item = copy.deepcopy(a)
            if item.get("conditioning_lock") == LOCK:
                del item["conditioning_lock"]
                prior = item.pop("pre_conditioning_editable")
                item.pop("editable", None)
                if prior["present"]:
                    item["editable"] = prior["value"]
            result.append(item)
    return {"assignments": result}


def lock_histories(assignments):
    for a in assignments:
        if a["id"] in {PARENT, FRAUD}:
            a["pre_conditioning_editable"] = {"present": "editable" in a, "value": a.get("editable")}
            a["editable"] = False
            a["conditioning_lock"] = LOCK


def bundle(base, seed, sampler, assignments, aspect_model=None):
    result = occupation.bundle(base, seed, sampler.joint, aspect_model)
    conditioned = sampler.sample(base, seed, history_bundle(assignments))
    receipt = conditioned["receipt"]
    result["personality_history_receipt"] = receipt
    if receipt["status"] != "conditioned_research":
        return result
    personality = conditioned["profile"]
    result["personality_receipt"] = personality
    aa = broad.assignment(personality)
    aa["source_ids"] = list(dict.fromkeys(aa["source_ids"] + [occupation.RELATIONSHIP_ID]))
    aa["distribution"]["kind"] = "research_history_conditioned_occupation_personality"
    aa["distribution"]["conditioning"].update(
        joint_relationship=result["personality_joint_receipt"], history_relationship=receipt)
    aa["notes"].append("Forskningsantagande: ett svagt importerat samband används för att dra personlighet givet en redan fastställd historik. Det är ingen orsaksförklaring, ingen svensk uppmätt individegenskap och inget obligatoriskt textämne.")
    ap = aspects.sample(base, seed, personality, aspect_model)
    ap["source_ids"] = list(dict.fromkeys(ap["source_ids"] + aa["source_ids"]))
    ap["upstream_joint_relationship"] = result["personality_joint_receipt"]
    ap["upstream_history_relationship"] = receipt
    aspect_assignment = aspects.assignment(ap)
    aspect_assignment["distribution"]["conditioning"].update(
        upstream_joint_relationship=result["personality_joint_receipt"],
        upstream_history_relationship=receipt)
    result["assignments"] = [aa, aspect_assignment]
    result["aspect_receipt"] = ap
    return result


def reconstruct(run, manifest, registry):
    joint, aspect_model = occupation.reconstruct(run, manifest, registry)
    required = {"src/rich_personality_history.py", "src/rich_personality_history_integration.py"}
    if not required <= set(manifest.get("source_code_hashes", {})):
        raise ValueError("History implementation not frozen")
    for path, sha in MODELS.items():
        if manifest.get("source_input_hashes", {}).get(path) != sha:
            raise ValueError("History input not frozen: " + path)
    sampler, _, effect = load(joint, run / "source_inputs")
    expected = {"policy": POLICY, "editor_lock": LOCK, "production_active": False,
                "sampler": sampler.receipt, "effect": effect, "input_hashes": dict(MODELS)}
    if registry.get("personality_history_module") != expected:
        raise ValueError("History policy or source receipt differs")
    return sampler, aspect_model


def validate_row(row, profile, sampler, aspect_model):
    components = row["components"]
    expected = bundle(row["base"], row["seed"], sampler, components["assignments"], aspect_model)
    for key in ("personality_receipt", "personality_joint_receipt", "personality_history_receipt", "aspect_receipt"):
        if components.get(key) != expected.get(key):
            raise ValueError(row["id"] + ": history/personality receipt differs: " + key)
    for key in ("personality_joint_receipt", "personality_history_receipt"):
        if profile.get(key) != expected[key]:
            raise ValueError(row["id"] + ": profile lost history/personality provenance")
    ids = {"personality_big_five", "personality_bfas_aspects"}
    linked = expected["personality_history_receipt"]["status"] == "conditioned_research"
    anchors = history_bundle(components["assignments"])["assignments"]
    if linked:
        lock_histories(anchors)
    for values in (components["assignments"], profile["initial_components"], profile["selected_components"]):
        if [a for a in values if a["id"] in ids] != expected["assignments"]:
            raise ValueError(row["id"] + ": history-conditioned personality changed")
        if linked and [a for a in values if a["id"] in {PARENT, FRAUD}] != anchors:
            raise ValueError(row["id"] + ": conditioning history changed")
