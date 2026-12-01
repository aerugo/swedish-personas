"""Second fixed Gemma pilot: lossless compact facts and shuffled, editable story notes."""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import gemma_styleguide_diagnostic as pilot

ROOT = pilot.ROOT
COLUMNS = ["id", "sv", "value", "unit", "reference_period", "rule_ids"]
BASELINE = ROOT / "artifacts/rich/gemma_styleguide_v1_8k"

def compact(case):
    original = case["payload"]
    previous = original["statistiska_ramar"]
    framed = {k: copy.deepcopy(v) for k, v in previous.items()
              if k not in ("innehall", "endast_kontroll")}
    framed["kolumner"] = COLUMNS + ["ovriga_egenskaper", "saknade_kolumner"]
    decoded = []
    for kind in ("innehall", "endast_kontroll"):
        framed[kind] = []
        for item in previous[kind]:
            extra = {k: copy.deepcopy(v) for k, v in item.items() if k not in COLUMNS}
            missing = [k for k in COLUMNS if k not in item]
            row = [copy.deepcopy(item.get(k)) for k in COLUMNS] + [extra, missing]
            framed[kind].append(row)
            recovered = {k: v for k, v in zip(COLUMNS, row) if k not in missing}
            recovered.update(extra)
            assert recovered == item
            decoded.append(recovered)
    framed["prioriterade_id"] = [c["id"] for c in case["anchors"]["selected"]]
    # Original per-detail provenance, anchor links and selections remain archived.
    # Only selected drafts are proposed to the writer; all constraints remain.
    material = [dict(id=d["id"], text=d["text"]) for d in original["berattelsematerial"] if d["prioriterad"]]
    seed = case["anchors"]["variant_seed"]
    material.sort(key=lambda d: pilot.digest([case["id"], seed, "story_order_v2", d["id"]]))
    # Base-only selected IDs are retained once, without a duplicate whole fact table.
    given = copy.deepcopy(original["givna_forhallanden"])
    given["prioriterade_basfalt"] = [c["id"] for c in case["anchors"]["selected"] if c["id"].startswith("base:")]
    result = {
        "berattelsematerial": material, "givna_forhallanden": given,
        "statistiska_ramar": framed, "writer_interface_version": original["writer_interface_version"]}
    audit = {
        "id": case["id"], "all_component_fields_losslessly_recoverable": True,
        "component_count": len(decoded),
        "before_payload_characters": len(json.dumps(original, ensure_ascii=False)),
        "after_payload_characters": len(json.dumps(result, ensure_ascii=False)),
        "before_draft_count": len(original["berattelsematerial"]), "after_draft_count": len(material),
        "draft_order": [d["id"] for d in material],
        "unselected_drafts_omitted_from_writer_only": True}
    return result, audit

def prepare(output):
    old = pilot.read(BASELINE / "manifest.json")
    cases = pilot.read(BASELINE / "cases.json")
    assert pilot.digest(cases) == old["cases_sha256"]
    audit = []
    for case in cases:
        case["payload"], finding = compact(case)
        audit.append(finding)
    prompt = (ROOT / "research/rich_personas/methods/writer_styleguide_sv_v2.txt").read_text().strip()
    manifest = copy.deepcopy(old)
    manifest.update({
        "recipe": "gemma-swedish-style-guide-diagnostic-v2",
        "experiment": "Compact lossless facts, selected shuffled drafts and Swedish examples",
        "baseline_run": str(BASELINE),
        "baseline_profiles_sha256": pilot.sha(BASELINE / "profiles.jsonl"),
        "baseline_cases_sha256": pilot.sha(BASELINE / "cases.json"),
        "cases_sha256": pilot.digest(cases),
        "prompt_sha256": hashlib.sha256(prompt.encode()).hexdigest(),
        "source_code_hashes": pilot.source_code_hashes(),
        "experiment_code_sha256": pilot.sha(Path(pilot.__file__)),
        "projection_code_sha256": pilot.sha(Path(__file__)),
        "changed_inputs": [
            "Swedish style guide extended with user Fredrik target and an original fictional child example",
            "All component keys/values losslessly encoded once in compact rows",
            "Duplicate full priority descriptions removed; IDs point to existing facts",
            "Only selected provisional story notes supplied, with deterministic shuffled order",
            "Same sampled people, corrected life, narrative selections, model, temperature and8192 output cap"],
        "limits": old["limits"] + ["Second writer test of the same two development people; several coupled changes again."]
    })
    output.mkdir(parents=True, exist_ok=True)
    for rel, expected in manifest["source_code_hashes"].items():
        source = ROOT / rel
        assert pilot.sha(source) == expected
        target = output / "code_snapshot" / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        if target.exists() and pilot.sha(target) != expected:
            raise ValueError("Snapshot changed")
        target.write_bytes(source.read_bytes())
    for source in (Path(pilot.__file__), Path(__file__)):
        target = output / "code_snapshot" / source.relative_to(ROOT)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(source.read_bytes())
    for name, value in (("manifest.json", manifest), ("cases.json", cases),
        ("sampled.json", [c["row"] for c in cases]), ("prompts.json", {"writer": prompt}),
        ("registry.json", pilot.read(BASELINE / "registry.json")),
        ("input_audit.json", {"checks": audit, "scope": "Lossless constraint compression; narrative selection is editorial, not statistical."})):
        pilot.write_fixed_json(output / name, value)
    print(json.dumps({"prepared": len(cases), "audit": audit}))

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--output", type=Path, required=True)
    ap.add_argument("--infer", action="store_true")
    ap.add_argument("--key-file")
    args = ap.parse_args()
    if args.infer:
        manifest = pilot.read(args.output / "manifest.json")
        if manifest["projection_code_sha256"] != pilot.sha(Path(__file__)):
            raise ValueError("Frozen projector changed")
        pilot.infer(args.output, args.key_file)
    else:
        prepare(args.output)

