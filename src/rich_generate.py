"""Generate evidence-backed rich biographies in the Swedish Personas repository.

Example: python src/rich_generate.py --output artifacts/rich/dev01 --size 4
         --seed 2026112803 --key-file /path/to/key --review
"""
import argparse
import hashlib
import json
import random
from pathlib import Path

from inference_client import GroundedClient, NVIDIA_URL
from rich_batch import GracefulStop, run_bounded
from rich_model_policy import client_options
from rich_run_inputs import request_policy, freeze_request_inputs, freeze_hashes
from rich_pipeline import (RECIPE, ORIGIN_REPAIR_RECIPE, PERSONALITY_RECIPE, ASPECT_RECIPE, JOINT_PERSONALITY_RECIPE, HISTORY_PERSONALITY_RECIPE, RELIGIOUS_PRACTICE_RECIPE, REVIEWER_MODEL, WRITER_MODEL, WRITER_STYLES, cohort_summary,
                           digest, generation_contract, review_person, run_person, sample_rich,
                           source_code_hashes, write_json, write_fixed_json, writer_contract,
                           StageRunner, StageValidationExhausted, DrainRequested)
from rich_reliability import FixedBaseConflict


class AutomaticQualityQuarantined(ValueError):
    pass


def failure_record(person_id, error):
    """Keep an editor disagreement distinct from transport or format failures."""
    failure = {"id": person_id, "error": str(error)}
    if isinstance(error, FixedBaseConflict):
        failure.update(status=error.diagnostic["status"], stage="editor",
                       assessment_type="model_judgment_not_fact",
                       diagnostic_path=f"stages/{person_id}/editor_conflict.json")
    elif isinstance(error, StageValidationExhausted):
        failure.update(status="validation_exhausted", stage=error.stage,
                       validation_attempts=error.attempts,
                       retry_policy="bounded_attempts_exhausted_no_new_draw_or_blind_redispatch")
    elif isinstance(error, AutomaticQualityQuarantined):
        failure.update(status="automatic_quality_quarantined", stage="automatic_quality",
                       retry_policy="terminal_quality_outcome_no_redispatch")
    return failure


def explicit_population_indices(path, size, population_size):
    """Use a declared shard of stable population indices, never resample it."""
    raw = Path(path).read_bytes()
    indices = json.loads(raw)
    if (type(population_size) is not int or population_size < 1 or
            not isinstance(indices, list) or not indices or len(indices) != size or
            any(type(i) is not int or not 0 <= i < population_size for i in indices) or
            len(set(indices)) != len(indices)):
        raise ValueError("Explicit population indices require a nonempty unique integer list, "
                         "size equal to its length, and indices within population-size")
    return indices, {"method": "explicit_population_indices", "population_size": population_size,
                     "indices": indices, "indices_file_sha256": hashlib.sha256(raw).hexdigest(),
                     "replacement_policy": "none"}, raw


def select_development_rows(rows, indices, cohort_role):
    """Select declared diagnostics from an ordinary sampled pool, never replacements."""
    if indices is None:
        return rows, None
    if cohort_role != "development":
        raise ValueError("Targeted indices are development only; validation/challenge requires the full sample")
    try:
        chosen = [int(value.strip()) for value in indices.split(",")]
    except (TypeError, ValueError):
        raise ValueError("Development indices must be comma-separated integers")
    if not chosen or len(set(chosen)) != len(chosen) or any(i < 0 or i >= len(rows) for i in chosen):
        raise ValueError("Development indices must be unique and within the sampled pool")
    selected = [rows[i] for i in chosen]
    return selected, {"version": "targeted-development-selection-0.1",
                      "source_pool_size": len(rows), "full_pool_sha256": digest(rows),
                      "indices": chosen, "selected_ids": [row["id"] for row in selected],
                      "purpose": "Explicit targeted development; not a representative validation sample"}


def main():
    # Install before sampling/freezing too: an early scheduler warning must not
    # become a request dispatch once local preparation eventually completes.
    with GracefulStop() as stop:
        return _main(stop)


