"""Bounded, unattended model assessment with explicit acceptance or quarantine.

This is a fallible machine gate, never a human review. Original profiles and all
stage receipts survive the optional single prose refinement. Terminal outcomes
are immutable and replay without inference, including uncertain failed calls.
"""
import copy
import hashlib
import json
from pathlib import Path
import re
import rich_pipeline

from rich_assessment import DIMENSIONS, validate_assessment
from rich_pipeline import (StageRunner, base_context, compact_components, digest,
                           review_person, validate_prose)
from rich_refine import (PROSE_KEYS, REVIEW_STAGE, REPAIR_STAGE, feedback_targets,
                         fixed_state, prose_state, refine_person)

VERSION = "automatic-prose-quality-1"
INITIAL_STAGE = "independent_review"


def quality_contract():
    return {"version": VERSION, "assessment_type": "model", "human_review_claimed": False,
            "max_logical_refinements": 1, "max_reviews": 2,
            "max_validation_attempts_per_stage": 3,
            "minimum_dimension_score": 4, "major_issues_allowed": 0,
            "new_major_attributes_allowed": 0, "minor_issues_retained": True,
            "fixed_fields": "All profile fields except prose and explicitly named assessment/history metadata",
            "failure_policy": "Quarantine with preserved evidence; no resampling or repeat of a terminal outcome",
            "limit": "Model judgments and structural checks can miss semantic defects; accepted is not human validation."}


