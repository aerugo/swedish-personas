"""Reproducible naming acceptance evidence; not a population-validation claim."""
import copy
import hashlib
import html
import json
import math
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))
from grounded_population import PopulationSampler
from rich_households import HouseholdSampler
from rich_name_dependencies import DependentNameSampler, lock_country, validate_row, digest
from rich_pipeline import sample_rich, RELIGIOUS_PRACTICE_RECIPE

OUT = ROOT / "reports/naming-validation-2026-11-30"
SEED = 20261130181


def without_base_fingerprint(value):
    if isinstance(value, dict):
        return {k: without_base_fingerprint(v) for k, v in value.items() if k != "fixed_record_sha256"}
    if isinstance(value, list):
        return [without_base_fingerprint(v) for v in value]
    return value


def main():
    OUT.mkdir(exist_ok=True, parents=True)
    model = DependentNameSampler()
    sensitivity = []
    probe = {"uuid": "probe", "registered_sex_code": "1", "birth_year": 1990,
             "background": "inrikes född med två inrikes födda föräldrar"}
    for strength in (.75, 1, 1.25):
        candidate = DependentNameSampler(association_scale=strength)
        pairs = []
        for first, last in [("Muhammed", "Nguyen"), ("Muhammed", "Hassan"), ("Muhammed", "Khan"),
                            ("Muhammed", "Andersson"), ("Erik", "Nguyen")]:
            p = candidate.probability(first, last, probe)
            p0 = candidate.probability(first, last, probe, independent=True)
            pairs.append({"name": first + " " + last, "joint_probability": p,
                          "independent_probability": p0, "ratio": p/p0})
        sensitivity.append({"association_scale": strength, "pairs": pairs})
    strata = []
    for sex in ("1", "2"):
        for year in range(1925, 2026, 10):
            for country in (None, "Irak", "Vietnam", "Finland", "Somalia", "Unknown country"):
                f = model.fitted(sex, year, country)
                actual, independent = Counter(), Counter()
                for i, g in enumerate(f["given_groups"]):
                    for j, s in enumerate(f["surname_groups"]):
                        if g in {"INT", "UNKNOWN"} or s in {"INT", "UNKNOWN"}:
                            kind = "shared_or_unclassified"
                        elif g == s:
                            kind = "same_family"
                        elif "SV" in (g, s):
                            kind = "swedish_other_family_bridge"
                        elif any(g in pair and s in pair for pair in model.config["related_families"]):
                            kind = "related_families"
                        else:
                            kind = "unrelated_classified_families"
                        actual[kind] += f["joint"][i][j]
                        independent[kind] += f["given_marginal"][i]*f["surname_marginal"][j]
                strata.append({"sex": sex, "birth_year": year, "country": country,
                               "fit": f["fit"], "dependent": dict(actual), "independent": dict(independent),
                               "unrelated_ratio": actual["unrelated_classified_families"] / independent["unrelated_classified_families"]})
    # First attempt is preserved numerically to demonstrate the failed gate.
    initial = DependentNameSampler()
    initial.config["other_family_weight"] = 1.0
    initial.config["host_family_bridge_weight"] = 1.0
    initial.fitted.cache_clear()
    failed_ratio = initial.probability("Muhammed", "Nguyen", probe) / initial.probability("Muhammed", "Nguyen", probe, independent=True)
    population, households = PopulationSampler(), HouseholdSampler()
    import random
    examples, counts, unique_first, unique_last, unique_pairs = [], Counter(), set(), set(), set()
    trace = None
    for i in range(10000):
        base = population.sample_one(SEED, i)
        assignments = households.sample(base, random.Random(f"rich-households:{SEED}:{i}"))["assignments"]
        naming = model.sample(base, SEED, assignments)
        receipt = naming["receipt"]
        f = receipt["family_naming_background"]
        counts["given_label:"+receipt["labels"]["given"]] += 1
        counts["surname_label:"+receipt["labels"]["surname"]] += 1
        counts["country_status:"+receipt["country_status"]] += 1
        if f["cross_family"]:
            counts["cross_family"] += 1
        unique_first.add(naming["first_name"]);unique_last.add(naming["last_name"]);unique_pairs.add(naming["name"])
        if i < 100:
            examples.append({"index": i, "id": base["uuid"], "age": base["age"], "sex": base["sex"],
                             "background": base["background"], "country": receipt["birth_country_context"],
                             "before": base["name"], "after": naming["name"],
                             "naming_families": f, "label_basis": receipt["labels"]})
        if i == 0:
            trace = {"base_before": base, "conditioning_assignments": assignments,
                     "naming_output": naming, "base_after": model.apply(base, SEED, assignments),
                     "fitted_joint": model.fitted(*model.context(base, assignments))}
    old, _ = sample_rich(64, SEED, recipe=RELIGIOUS_PRACTICE_RECIPE, name_model="independent")
    new, registry = sample_rich(64, SEED, recipe=RELIGIOUS_PRACTICE_RECIPE)
    checks = []
    for a, b in zip(old, new):
        assert a["id"] == b["id"]
        components = copy.deepcopy(a["components"])
        lock_country(components["assignments"])
        assert without_base_fingerprint(components) == without_base_fingerprint(b["components"])
        for key in a["base"].keys() - {"name", "first_name", "last_name", "grounded_dossier"}:
            assert a["base"][key] == b["base"][key]
        validate_row(b, {"base": b["base"], "selected_components": b["components"]["assignments"]}, model)
        checks.append(b["id"])
    assert max(x["fit"]["maximum_marginal_error"] for x in strata) <= 1e-11
    assert all(x["unrelated_ratio"] < .15 for x in strata)
    assert all(x["pairs"][0]["ratio"] < .1 for x in sensitivity)
    assert all(x["pairs"][0]["joint_probability"] > 0 for x in sensitivity)
    assert all(x["pairs"][4]["ratio"] > .2 for x in sensitivity)
    result = {"seed": SEED, "naming_draws": 10000, "full_pipeline_matched_records": len(checks),
              "analytic_strata": len(strata), "passed": True, "population_validated": False,
              "initial_failed_example_ratio": failed_ratio, "sensitivity": sensitivity,
              "maximum_marginal_error": max(x["fit"]["maximum_marginal_error"] for x in strata),
              "worst_unrelated_family_ratio": max(x["unrelated_ratio"] for x in strata),
              "observed": dict(counts), "unique_given_names": len(unique_first),
              "unique_surnames": len(unique_last), "unique_full_names": len(unique_pairs),
              "strata": strata, "matched_record_ids": checks,
              "source_hashes": model.input_hashes, "model": model.metadata(),
              "scope": "Tests engineered dependence, support, stable non-name facts and replay. Full-base fingerprints change to include the new identifier; all other component values/draws stay fixed. No held-out Swedish population pair data or independent cultural annotation benchmark available."}
    for name, value in [("audit.json", result), ("first100.json", examples), ("complete-trace.json", trace),
                        ("sampled64.json", new), ("registry.json", registry)]:
        (OUT/name).write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False)+"\n")
    write_report(result, examples)
    print(json.dumps({k:result[k] for k in ("passed", "naming_draws", "analytic_strata", "full_pipeline_matched_records",
                                          "maximum_marginal_error", "worst_unrelated_family_ratio", "observed")},ensure_ascii=False))


