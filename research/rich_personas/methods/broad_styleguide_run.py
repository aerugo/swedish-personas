"""Frozen broader development test using the actual swedish-guide-v1 writer.

All completed dev05 cases except the two already tuned style-guide cases are
included. The original infant failure remains accounted for, not substituted.
Only writing is new inference; sampled traits and old life records are unchanged.
"""
import argparse
import copy
import hashlib
import json
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))
from inference_client import GroundedClient
from rich_context import project_components
from rich_pipeline import (WRITER_MODEL, cohort_summary, digest, generation_contract,
                           source_code_hashes, write_fixed_json, write_json,
                           write_person_prose)
from rich_salience import anchor_selection, passage_selection
from rich_styleguide import STYLE, SYSTEM, MAX_TOKENS, build_payload


def read(path):
    return json.loads(path.read_text())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def prepare(output):
    baseline = ROOT / "artifacts/rich/dev05_connected16"
    tuned = ROOT / "artifacts/rich/gemma_styleguide_v1_8k"
    rows = read(baseline / "sampled.json")
    profiles = {p["id"]: p for p in map(json.loads, (baseline / "profiles.jsonl").read_text().splitlines())}
    tuned_ids = {c["id"] for c in read(tuned / "cases.json")}
    original_failures = read(baseline / "failures.json")
    failure_ids = {f["id"] for f in original_failures}
    assert set(profiles).isdisjoint(failure_ids)
    assert set(profiles) | failure_ids == {r["id"] for r in rows}
    assert tuned_ids <= set(profiles)
    cases, audits = [], []
    for row in rows:
        if row["id"] not in profiles or row["id"] in tuned_ids:
            continue
        prior = profiles[row["id"]]
        assignments = prior["selected_components"]
        assert prior["base"] == row["base"]
        assert assignments == row["components"]["assignments"]
        life = copy.deepcopy(prior["life_record"])
        assert life == read(baseline / "stages" / row["id"] / "life.json")["result"]
        anchors = anchor_selection(row, assignments, variant_seed=0)
        passages = passage_selection(row["id"], life, anchors, variant_seed=0)
        payload = build_payload(row["base"], assignments, life, anchors, passages)
        reference = project_components(assignments, row["base"]["grounded_dossier"]["population_reference_year"])
        frame = payload["statistiska_ramar"]
        actual = frame["innehall"] + frame["endast_kontroll"]
        assert {i["id"]: i for i in reference["items"]} == {i["id"]: i for i in actual}
        assert len(actual) == len(reference["items"])
        assert payload["givna_forhallanden"]["liv"] == {k: v for k,v in life.items() if k != "details"}
        cases.append({"id": row["id"], "row": row, "base": row["base"], "life_record": life,
                      "anchors": anchors, "passages": passages, "payload": payload,
                      "source_profile": prior})
        audits.append({"id": row["id"], "name": row["base"]["name"],
                       "component_count": len(actual), "silent_constraint_count": len(frame["endast_kontroll"]),
                       "projected_components_exact": True, "source_life_exact": True,
                       "source_base_exact": True, "selected_anchors": len(anchors["selected"]),
                       "available_drafts": len(payload["berattelsematerial"]),
                       "payload_characters": len(json.dumps(payload, ensure_ascii=False))})
    assert len(cases) == 13
    manifest = {"recipe": "rich-swedish-broad-styleguide-v1", "writer_style": STYLE,
                "model": WRITER_MODEL, "n": len(cases), "expected_n": len(cases),
                "max_tokens": MAX_TOKENS, "temperature": 0.7, "narrative_seed": 0,
                "cohort_role": "development", "stage_scope": "writer_only",
                "life_source_recipe": read(baseline / "manifest.json")["recipe"],
                "baseline_run": str(baseline),
                "baseline_profiles_sha256": sha(baseline / "profiles.jsonl"),
                "baseline_sampled_sha256": sha(baseline / "sampled.json"),
                "already_tuned_ids": sorted(tuned_ids), "inherited_failures": original_failures,
                "original_cohort_n": len(rows), "generation_contract": generation_contract(STYLE),
                "cases_sha256": digest(cases), "sample_sha256": digest([c["row"] for c in cases]),
                "prompt_sha256": hashlib.sha256(SYSTEM.encode()).hexdigest(),
                "source_code_hashes": source_code_hashes(), "runner_sha256": sha(Path(__file__)),
                "registry_sha256": digest(read(baseline / "registry.json")),
                "fresh_inference": True, "population_certified": False,
                "revision_policy": "One real-pipeline writer stage per person; format retries only. No new classifier, component editor, life inference, style judge or rewrite.",
                "limits": ["Existing development lives, not a fresh population or holdout sample.",
                           "All 13 remaining completed dev05 people included in source order; no quality selection.",
                           "Two already tuned people excluded explicitly; original infant failure remains visible.",
                           "Inherited life conflicts remain unchanged and require separate attribution in review.",
                           "Narrative seed 0 is new for these old lives; no prior dev05 narrative receipts existed."]}
    output.mkdir(parents=True, exist_ok=True)
    for name, value in (("manifest.json", manifest), ("cases.json", cases),
                        ("sampled.json", [c["row"] for c in cases]),
                        ("prompts.json", {"writer": SYSTEM}),
                        ("registry.json", read(baseline / "registry.json"))):
        write_fixed_json(output / name, value)
    write_fixed_json(output / "input_audit.json", {"cases_sha256": sha(output / "cases.json"),
                     "checks": audits, "completed_source_people": len(profiles),
                     "new_writer_cases": len(cases), "already_tuned_people": len(tuned_ids),
                     "original_failures": original_failures})
    for rel, expected in manifest["source_code_hashes"].items():
        source, target = ROOT / rel, output / "code_snapshot" / rel
        assert sha(source) == expected
        target.parent.mkdir(parents=True, exist_ok=True)
        if target.exists():
            assert sha(target) == expected
        target.write_bytes(source.read_bytes())
    target = output / "code_snapshot/research/rich_personas/methods" / Path(__file__).name
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(Path(__file__).read_bytes())
    print(json.dumps({"prepared": len(cases), "model": WRITER_MODEL, "writer_style": STYLE,
                      "payload_characters": [a["payload_characters"] for a in audits]}))