def _read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def _save(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        if _read(path) != value:
            raise ValueError("Preserved automatic-quality evidence differs: " + str(path))
    else:
        StageRunner._durable_json_new(path, value)


def _require(condition, message):
    if not condition:
        raise ValueError(message)


def _document(profile):
    return {"base": base_context(profile["base"]),
            "components": compact_components(profile["selected_components"]),
            "life_record": profile["life_record"], **prose_state(profile),
            "work_record": profile.get("work_record"),
            "established_work": profile.get("established_work"),
            "component_narrative_policies": {item["id"]: item["narrative_policy"]
                 for item in profile["selected_components"] if item.get("narrative_policy")}}


def _assessment(profile):
    review = profile.get("review")
    if not isinstance(review, dict):
        raise ValueError("Missing machine assessment")
    errors = validate_assessment(review, _document(profile))
    if errors:
        raise ValueError("Invalid machine assessment: " + "; ".join(errors))
    return review


def _passes(profile):
    review = _assessment(profile)
    return (all(review["scores"][key] >= 4 for key in DIMENSIONS)
            and not any(item["severity"] == "major" for item in review["issues"])
            and not review["new_major_attributes"]
            and not any(item.get("severity") == "major"
                        for item in (profile.get("life_audit") or {}).get("issues", [])))


def _stage_hashes(output, ident):
    folder = Path(output) / "stages" / ident
    result = {}
    if folder.exists():
        for path in sorted(folder.rglob("*")):
            if not path.is_file():
                continue
            if path.name.startswith((INITIAL_STAGE + ".", REVIEW_STAGE + ".", REPAIR_STAGE + ".")):
                _require(not path.is_symlink(), "Quality stage evidence cannot be a symlink")
                result[path.relative_to(folder).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    return result


def _terminal(original, candidate, status, reason, output, folder, *,
              refinement_attempted, initial_review, writer_model, reviewer_model, failed_stage=None):
    _require(fixed_state(candidate) == fixed_state(original), "Automatic quality changed a fixed profile field")
    result = copy.deepcopy(candidate)
    review = result.get("review")
    marker = {**quality_contract(), "status": status, "reason": reason,
              "input_profile_sha256": digest(original), "fixed_state_sha256": digest(fixed_state(original)),
              "final_prose_sha256": digest(prose_state(result)),
              "initial_review_sha256": digest(initial_review) if initial_review is not None else None,
              "final_review_sha256": digest(review) if review is not None else None,
              "refinement_attempted": refinement_attempted,
              "writer_model": writer_model, "reviewer_model": reviewer_model,
              "stage_files_sha256": _stage_hashes(output, original["id"])}
    if failed_stage is not None:
        marker["failed_stage"] = failed_stage
    result["automatic_quality"] = marker
    result["assessment_status"] = "automatic_quality_" + status
    _save(folder / "result.json", result)
    _save(folder / "outcome.json", {"version": VERSION, "status": status,
          "input_profile_sha256": digest(original), "final_profile_sha256": digest(result)})
    return result


def _saved_result(profile, original, folder, output, writer_model, reviewer_model, *, complete_outcome=True):
    result = _read(folder / "result.json")
    marker = result.get("automatic_quality", {})
    _require(marker.get("version") == VERSION and marker.get("status") in {"accepted", "quarantined"},
             "Invalid terminal automatic-quality outcome")
    _require(all(marker.get(k) == v for k, v in quality_contract().items()), "Automatic-quality contract changed")
    _require(marker.get("input_profile_sha256") == digest(original)
             and fixed_state(result) == fixed_state(original)
             and marker.get("fixed_state_sha256") == digest(fixed_state(original))
             and marker.get("final_prose_sha256") == digest(prose_state(result)),
             "Terminal automatic-quality source or fixed state changed")
    _require(digest(profile) in {digest(original), digest(result)}, "Automatic-quality input changed")
    _require(marker.get("writer_model") == writer_model and marker.get("reviewer_model") == reviewer_model,
             "Automatic-quality models changed")
    _require(marker.get("stage_files_sha256") == _stage_hashes(output, original["id"]),
             "Automatic-quality stage evidence changed")
    _require(marker.get("final_review_sha256") == (digest(result["review"]) if "review" in result else None),
             "Terminal automatic-quality assessment changed")
    initial_path = folder / "initial-review.json"
    _require(marker.get("initial_review_sha256") == (digest(_read(initial_path)) if initial_path.exists() else None),
             "Original automatic-quality assessment changed")
    _require(result.get("assessment_status") == "automatic_quality_" + marker["status"],
             "Automatic-quality status differs")
    if marker["status"] == "accepted":
        _require(_passes(result) and not validate_prose(prose_state(result)), "Accepted quality criteria no longer pass")
    # A crash after result publication but before outcome publication is local,
    # deterministic completion, never a reason for another model request.
    outcome = {"version": VERSION, "status": marker["status"],
               "input_profile_sha256": digest(original), "final_profile_sha256": digest(result)}
    if complete_outcome:
        _save(folder / "outcome.json", outcome)
    else:
        _require((folder / "outcome.json").is_file() and _read(folder / "outcome.json") == outcome,
                 "Missing or changed automatic-quality outcome")
    return result


def verify_automatic_quality(profile, output):
    """Pure local verification for batch collection; never writes or infers."""
    ident = profile.get("id")
    _require(isinstance(ident, str) and re.fullmatch(r"[A-Za-z0-9_-]{1,64}", ident), "Invalid quality profile ID")
    folder = Path(output) / "quality" / ident
    _require(not folder.is_symlink() and not folder.parent.is_symlink(), "Automatic-quality evidence cannot be a symlink")
    for name in ("original.json", "result.json", "outcome.json", "initial-review.json"):
        _require(not (folder / name).is_symlink(), "Automatic-quality evidence cannot be a symlink")
    original = _read(folder / "original.json")
    marker = profile.get("automatic_quality", {})
    result = _saved_result(profile, original, folder, output, marker.get("writer_model"),
                           marker.get("reviewer_model"), complete_outcome=False)
    _require(result == profile, "Published automatic-quality profile differs from terminal evidence")
    # Reuse the exporter authentication, including exact request signature,
    # raw responses, retry history, dispatch guards and frozen model policy.
    from rich_export import _stage, REVIEW_ADDITIONS
    from rich_refine import validate_refinement
    manifest = _read(Path(output) / "manifest.json")
    _require(manifest.get("automatic_quality") == quality_contract(), "Run does not bind this automatic-quality contract")
    stage_folder = Path(output) / "stages" / ident
    stages = {}
    for name in (INITIAL_STAGE, REPAIR_STAGE, REVIEW_STAGE):
        if (stage_folder / (name + ".json")).exists():
            stages[name] = _stage(output, ident, name, manifest)
    if marker["status"] == "accepted" or (folder / "initial-review.json").exists():
        _require(INITIAL_STAGE in stages, "Quality outcome lacks authenticated initial assessment")
        initial = _read(folder / "initial-review.json")
        raw, payload = stages[INITIAL_STAGE]
        _require(raw == {k: v for k, v in initial.items() if k not in REVIEW_ADDITIONS}
                 and all(payload.get(k) == v for k, v in _document(original).items()),
                 "Initial assessment does not describe the original full portrait")
    if REPAIR_STAGE in stages:
        initial = _read(folder / "initial-review.json")
        targets = feedback_targets({**original, "review": initial})
        repaired, payload = stages[REPAIR_STAGE]
        _require(not validate_refinement(repaired, targets, original["life_record"])
                 and payload.get("current_prose") == prose_state(original)
                 and payload.get("feedback_targets") == targets
                 and payload.get("life_record") == original["life_record"],
                 "Refinement differs from its fixed source and located assessment")
        _require(all(repaired[key] == result[key] for key in PROSE_KEYS), "Terminal prose differs from authenticated refinement")
    if REVIEW_STAGE in stages:
        raw, payload = stages[REVIEW_STAGE]
        _require(raw == {k: v for k, v in result.get("review", {}).items() if k not in REVIEW_ADDITIONS}
                 and all(payload.get(k) == v for k, v in _document(result).items()),
                 "Final assessment does not describe the delivered full portrait")
    if marker["status"] == "accepted" and marker["refinement_attempted"]:
        _require(REPAIR_STAGE in stages and REVIEW_STAGE in stages,
                 "Accepted refinement requires both authenticated repair and re-review")
    if not marker["refinement_attempted"]:
        _require(prose_state(result) == prose_state(original), "Unrefined quality outcome changed prose")
    return result


def automatic_quality(profile, output, writer, reviewer, reuse_run=None):
    """Return an accepted/quarantined profile; integrity errors raise ValueError.

    The caller publishes this result once. Intermediate profiles live separately
    under quality/<id>, while StageRunner preserves normal run-level receipts.
    Provider/validation errors are terminal quarantine outcomes, so a resumed
    batch does not redispatch an uncertain request or require a per-person gate.
    """
    ident = profile.get("id")
    _require(isinstance(ident, str) and re.fullmatch(r"[A-Za-z0-9_-]{1,64}", ident), "Invalid quality profile ID")
    _require(writer is not None and reviewer is not None, "Automatic quality requires writer and reviewer clients")
    writer_model, reviewer_model = writer.model, reviewer.model
    folder = Path(output) / "quality" / ident
    _require(not folder.is_symlink(), "Automatic-quality folder cannot be a symlink")
    original_path = folder / "original.json"
    if original_path.exists():
        original = _read(original_path)
    else:
        _require(not profile.get("automatic_quality") and not profile.get("prose_refinement"),
                 "An existing quality/refinement marker requires its original evidence")
        original = copy.deepcopy(profile)
        _save(original_path, original)
    if (folder / "result.json").exists():
        return _saved_result(profile, original, folder, output, writer_model, reviewer_model)
    _require(digest(profile) == digest(original), "Automatic-quality original input changed")
    _require(not (folder / "outcome.json").exists(), "Outcome exists without its final profile")
    current = copy.deepcopy(original)
    working = folder / "profiles" / (ident + ".json")
    initial_path = folder / "initial-review.json"
    initial_review = _read(initial_path) if initial_path.exists() else None
    if working.exists():
        _require(initial_review is not None, "Refinement exists without its initial assessment")
        _require(fixed_state(_read(working)) == fixed_state(original), "Saved intermediate fixed state changed")
    attempted = False
    stage = INITIAL_STAGE
    try:
        errors = validate_prose(prose_state(current))
        if errors:
            raise ValueError("Original prose schema: " + "; ".join(errors))
        if working.exists():
            current = _read(working)
            _require(fixed_state(current) == fixed_state(original), "Saved intermediate fixed state changed")
            attempted = bool(current.get("prose_refinement"))
        if initial_review is None:
            current["review"] = review_person(original, output, reviewer, reuse_run=reuse_run, stage=INITIAL_STAGE)
            initial_review = copy.deepcopy(_assessment(current))
            _save(initial_path, initial_review)
        elif not attempted:
            current["review"] = copy.deepcopy(initial_review)
            _assessment(current)
        targets = feedback_targets(current) if not attempted else ["resume_saved_refinement"]
        if targets:
            attempted = True
            stage = REPAIR_STAGE
            current = refine_person(current, output, writer, reviewer, reuse_run=reuse_run,
                                    profile_directory=folder / "profiles")
            stage = REVIEW_STAGE
        passed = _passes(current)
    except Exception as error:
        if isinstance(error, getattr(rich_pipeline, "DrainRequested", ())):
            raise
        # A re-review failure already persisted the exact repaired prose. Keep
        # it alongside the original, instead of reverting or starting again.
        if working.exists():
            saved = _read(working)
            _require(fixed_state(saved) == fixed_state(original), "Saved intermediate fixed state changed")
            current = saved
            if current.get("prose_refinement", {}).get("status") == "review_failed":
                stage = REVIEW_STAGE
        _require(fixed_state(current) == fixed_state(original), "Automatic quality changed a fixed profile field")
        _save(folder / "failure.json", {"stage": stage, "error_type": type(error).__name__, "error": str(error)})
        return _terminal(original, current, "quarantined", "machine_stage_failed", output, folder,
                         refinement_attempted=attempted, initial_review=initial_review,
                         writer_model=writer_model, reviewer_model=reviewer_model, failed_stage=stage)
    return _terminal(original, current, "accepted" if passed else "quarantined",
                     "machine_criteria_passed" if passed else "machine_criteria_not_met_after_bounded_review",
                     output, folder, refinement_attempted=attempted, initial_review=initial_review,
                     writer_model=writer_model, reviewer_model=reviewer_model)