def write_report(result, examples):
    e = html.escape
    import re
    test_text = (OUT / "test-results.txt").read_text() if (OUT / "test-results.txt").exists() else ""
    counts = re.findall(r"Ran (\d+) tests", test_text)
    test_status = f"{counts[-1]} targeted unit and integration tests passed" if counts and test_text.rstrip().endswith("OK") else "Test results are not yet complete"
    live_path, export_path = OUT / "live-verification.json", OUT / "export-verification.json"
    live_section = "<h2>Live integration</h2><p>No completed integration and export evidence is available in this report folder.</p>"
    if live_path.exists() and export_path.exists() and json.loads(live_path.read_text()).get("passed") and json.loads(export_path.read_text()).get("passed"):
        live_section = '<h2>Live integration</h2><p>All three predeclared personas completed the real recipe 0.30 pipeline on the existing Nemotron 3.5 Super VL route with thinking disabled. The two completed biographies from the first run replayed unchanged. The third completed after a work-schema diagnostic was made explicit (15 tools supplied; limit 8). Validation limits were preserved.</p><p><a href="live-personas.html">Read all three biographies</a> · <a href="live-trace.html">Inspect every live prompt, input, response and retry</a> · <a href="live-verification.json">Integrity and failure ledger</a> · <a href="export-verification.json">Development export verification</a></p><p>The earlier Gemma run is retained: two requests were interrupted and one was blocked by the context guard. This is a Nemotron integration pass, not a Gemma end-to-end pass or general biography-quality approval.</p>'
    pair_rows = "".join(f"<tr><td>{e(p['name'])}</td><td>{p['ratio']:.4f}×</td><td>{p['joint_probability']:.3g}</td></tr>"
                        for p in result["sensitivity"][1]["pairs"])
    example_rows = "".join(f"<tr><td>{x['index']}</td><td>{x['age']}</td><td>{e(x['country'] or x['background'])}</td><td>{e(x['before'])}</td><td>{e(x['after'])}</td></tr>" for x in examples)
    limitations = "".join("<li>"+e(x)+"</li>" for x in result["model"]["config"]["limitations"])
    (OUT/"report.html").write_text(f'''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Dependent names — implementation and validation</title><style>body{{font:17px/1.55 system-ui;max-width:1100px;margin:40px auto;padding:0 24px;overflow-wrap:anywhere;color:#21313d;background:#f7f9fa}}h1{{line-height:1.15}}table{{border-collapse:collapse;width:100%;font-size:15px}}td,th{{text-align:left;padding:9px;border-bottom:1px solid #ccd5dc}}pre{{white-space:pre-wrap;overflow-wrap:anywhere;background:#e8eef1;padding:20px}}.box{{padding:20px;background:#fff;border-left:5px solid #187569;margin:24px 0}}.scroll{{overflow:auto}}a{{color:#075ca1}}details{{margin:20px 0}}summary{{cursor:pointer;font-weight:650}}</style>
<h1>Dependent first names and surnames</h1><p>Swedish Personas · 30 November 2026 · model {e(result['model']['version'])}</p>
<div class="box"><b>Implemented and enabled for new recipe 0.30 runs.</b> Engineering acceptance checks pass. Swedish population accuracy is not established: no verified Swedish full-name pair counts were available.</div>
<h2>What happens, in order</h2><pre>Existing demographic and life-component draws
       ↓ birth cohort, registered sex, existing birthplace (if known)
Historical SCB name weights + declared naming-family labels
       ↓ soft birthplace weights (declared assumption)
Fit positive family-pair matrix to both contextual marginals
       ↓
Draw given-name family → given name → surname family → surname
       ↓ four recorded random draws; exact pair probability
Replace provisional identifier before personality/history fingerprints
       ↓ preserve UUID and all non-name draws; freeze conditioning country
Classifier → work/life → writer use the assigned full name
Full receipt + input hashes → exact replay and export verification</pre>
<p>Names do not assign ethnicity, religion or a marriage/adoption story. Unknown and internationally shared names remain available. Country, family-label and transition weights are model assumptions. The positive matrix makes uncommon combinations possible.</p>
<h2>Iteration that mattered</h2><p>The first affinity model increased Muhammed Nguyen to {result['initial_failed_example_ratio']:.2f} times its independent probability after marginal balancing. The acceptance check failed. The revised model separates unrelated families from shared traditions, international/unclassified names and Swedish/other-family bridges. These weights are explicit assumptions; they were not fitted to observed Swedish pair frequencies.</p>
<h2>Exact probability comparisons</h2><p>Male-coded naming table, birth year 1990, no birthplace prior. Baseline uses the <em>same contextual name marginals</em> with independent pairing. Ratios are model probabilities, not measured population frequencies.</p><div class="scroll"><table><tr><th>Name</th><th>Dependent / independent</th><th>Joint probability</th></tr>{pair_rows}</table></div>
<h2>Verification</h2><p>{test_status}: <a href="test-results.txt">test output</a>. <a href="naming-pipeline.canvas">Inspectable naming pipeline canvas</a>.</p><ul><li>{result['naming_draws']:,} deterministic naming draws; {result['unique_given_names']:,} distinct given names, {result['unique_surnames']:,} surnames, {result['unique_full_names']:,} full names.</li><li>{result['analytic_strata']} sex/cohort/birthplace strata; maximum marginal error {result['maximum_marginal_error']:.3g}.</li><li>Worst unrelated-family mass ratio {result['worst_unrelated_family_ratio']:.4f} versus independent pairing over these strata.</li><li>{result['full_pipeline_matched_records']} complete recipe 0.30 sampling comparisons preserve every non-name value and component draw. The dependent birthplace edit lock is added and full-base fingerprints are recomputed for the new identifier.</li><li>All {result['model']['surname_support']:,} cached surnames and all cached given names retain positive support. This does not restore names suppressed from the source tables.</li></ul>
<p><a href="audit.json">All metrics, sensitivity cases and strata</a> · <a href="complete-trace.json">One complete input/output trace and fitted matrix</a> · <a href="sampled64.json">64 integrated sampled records</a> · <a href="registry.json">Source registry</a></p>
{live_section}
<h2>Source and assumption boundary</h2><p><b>Coverage limit:</b> {result["observed"]["surname_label:unclassified_no_identity_inference"] / result["naming_draws"]:.2%} of sampled surnames and {result["observed"]["given_label:unclassified_no_identity_inference"] / result["naming_draws"]:.2%} of given names are unclassified. They retain support, but their cultural pairing has not been established. Broad categories also leave within-family distinctions unresolved.</p><p>Historical SCB name counts and cohort tables provide name-frequency evidence. The inherited v3 labels, conservative suffix fallback, country associations and transition strengths are modeled. The pair-count route remains unavailable; there is no disguised empirical-pair claim.</p><ul>{limitations}</ul>
<p>Method precedents: <a href="https://huggingface.co/datasets/nvidia/Nemotron-Personas-UK#names">Nemotron UK</a> (observed pair conditioning) and <a href="https://huggingface.co/datasets/nvidia/Nemotron-Personas-Belgium">Nemotron Belgium</a> (heritage transition matrix). This implementation uses the latter fallback while preserving modeled marginals.</p>
<h2>First 100 draws — no selection by outcome</h2><p>Before uses the existing truncated cohort sampler. After also expands given-name support, so this table is illustrative; the controlled coupling comparison above holds the input marginals fixed.</p><div class="scroll"><table><tr><th>Index</th><th>Age</th><th>Context</th><th>Before</th><th>After</th></tr>{example_rows}</table></div>
<p>Reproduce: <code>PYTHONPATH=src .venv/bin/python research/rich_personas/naming/audit.py</code>. Use <code>--name-model independent</code> for a historical naming control; <code>--name-model dependent</code> explicitly enables the new adapter.</p></html>''')


if __name__ == "__main__":
    main()
