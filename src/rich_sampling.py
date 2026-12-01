"""Prepared statistical sampling, separate from narrative orchestration.

One prepared sampler owns immutable source models and returns independent rows at
stable global indices. Initialization and registry hashing happen once per worker.
"""
import random
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from grounded_population import PopulationSampler

ROOT = Path(__file__).resolve().parents[1]


@dataclass(frozen=True)
class PreparedRichSampler:
    sample_one: Callable
    registry: dict


def prepare_rich_sampler(seed, root=ROOT, resource_strength=1.0, *,
                         include_child_health=True, include_child_family=True,
                         recipe="rich-swedish-development-0.24", persist_joint_state=False,
                         migration_scenario=None, name_model="auto", compact_identity=False):
    """Prepare sources once; sample_one(index) preserves the existing RNG streams."""
    # Local import keeps the public compatibility entry point cycle-free.
    from rich_pipeline import (RELIABILITY_RECIPES, RELIGIOUS_PRACTICE_RECIPE,
        HISTORY_PERSONALITY_RECIPES, PERSONALITY_RECIPES, ASPECT_RECIPES,
        JOINT_PERSONALITY_RECIPES, digest, component_constraints)
    if recipe not in RELIABILITY_RECIPES:
        raise ValueError("Unsupported current sampling recipe")
    if name_model == "auto":
        name_model = "dependent" if recipe == RELIGIOUS_PRACTICE_RECIPE else "independent"
    if name_model not in {"independent", "dependent", "evidence", "family-birthplaces"}:
        raise ValueError("Unknown name model")
    from rich_migration_integration import check_options as check_migration_options
    check_migration_options(migration_scenario, recipe)
    if type(persist_joint_state) is not bool:
        raise TypeError("persist_joint_state must be a boolean")
    if persist_joint_state and recipe not in HISTORY_PERSONALITY_RECIPES:
        raise ValueError("Joint state persistence requires recipe 0.29 or 0.30")
    if isinstance(seed, bool) or not isinstance(seed, int):
        raise ValueError("seed must be an integer")
    if type(include_child_health) is not bool:
        raise TypeError("include_child_health must be a boolean")
    if type(include_child_family) is not bool:
        raise TypeError("include_child_family must be a boolean")
    from rich_components import load_registry, sample_components
    from rich_households import HouseholdSampler
    from rich_resources import load_resource_model, prepare_resources, sample_resources
    from rich_health_crime import HealthCrimeSampler
    from rich_household_assets import HouseholdAssetsSampler, VERSION as ASSETS_VERSION
    from rich_life_history import (LifeHistorySampler, VERSION as LIFE_HISTORY_VERSION,
                                   NEW_IDS as LIFE_HISTORY_IDS, LOSS_LABELS, PARITY_LABELS,
                                   AFFILIATION_LABELS, IMPORTANCE_LABELS)
    from rich_crime_history import CrimeHistorySampler
    from rich_housing import HousingSampler
    from rich_child_health import ChildHealthSampler, child_health_rng
    from rich_child_family import ChildFamilySampler, child_family_rng
    registry = load_registry(root)
    names = identity = None
    if name_model == "dependent":
        from rich_name_dependencies import DependentNameSampler, KEY
        names = DependentNameSampler(root)
    elif name_model == "evidence":
        from rich_name_evidence_sampler import EvidenceNameSampler, KEY
        names = EvidenceNameSampler(root)
    elif name_model == "family-birthplaces":
        from rich_name_birthplaces import FamilyBirthplaceSampler, KEY
        options = {"compact_receipts": True} if compact_identity else {}
        identity = FamilyBirthplaceSampler(root, **options)
        registry[KEY] = identity.metadata()
        registry["sources"].update(identity.sources)
        registry["input_hashes"].update(identity.input_hashes)
        registry["input_hashes"].update(identity.code_hashes)
    if names is not None:
        registry[KEY] = names.metadata()
        registry["sources"].update(names.sources)
        registry["input_hashes"].update(names.input_hashes)
    attendance_model = None
    if recipe == RELIGIOUS_PRACTICE_RECIPE:
        from rich_religious_practice import AttendanceModel
        attendance_model = AttendanceModel(root)
        registry["sources"].update(attendance_model.sources)
        registry["input_hashes"].update(attendance_model.input_hashes)
        registry["religious_practice_module"] = attendance_model.metadata()
    sampler = PopulationSampler(root)
    households = HouseholdSampler(root, migration_scenario=migration_scenario)
    if migration_scenario is not None:
        from rich_migration_integration import prepare as prepare_migration
        prepare_migration(households, registry)
    resources = load_resource_model(root, association_strength=resource_strength)
    health = HealthCrimeSampler(root)
    assets = HouseholdAssetsSampler(root)
    life_history = LifeHistorySampler(root)
    crime_history = CrimeHistorySampler(root)
    housing = HousingSampler(root)
    child_health = ChildHealthSampler(root) if include_child_health else None
    child_family = ChildFamilySampler(root) if include_child_family else None
    registry["sources"].update(households.sources)
    registry["input_hashes"].update(households.input_hashes)
    registry["sources"].update(resources["sources"])
    registry["input_hashes"].update(resources["input_hashes"])
    registry["resource_dependency_module"] = resources
    registry["sources"].update(health.sources)
    registry["input_hashes"].update(health.input_hashes)
    registry["health_crime_module"] = health.registry_metadata()
    registry["sources"].update(assets.sources)
    registry["input_hashes"].update(assets.input_hashes)
    registry["household_assets_module"] = {
        "version": ASSETS_VERSION, "mode": "one focal-person household projection per persona",
        "size_association": "independence in single-record sampling; not a measured association",
        "sources": list(assets.sources),
        "limits": "Household and object rates retain their source units. Household-size proxy and inventory joins are model assumptions."}
    registry["household_module"] = {"version": "rich-households-0.1", "sampling_unit": "person",
                                     "components": ["household_person_position", "household_resident_child_count_group", "migration_residence_history", "foreign_birth_country"]}
    registry["sources"].update(life_history.sources)
    registry["input_hashes"].update(life_history.input_hashes)
    registry["life_history_module"] = {
        "version": LIFE_HISTORY_VERSION, "components": list(LIFE_HISTORY_IDS),
        "source_ids": list(life_history.sources), "unit": "person",
        "rng_scope": "rich-life-history:{seed}:{persona_uuid}",
        "birth_year_rule": "explicit birth_year or grounded_dossier.population_reference_year minus age",
        "allow_scope_transport": life_history.allow_scope_transport,
        "rounded_zero_percent": life_history.rounded_zero_percent,
        "positive_parity_tilt_years": life_history.parity_tilt_years,
        "limits": [
            "Parental loss0–21 is measured current-age stock; adult loss by18 uses rounded Sweden-born historical marginals and a modeled joint. Distant/foreign-born cohort transport is an unvalidated sensitivity prior.",
            "Own registered-child parity preserves existing childlessness. Age interpolation/extrapolation, younger positive-count tilt and foreign-born transport are modeled; household child counts are compatibility context only.",
            "Pew affiliation and importance come from a Swedish-language adult survey with limited minority coverage/precision. Rounded-zero priors and a raked joint are modeled; existing SOM belief/prayer/attendance are retained.",
            "No cause, trauma, exact child ages/residence, current parental survival or mandatory religion/bereavement story is inferred."],
    }
    registry["sources"].update(crime_history.sources)
    registry["input_hashes"].update(crime_history.input_hashes)
    registry["crime_history_module"] = crime_history.registry_metadata()
    registry["crime_history_module"]["rng_scope"] = "rich-crime-history:{seed}:{persona_uuid}"
    registry["sources"].update(housing.sources)
    registry["input_hashes"].update(housing.input_hashes)
    registry["housing_module"] = housing.registry_metadata()
    registry["housing_module"]["rng_scope"] = "rich-housing:{seed}:{persona_uuid}"
    if child_health is not None:
        registry["sources"].update(child_health.sources)
        registry["input_hashes"].update(child_health.input_hashes)
        registry["child_health_module"] = child_health.registry_metadata()
    if child_family is not None:
        registry["sources"].update(child_family.sources)
        registry["input_hashes"].update(child_family.input_hashes)
        registry["child_family_module"] = child_family.registry_metadata()
    personality_model = None
    aspect_model = None
    joint_sampler = history_sampler = state_api = None
    if recipe in PERSONALITY_RECIPES:
        from rich_personality import MODEL, MODEL_SHA256, VERSION as PERSONALITY_VERSION, load_model, source_metadata
        personality_model = load_model()
        source = source_metadata(personality_model)
        registry["sources"][source["id"]] = source
        registry["input_hashes"][str(MODEL.relative_to(root))] = MODEL_SHA256
        registry["personality_module"] = {
            "version": PERSONALITY_VERSION, "source_id": source["id"],
            "model_sha256": MODEL_SHA256,
            "rng_scope": "rich-personality:{seed}:{persona_uuid}",
            "adult_scope": "16–65; 66+ uses a labeled 55–65 proxy; under-16 has no adult scores",
            "method": "survey-weighted age/sex cell means and joint covariance; multivariate normal model"}
        if recipe in ASPECT_RECIPES:
            from rich_personality_aspects import (MODEL as ASPECT_MODEL, MODEL_SHA256 as ASPECT_SHA,
                VERSION as ASPECT_VERSION, AGE_SCOPE_POLICY, load_model as load_aspects)
            aspect_model = load_aspects()
            registry["sources"][aspect_model["source_id"]] = {
                "id": aspect_model["source_id"], "url": aspect_model["source_url"],
                "year": aspect_model["source_year"], "population": aspect_model["population"],
                "n": aspect_model["sample_n"], "limitations": aspect_model["assumption"]}
            registry["sources"][aspect_model["bridge_source_id"]] = {
                "id": aspect_model["bridge_source_id"], "url": aspect_model["bridge_source_url"],
                "year": 2017, "population": "BFI-2/BFAS validation sample, not Swedish PIAAC",
                "limitations": aspect_model["bridge_note"]}
            registry["input_hashes"][str(ASPECT_MODEL.relative_to(root))] = ASPECT_SHA
            registry["aspect_module"] = {
                "version": ASPECT_VERSION, "source_id": aspect_model["source_id"],
                "model_sha256": ASPECT_SHA, "bridge": aspect_model["assumption"],
                "age_scope_policy": AGE_SCOPE_POLICY,
                "rng_scope": "rich-personality-aspects:{seed}:{persona_uuid}"}
    if recipe in JOINT_PERSONALITY_RECIPES:
        from rich_personality_integration import prepare
        joint_sampler = prepare(sampler, registry)
        if recipe in HISTORY_PERSONALITY_RECIPES:
            from rich_personality_history_integration import prepare as prepare_history
            history_sampler = prepare_history(joint_sampler, registry, root)
            if persist_joint_state:
                from rich_personality_state_integration import prepare as prepare_state
                state_api = prepare_state(history_sampler, aspect_model, registry)
    life_labels = {
        "parental_loss_by_current_age": LOSS_LABELS, "parental_loss_by_age18": LOSS_LABELS,
        "registered_own_child_count_group": PARITY_LABELS,
        "personal_religious_affiliation": AFFILIATION_LABELS,
        "religion_personal_importance": IMPORTANCE_LABELS}
    if identity is not None:
        registry["sources"].update(identity.sources)
    registry_sha256 = digest(registry)

    def sample_one(i):
        if isinstance(i, bool) or not isinstance(i, int) or i < 0:
            raise ValueError("index must be a non-negative integer")
        base = sampler.sample_one(seed, i, identity_sampler=identity)
        context = {"age": base["age"], "registered_sex": base["sex"],
                   "civil_status": base["marital_status"], "base_background": base["background"],
                   "employee_status": base["employment_status"]}
        components = sample_components(registry, context, random.Random(f"rich-components:{seed}:{i}"))
        if attendance_model is not None:
            components = attendance_model.enrich(components, base, seed, base["uuid"], copy_components=False)
        coupled = sample_resources(prepare_resources(components["assignments"], resources, context, copy_assignments=False),
                                   random.Random(f"rich-resources:{seed}:{i}"), copy_assignments=False)
        components["assignments"] = coupled["assignments"]
        components["assumptions"].extend(coupled["assumptions"])
        components["resource_receipt"] = coupled["resource_receipt"]
        components = health.enrich(components, base, random.Random(f"rich-health:{seed}:{i}"), copy_components=False)
        household = households.sample(base, random.Random(f"rich-households:{seed}:{i}"))
        for key in ("assignments", "unavailable", "assumptions"):
            components[key].extend(household[key])
        asset_result = assets.sample(base, random.Random(f"rich-assets:{seed}:{i}"),
                                     assignments=components["assignments"], household_context={"id": base["uuid"]})
        for key in ("assignments", "unavailable", "assumptions"):
            components[key].extend(asset_result[key])
        components["household_assets_receipt"] = {k: v for k, v in asset_result.items() if k not in {"assignments", "unavailable", "assumptions"}}
        # New stages have their own person-ID streams. Adding a history draw
        # cannot consume randomness from existing demographics or components.
        life_scope = f"rich-life-history:{seed}:{base['uuid']}"
        history_base = dict(base)
        history_base.setdefault("birth_year", base["grounded_dossier"]["population_reference_year"] - base["age"])
        life_result = life_history.sample(history_base, random.Random(life_scope),
                                           assignments=components["assignments"])
        for assignment in life_result["assignments"]:
            assignment["value_labels"] = dict(life_labels[assignment["id"]])
        for key in ("assignments", "unavailable", "assumptions"):
            components[key].extend(life_result[key])
        components["life_history_receipt"] = {
            **{k: v for k, v in life_result.items() if k not in {"assignments", "unavailable", "assumptions"}},
            "rng_scope": life_scope, "population_reference_year": base["grounded_dossier"]["population_reference_year"],
            "derived_or_explicit_birth_year": history_base["birth_year"]}
        crime_scope = f"rich-crime-history:{seed}:{base['uuid']}"
        crime_result = crime_history.sample(base, random.Random(crime_scope),
                                            existing_assignments=components["assignments"])
        for key in ("assignments", "unavailable", "assumptions"):
            components[key].extend(crime_result[key])
        components["crime_history_receipt"] = {
            "adapter_version": registry["crime_history_module"]["version"], "rng_scope": crime_scope,
            "transport": crime_history.transport, "residence_proxy": crime_history.residence_proxy,
            "prior_odds_multiplier": crime_history.prior_odds_multiplier,
            "assignment_ids": [a["id"] for a in crime_result["assignments"]],
            "unavailable_ids": [a["id"] for a in crime_result["unavailable"]]}
        housing_scope = f"rich-housing:{seed}:{base['uuid']}"
        housing_result = housing.sample(base, random.Random(housing_scope))
        for key in ("assignments", "unavailable", "assumptions"):
            components[key].extend(housing_result[key])
        components["housing_receipt"] = {**housing_result["receipt"], "rng_scope": housing_scope}
        if child_health is not None:
            components = child_health.enrich(components, base, child_health_rng(seed, base["uuid"]), copy_components=False)
            components["child_health_receipt"]["rng_scope"] = f"rich-child-health:{seed}:{base['uuid']}"
        if child_family is not None:
            components = child_family.enrich(components, base, child_family_rng(seed, base["uuid"]), copy_components=False)
            components["child_family_receipt"]["rng_scope"] = f"rich-child-family:{seed}:{base['uuid']}"
        # Personality/history receipts hash the complete base. Finalize the
        # identifier before creating those receipts, without changing RNG keys.
        if names is not None:
            base = names.apply(base, seed, components["assignments"])
        if joint_sampler is not None:
            from rich_personality_integration import bundle
            if history_sampler is not None:
                from rich_personality_history_integration import bundle as history_bundle, lock_histories
                joint = history_bundle(base, seed, history_sampler, components["assignments"], aspect_model)
                if joint["personality_history_receipt"]["status"] == "conditioned_research":
                    lock_histories(components["assignments"])
            else:
                joint = bundle(base, seed, joint_sampler, aspect_model)
            components["assignments"].extend(joint.pop("assignments"))
            components.update(joint)
        elif personality_model is not None:
            from rich_personality import assignment as personality_assignment, sample as sample_personality
            personality = sample_personality(base, seed, personality_model)
            components["personality_receipt"] = personality or {
                "version": registry["personality_module"]["version"], "status": "outside_adult_source_scope",
                "age": base["age"], "score_policy": "no adult Big Five score under 16"}
            if personality is not None:
                components["assignments"].append(personality_assignment(personality))
                if aspect_model is not None:
                    from rich_personality_aspects import assignment as aspect_assignment, sample as sample_aspects
                    aspects = sample_aspects(base, seed, personality, aspect_model)
                    components["aspect_receipt"] = aspects
                    components["assignments"].append(aspect_assignment(aspects))
        errors = component_constraints(components["assignments"])
        if errors:
            raise ValueError("Sampled component constraints: " + "; ".join(errors))
        row = {"id": base["uuid"], "index": i, "seed": seed, "recipe": recipe,
               "base": base, "components": components,
               "registry_sha256": registry_sha256}
        if migration_scenario is not None:
            from rich_migration_integration import attach as attach_migration
            attach_migration(row, migration_scenario)
        if names is not None:
            from rich_name_dependencies import lock_country
            lock_country(components["assignments"])
        if state_api is not None:
            from rich_personality_state_integration import KEY, capture
            row[KEY] = capture(row, state_api)
        return row

    return PreparedRichSampler(sample_one, registry)