def infer(output, key_file, workers):
    manifest, cases = read(output / "manifest.json"), read(output / "cases.json")
    assert source_code_hashes() == manifest["source_code_hashes"], "Frozen source changed"
    assert sha(Path(__file__)) == manifest["runner_sha256"], "Frozen runner changed"
    assert digest(cases) == manifest["cases_sha256"], "Frozen inputs changed"
    assert hashlib.sha256(SYSTEM.encode()).hexdigest() == manifest["prompt_sha256"]
    client = GroundedClient(WRITER_MODEL, key_file=key_file, timeout=240)
    def one(case):
        prior = case["source_profile"]
        assert build_payload(case["base"], prior["selected_components"], case["life_record"],
                             case["anchors"], case["passages"]) == case["payload"]
        prose = write_person_prose(case["row"], prior["selected_components"], case["life_record"],
                                  output, client, narrative_seed=0, writer_style=STYLE,
                                  anchors=case["anchors"], passages=case["passages"])
        profile = {**copy.deepcopy(prior), **prose, "recipe": manifest["recipe"],
                   "assessment_status": "unreviewed", "population_certified": False,
                   "stage_lineage": {"sample_and_life": manifest["baseline_run"],
                                     "prose": str(output.resolve())},
                   "diagnostic_inputs": {"life_unchanged": True, "new_classifier_or_editor": False}}
        write_fixed_json(output / "profiles" / (case["id"] + ".json"), profile)
        return profile
    completed, failures = {}, []
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = {pool.submit(one,c): c for c in cases}
        for future in as_completed(futures):
            case = futures[future]
            try:
                profile = future.result()
                completed[case["id"]] = profile
                print(json.dumps({"completed": len(completed), "name": case["base"]["name"],
                                  "words": sum(len(t.split()) for t in profile["texts"].values())}), flush=True)
            except Exception as error:
                failure = {"id": case["id"], "name": case["base"]["name"], "error": str(error)}
                failures.append(failure)
                with (output / "failure_events.jsonl").open("a") as stream:
                    stream.write(json.dumps(failure, ensure_ascii=False) + "\n")
                print(json.dumps(failure, ensure_ascii=False), flush=True)
            write_json(output / "failures.json", failures)
    profiles = [completed[c["id"]] for c in cases if c["id"] in completed]
    (output / "profiles.jsonl").write_text("".join(json.dumps(p, ensure_ascii=False) + "\n" for p in profiles))
    write_json(output / "summary.json", {**cohort_summary(profiles), "expected_n": len(cases),
               "completed_n": len(profiles), "fully_completed_n": len(profiles), "failures": failures})
    if failures:
        raise SystemExit(1)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--output", type=Path, required=True)
    ap.add_argument("--infer", action="store_true")
    ap.add_argument("--key-file")
    ap.add_argument("--workers", type=int, default=2)
    args = ap.parse_args()
    if args.workers < 1:
        ap.error("workers must be positive")
    if args.infer:
        infer(args.output, args.key_file, args.workers)
    else:
        prepare(args.output)
