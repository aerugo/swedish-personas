"""Opt-in recipe0.28 ledger and frozen-input reconstruction for personality links."""
import copy
import hashlib
import json

import rich_personality as broad
import rich_personality_aspects as aspects
from rich_personality_joint import (VERSION, FIT, FIT_SHA, CROSSWALK, CROSSWALK_SHA,
                                    JointPersonalitySampler, digest, read_frozen)
from rich_personality_target import from_population_sampler

RELATIONSHIP_ID = "piaac_swe_employee_common_education_personality_association"
POLICY = "generator-calibrated-point-coefficients-strength1-0.1"


def prepare(population_sampler, registry):
    weights, target = from_population_sampler(population_sampler)
    sampler = JointPersonalitySampler(weights, strength=1, target_scope=target["target_scope"])
    registry["personality_joint_module"] = {"policy": POLICY, "target": target,
        "target_weights": weights, "sampler": sampler.receipt}
    for source_id in target["source_ids"]:
        registry["sources"][source_id] = copy.deepcopy(population_sampler.sources[source_id])
    registry["sources"][RELATIONSHIP_ID] = {
        "id": RELATIONSHIP_ID, "url": sampler.fit["source_url"], "year": 2023,
        "population": sampler.fit["scope"], "n": sampler.fit["n"],
        "fit_sha256": FIT_SHA, "method": "weighted regularized domain associations; three common education categories; Fay BRR",
        "limitations": sampler.fit["limitations"] + target["assumptions"]}
    # Freeze runtime models and the keys supporting their common categorization.
    paths = [FIT, CROSSWALK, FIT.parent / "education_crosswalk_audit_2026-11-29.json"]
    paths += [FIT.parent / "raw" / name for name in sampler.fit["education_mapping"]["sources"]]
    for path in paths:
        relative = str(path.relative_to(population_sampler.root))
        registry["input_hashes"][relative] = hashlib.sha256(path.read_bytes()).hexdigest()
    return sampler


def bundle(base, seed, sampler, aspect_model=None):
    resolved, reason = sampler.resolve(base)
    personality = sampler.sample(base, seed)
    status = "linked" if resolved is not None and sampler.strength else "baseline_fallback"
    if not sampler.strength and reason is None:
        reason = "strength_zero"
    if personality is None:
        status = "outside_adult_personality_scope"
    receipt = {"version": VERSION, "status": status, "fallback_reason": reason,
        "cell_and_group": list(resolved) if resolved else None,
        "population_model_sha256": digest(sampler.receipt),
        "target_weights_sha256": sampler.receipt["target_weights_sha256"],
        "coefficient_sha256": sampler.receipt["coefficient_sha256"],
        "strength": sampler.strength, "parameter_seed": sampler.parameter_seed}
    result = {"assignments": [], "personality_receipt": personality or {
        "version": broad.VERSION, "status": "outside_adult_source_scope",
        "age": base["age"], "score_policy": "no adult Big Five score under 16"},
        "personality_joint_receipt": receipt}
    if personality is None:
        return result
    assignment = broad.assignment(personality)
    assignment["distribution"]["conditioning"]["joint_relationship"] = receipt
    if status == "linked":
        assignment["source_ids"].append(RELATIONSHIP_ID)
        assignment["distribution"]["kind"] = "generator_calibrated_education_occupation_personality"
        assignment["notes"].append("Små utbildnings- och yrkessamband har skattats i svenska PIAAC och kalibrerats till generatorns fördelning. Individuell variation kvarstår; sambanden är inte orsaksförklaringar eller obligatoriska textämnen.")
    result["assignments"].append(assignment)
    ap = aspects.sample(base, seed, personality, aspect_model)
    ap["upstream_joint_relationship"] = receipt
    aa = aspects.assignment(ap)
    aa["distribution"]["conditioning"]["upstream_joint_relationship"] = receipt
    if status == "linked":
        ap["source_ids"].append(RELATIONSHIP_ID)
        aa["source_ids"].append(RELATIONSHIP_ID)
    result["aspect_receipt"] = ap
    result["assignments"].append(aa)
    return result


def reconstruct(run, manifest, registry):
    """Recalculate target weights from archived base inputs; reject ledger drift."""
    from grounded_population import PopulationSampler
    module = registry.get("personality_joint_module")
    if not isinstance(module, dict) or module.get("policy") != POLICY:
        raise ValueError("Missing joint personality policy")
    required_code = {"src/rich_personality_joint.py", "src/rich_personality_target.py", "src/rich_personality_integration.py"}
    if not required_code <= set(manifest.get("source_code_hashes", {})):
        raise ValueError("Joint personality implementation not frozen")
    frozen = run / "source_inputs"
    population = PopulationSampler(frozen)
    weights, target = from_population_sampler(population)
    # Hash the archived implementation, not the current runtime implementation.
    target["population_code_sha256"] = manifest["source_code_hashes"]["src/grounded_population.py"]
    target["target_code_sha256"] = manifest["source_code_hashes"]["src/rich_personality_target.py"]
    if weights != module.get("target_weights") or target != module.get("target"):
        raise ValueError("Joint personality target differs from the frozen generator")
    relative = lambda path: path.relative_to(broad.MODEL.parents[3])
    fit = read_frozen(frozen / relative(FIT), FIT_SHA)
    crosswalk = read_frozen(frozen / relative(CROSSWALK), CROSSWALK_SHA)
    moments = read_frozen(frozen / relative(broad.MODEL), broad.MODEL_SHA256)
    sampler = JointPersonalitySampler(weights, strength=1, target_scope=target["target_scope"],
                                      fit=fit, crosswalk=crosswalk, moments=moments)
    if sampler.receipt != module.get("sampler"):
        raise ValueError("Joint personality sampler receipt differs")
    return sampler, read_frozen(frozen / relative(aspects.MODEL), aspects.MODEL_SHA256)


def validate_row(row, profile, sampler, aspect_model):
    expected = bundle(row["base"], row["seed"], sampler, aspect_model)
    components = row["components"]
    for key in ("personality_receipt", "personality_joint_receipt", "aspect_receipt"):
        if components.get(key) != expected.get(key):
            raise ValueError(row["id"] + ": joint personality receipt differs: " + key)
    if profile.get("personality_joint_receipt") != expected["personality_joint_receipt"]:
        raise ValueError(row["id"] + ": profile lost joint personality provenance")
    identifiers = {"personality_big_five", "personality_bfas_aspects"}
    for values in (components["assignments"], profile["initial_components"], profile["selected_components"]):
        found = [a for a in values if a["id"] in identifiers]
        if found != expected["assignments"]:
            raise ValueError(row["id"] + ": linked personality assignments changed")