def _main(stop):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--output", type=Path, required=True)
    ap.add_argument("--size", type=int, default=16)
    ap.add_argument("--seed", type=int, default=2026112803)
    ap.add_argument("--population-size", type=int,
                    help="Choose --size stable indices uniformly from this full statistical population")
    population_method = ap.add_mutually_exclusive_group()
    population_method.add_argument("--population-sample-seed", type=int, default=2026120102)
    population_method.add_argument("--population-indices-file", type=Path,
                    help="Exact JSON array of population indices for this shard; requires matching size and population-size")
    ap.add_argument("--limit-new-profiles", type=int,
                    help="Bound a pilot/resume dispatch; pending records remain explicitly incomplete")
    ap.add_argument("--narrative-seed", type=int, default=0,
                    help="Independent emphasis seed; does not change sampled people or components")
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--model", default=WRITER_MODEL)
    ap.add_argument("--base-url", default=NVIDIA_URL,
                    help="Inference API base URL; existing NVIDIA/loopback transport restrictions apply")
    ap.add_argument("--transport-attempts", type=int, choices=(1, 2, 3), default=3,
                    help="Maximum HTTP attempts per stage attempt; use 1 for bounded comparisons")
    ap.add_argument("--transport-policy", choices=("legacy", "safe-rejections"), default="legacy",
                    help="safe-rejections retries only explicit HTTP429 responses within the attempt limit")
    ap.add_argument("--writer-style", choices=WRITER_STYLES, default="legacy",
                    help="Opt-in Swedish style guide; legacy remains the default writer")
    ap.add_argument("--life-material", choices=("connected", "concrete-notes"), default="connected",
                    help="Development life material and seeded background entrypoints; prose guide stays unchanged")
    ap.add_argument("--everyday-practices", action="store_true",
                    help="Opt-in procedural references for existing activities; requires concrete-notes")
    ap.add_argument("--practice-interactions", action="store_true",
                    help="Opt-in fictional interaction possibilities within everyday-practice references")
    ap.add_argument("--relationship-context", action="store_true",
                    help="Opt-in separate source axes and typed interpretation for registered couple overlaps")
    ap.add_argument("--origin-repair", action="store_true",
                    help="Opt-in recipe 0.25: record and correct only explicit major-attribute origin-label mismatches")
    ap.add_argument("--personality", action="store_true",
                    help="Opt-in recipe 0.26: Swedish PIAAC-grounded adult Big Five joint variation, including origin repair")
    ap.add_argument("--personality-aspects", action="store_true",
                    help="Opt-in recipe 0.27: ten BFAS aspects conditional on Swedish PIAAC broad domains; Swiss covariance transport is labeled")
    ap.add_argument("--personality-joint", action="store_true",
                    help="Opt-in development recipe0.28: generator-calibrated education/occupation associations and ten aspects; not a validated population model")
    ap.add_argument("--personality-history", action="store_true",
                    help="Opt-in research recipe0.29: condition personality on fixed histories using explicitly transported evidence; includes occupation links and ten aspects")
    ap.add_argument("--persist-joint-state", action="store_true",
                    help="Persist and verify the exact research joint draw with --personality-history or --religious-practice; no new outcomes or inference")
    ap.add_argument("--recondition-history", action="store_true",
                    help="Development only: permit score-1 history edits with explicit reconditioning; requires --persist-joint-state")
    ap.add_argument("--religious-practice", action="store_true",
                    help="Opt-in recipe0.30: three-state Swedish attendance distribution, including personality/history and ten aspects")
    from rich_migration_joint import SCENARIOS as MIGRATION_SCENARIOS
    ap.add_argument("--migration-scenario", choices=tuple(MIGRATION_SCENARIOS),
                    help="Opt-in research regional migration association; requires --religious-practice (recipe0.30); freezes country/history during editing")
    ap.add_argument("--birth-chronology", action="store_true",
                    help="Opt-in recipe0.30 arithmetic for bare birth events, with unchanged household ages and logged derivations")
    ap.add_argument("--writer-brief", choices=("full", "canonical", "adjacent", "budget-canonical"), default="full",
                    help="Opt-in writer input layouts; preserves the Swedish style guide and all source constraints")
    ap.add_argument("--work-before-life", action="store_true",
                    help="Generate one canonical work profile before life and prose; export reuses it without inference")
    ap.add_argument("--work-catalogue", type=Path)
    ap.add_argument("--work-taxonomy", type=Path)
    ap.add_argument("--review-model", default=REVIEWER_MODEL)
    ap.add_argument("--key-file")
    ap.add_argument("--editor", choices=("on", "off"), default="on")
    ap.add_argument("--resource-strength", type=float, default=1.0,
                    help="Model-informed resource association; 0 is independence, 1 uses source profile shapes")
    ap.add_argument("--sample-only", action="store_true")
    ap.add_argument("--name-model", choices=("auto", "dependent", "evidence", "independent", "family-birthplaces"), default="auto",
                    help="Auto enables dependent names for recipe0.30; independent preserves historical naming for controls")
    ap.add_argument("--review", action="store_true")
    ap.add_argument("--automatic-quality", action="store_true",
                    help="Bounded model review, at most one prose-only revision and rereview; quarantine unresolved records")
    ap.add_argument("--refine", choices=("off",), default="off",
                    help="Automatic prose revisions are disabled; --review records evaluation only")
    ap.add_argument("--cohort-role", choices=("development", "validation", "challenge"), default="development")
    ap.add_argument("--development-indices",
                    help="Development only: zero-based comma-separated indices from the --size sampled pool")
    ap.add_argument("--reuse-run", type=Path,
                    help="Development only: replay identical requests from a prior run, with lineage and current validation")
    args = ap.parse_args()
    if args.size < 1 or args.workers < 1:
        ap.error("size and workers must be positive")
    if args.review and args.automatic_quality:
        ap.error("Choose either diagnostic --review or --automatic-quality")
    if args.reuse_run is not None and args.cohort_role != "development":
        ap.error("--reuse-run is development replay; validation/challenge runs require new inference")
    if (args.work_catalogue or args.work_taxonomy) and not args.work_before_life:
        ap.error("Custom work inputs require --work-before-life")
    if args.writer_brief != "full" and args.writer_style == "legacy":
        ap.error("--writer-brief " + args.writer_brief + " requires a Swedish style-guide writer")
    if args.everyday_practices and args.life_material != "concrete-notes":
        ap.error("--everyday-practices requires --life-material concrete-notes")
    if args.practice_interactions and not args.everyday_practices:
        ap.error("--practice-interactions requires --everyday-practices")
    if args.relationship_context and (args.writer_style == "legacy" or args.writer_brief not in ("full", "budget-canonical")):
        ap.error("--relationship-context requires a full Swedish guide writer")
    if args.birth_chronology and not args.religious_practice:
        ap.error("--birth-chronology currently requires --religious-practice (recipe0.30)")
    if args.migration_scenario is not None and not args.religious_practice:
        ap.error("--migration-scenario requires --religious-practice (recipe0.30)")
    if args.persist_joint_state and not (args.personality_history or args.religious_practice):
        ap.error("--persist-joint-state requires --personality-history or --religious-practice")
    if args.recondition_history and (not args.persist_joint_state or args.cohort_role != 'development'):
        ap.error('--recondition-history requires --persist-joint-state and a development cohort')
    recipe = RELIGIOUS_PRACTICE_RECIPE if args.religious_practice else HISTORY_PERSONALITY_RECIPE if args.personality_history else JOINT_PERSONALITY_RECIPE if args.personality_joint else ASPECT_RECIPE if args.personality_aspects else PERSONALITY_RECIPE if args.personality else ORIGIN_REPAIR_RECIPE if args.origin_repair else RECIPE
    if args.name_model == "auto":
        args.name_model = "dependent" if recipe == RELIGIOUS_PRACTICE_RECIPE else "independent"
    population_selection = None
    indices = None
    indices_bytes = None
    if args.population_indices_file is not None:
        if args.development_indices is not None:
            ap.error("Explicit population indices cannot be combined with development indices")
        try:
            indices, population_selection, indices_bytes = explicit_population_indices(
                args.population_indices_file, args.size, args.population_size)
        except (ValueError, OSError) as error:
            ap.error(str(error))
    elif args.population_size is not None:
        if args.development_indices is not None or not 0 < args.size <= args.population_size:
            ap.error("Population sampling requires 0 < size <= population-size and no development indices")
        indices = sorted(random.Random(args.population_sample_seed).sample(range(args.population_size), args.size))
        population_selection = {"method": "uniform_without_replacement", "population_size": args.population_size,
            "sample_seed": args.population_sample_seed, "indices": indices, "replacement_policy": "none"}
    if args.limit_new_profiles is not None and args.limit_new_profiles < 1:
        ap.error("limit-new-profiles must be positive")
    args.output.mkdir(parents=True, exist_ok=True)
    rows, registry = sample_rich(args.size, args.seed, resource_strength=args.resource_strength, recipe=recipe,
                                 persist_joint_state=args.persist_joint_state,
                                 migration_scenario=args.migration_scenario, name_model=args.name_model, indices=indices)
    try:
        rows, development_selection = select_development_rows(rows, args.development_indices, args.cohort_role)
    except ValueError as error:
        ap.error(str(error))
    work_assets = None
    if args.work_before_life:
        from rich_work import load_assets, assets_contract, freeze_inputs
        options = {}
        if args.work_catalogue:
            options["catalogue_path"] = args.work_catalogue
        if args.work_taxonomy:
            options["taxonomy_path"] = args.work_taxonomy
        work_assets = load_assets(**options)
    editorial_material = args.life_material == "concrete-notes"
    practice_library = None
    if args.everyday_practices:
        from rich_practices import load_library, library_contract, freeze_library
        practice_library = load_library()
    integrated = args.work_before_life or editorial_material
    root = Path(__file__).resolve().parents[1]
    source_inputs = dict(registry.get("input_hashes", {}))
    source_inputs["data/grounded_sources/manifest.json"] = hashlib.sha256(
        (root / "data/grounded_sources/manifest.json").read_bytes()).hexdigest()
    for relative, expected in json.loads((root / "data/grounded_sources/manifest.json").read_text())["files"].items():
        if relative in source_inputs and source_inputs[relative] != expected:
            raise ValueError("Base and component source hashes disagree: " + relative)
        source_inputs[relative] = expected
    manifest = {"recipe": recipe, "seed": args.seed, "n": len(rows),
                "narrative_seed": args.narrative_seed, "generation_contract": generation_contract(args.writer_style,
                    work_before_life=args.work_before_life, editorial_material=editorial_material,
                    writer_brief=args.writer_brief, everyday_practices=args.everyday_practices,
                    practice_interactions=args.practice_interactions,
                    relationship_context=args.relationship_context, recipe=recipe,
                    birth_chronology=args.birth_chronology, persist_joint_state=args.persist_joint_state,
                    recondition_history=args.recondition_history, migration_scenario=args.migration_scenario,
                    name_model=args.name_model),
                "writer_style": args.writer_style, "writer_contract": writer_contract(args.writer_style, integrated=integrated,
                    brief=args.writer_brief),
                "life_material_mode": args.life_material,
                "model": args.model, "review_model": args.review_model if args.review or args.automatic_quality else None,
                "transport_config": {"max_attempts": args.transport_attempts, "timeout_seconds": client_options(args.model)["timeout"]},
                "editor": args.editor, "registry_sha256": digest(registry),
                "resource_strength": args.resource_strength,
                "refine": args.refine if args.review else "off",
                "revision_policy": ("No classifier or component editor; preserve sampled statistical values."
                    if args.editor == "off" else
                    "One short believability classifier; component editor only at score1. Quality reviews do not trigger rewrites."),
                "cohort_role": args.cohort_role,
                "reuse_run": str(args.reuse_run.resolve()) if args.reuse_run else None,
                "fresh_inference": args.reuse_run is None,
                "request_policy": request_policy(args.model),
                "source_input_hashes": source_inputs,
                "source_code_hashes": source_code_hashes(),
                "sample_sha256": digest(rows)}
    # Omit the historical default for existing manifests; explicit alternatives
    # must be bound before any saved stage can be resumed.
    if args.base_url.rstrip("/") != NVIDIA_URL:
        manifest["endpoint"] = args.base_url.rstrip("/")
    if args.transport_policy != "legacy":
        manifest["transport_config"]["retry_policy"] = args.transport_policy
    if args.automatic_quality:
        from rich_quality import quality_contract
        manifest["automatic_quality"] = quality_contract()
    if args.migration_scenario is not None:
        manifest["migration_scenario"] = args.migration_scenario
    if args.name_model in {"dependent", "evidence", "family-birthplaces"}:
        manifest["name_model"] = args.name_model
    if population_selection is not None:
        manifest["population_selection"] = population_selection
    if development_selection is not None:
        manifest["development_selection"] = development_selection
    if args.writer_brief != "full":
        manifest["writer_brief"] = args.writer_brief
    if work_assets is not None:
        manifest["prelife_work"] = assets_contract(work_assets)
    if practice_library is not None:
        manifest["everyday_practices"] = library_contract(practice_library, interactions=args.practice_interactions)
    path = args.output / "manifest.json"
    if path.exists() and json.loads(path.read_text()) != manifest:
        raise ValueError("Run configuration changed; choose a new directory")
    write_fixed_json(path, manifest)
    if indices_bytes is not None:
        frozen_indices = args.output / "population-indices.json"
        if frozen_indices.exists() and frozen_indices.read_bytes() != indices_bytes:
            raise ValueError("Frozen population indices changed")
        if not frozen_indices.exists():
            # Retain exact source bytes as well as parsed indices in the manifest.
            StageRunner._durable_bytes_new(frozen_indices, indices_bytes)
    # A source hash without the corresponding code is insufficient to replay a
    # development run after the working tree changes.
    for relative, expected_hash in manifest["source_code_hashes"].items():
        content = (root / relative).read_bytes()
        if hashlib.sha256(content).hexdigest() != expected_hash:
            raise ValueError("Source changed while freezing the run: " + relative)
        target = args.output / "code_snapshot" / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        if target.exists() and target.read_bytes() != content:
            raise ValueError("Frozen source changed: " + relative)
        if not target.exists():
            target.write_bytes(content)
    write_fixed_json(args.output / "registry.json", registry)
    write_fixed_json(args.output / "sampled.json", rows)
    freeze_request_inputs(args.output, manifest["request_policy"])
    freeze_hashes(root, args.output / "source_inputs", manifest["source_input_hashes"])
    if work_assets is not None:
        freeze_inputs(args.output, work_assets)
    if practice_library is not None:
        freeze_library(args.output, practice_library, interactions=args.practice_interactions)
    if args.sample_only:
        print(json.dumps({"sampled": len(rows), "output": str(args.output)}))
        return
    from rich_recondition_integration import reconstruct as reconstruct_reconditioning
    reconditioning = reconstruct_reconditioning(args.output, manifest, registry)
    client = GroundedClient(args.model, url=args.base_url, key_file=args.key_file, **client_options(args.model),
                            max_transport_attempts=args.transport_attempts, retry_policy=args.transport_policy)
    reviewer = GroundedClient(args.review_model, url=args.base_url, key_file=args.key_file, **client_options(args.review_model),
                              max_transport_attempts=args.transport_attempts, retry_policy=args.transport_policy) if args.review or args.automatic_quality else None
    client.stop_requested = stop
    if reviewer is not None:
        reviewer.stop_requested = stop
    completed, failures, deferred = [], [], []

    def generate(row):
        profile_path = args.output / "profiles" / (row["id"] + ".json")
        profile = run_person(row, args.output, client, args.editor == "on",
                             review_client=reviewer if args.review else None,
                             reuse_run=args.reuse_run, narrative_seed=args.narrative_seed,
                             writer_style=args.writer_style, work_assets=work_assets,
                             life_material=args.life_material, writer_brief=args.writer_brief,
                             practice_library=practice_library, practice_interactions=args.practice_interactions,
                             relationship_context=args.relationship_context, recipe=recipe,
                             birth_chronology=args.birth_chronology, history_reconditioning=reconditioning)
        if args.automatic_quality:
            from rich_quality import automatic_quality
            profile = automatic_quality(profile, args.output, client, reviewer, reuse_run=args.reuse_run)
            status = profile.get("automatic_quality", {}).get("status")
            if status not in {"accepted", "quarantined"}:
                raise ValueError("Invalid automatic quality terminal outcome")
            write_fixed_json(profile_path, profile)
            if status != "accepted":
                raise AutomaticQualityQuarantined("Automatic quality outcome: " + str(status))
        elif reviewer:
            replay = args.reuse_run
            if profile.get('history_reconditioning', {}).get('downstream_cross_run_replay_allowed') is False:
                replay = None
            profile["review"] = review_person(profile, args.output, reviewer, reuse_run=replay)
            profile["assessment_status"] = "model_reviewed"
        write_fixed_json(profile_path, profile)
        return profile

    dispatch_rows = rows
    if args.limit_new_profiles is not None:
        existing = [row for row in rows if (args.output / "profiles" / (row["id"] + ".json")).exists()]
        existing_ids = {row["id"] for row in existing}
        unfinished = [row for row in rows if row["id"] not in existing_ids]
        dispatch_rows = existing + unfinished[:args.limit_new_profiles]
    for row, profile, error in run_bounded(dispatch_rows, generate, args.workers, stop):
        if error is None:
            completed.append(profile)
            print(json.dumps({"completed": len(completed), "id": profile["id"],
                              "words": sum(len(s.split()) for s in profile["texts"].values()),
                              "review_pass": profile.get("review", {}).get("provisional_pass")}), flush=True)
        elif isinstance(error, DrainRequested):
            deferred.append(row["id"])
            print(json.dumps({"deferred_id": row["id"], "reason": str(error)}), flush=True)
        else:
            failures.append(failure_record(row["id"], error))
            write_json(args.output / "failures.json", failures)
            with (args.output / "failure_events.jsonl").open("a", encoding="utf-8") as log:
                log.write(json.dumps(failures[-1], ensure_ascii=False) + "\n")
            print(json.dumps({"failed_id": row["id"], "error": str(error)}), flush=True)
    stopped_early = bool(deferred) or (stop() and len(completed) + len(failures) < len(dispatch_rows))
    order = {row["id"]: i for i, row in enumerate(rows)}
    completed.sort(key=lambda p: order[p["id"]])
    generated = [json.loads(p.read_text()) for p in (args.output / "profiles").glob("*.json")]
    generated.sort(key=lambda p: order[p["id"]])
    (args.output / "profiles.jsonl").write_text("".join(json.dumps(p, ensure_ascii=False) + "\n" for p in generated))
    write_json(args.output / "failures.json", failures)
    summary = cohort_summary(completed)
    completed_ids = {p["id"] for p in completed}
    summary.update({"expected_n": len(rows), "failures": failures,
                    "fully_completed_n": len(completed), "generated_n": len(generated),
                    "stopped_before_submission": stopped_early,
                    "deferred_ids": deferred,
                    "all_people_accounted_for": len(completed) == len(rows),
                    "pending_ids": [row["id"] for row in rows if row["id"] not in completed_ids]})
    write_json(args.output / "summary.json", summary)
    if stopped_early:
        raise SystemExit(75)
    if failures:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
