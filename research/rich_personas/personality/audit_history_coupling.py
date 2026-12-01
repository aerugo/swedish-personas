"""Frozen numeric development audit of the actual population/trait/history code.

Requires numpy for analysis only; the sampler itself uses the standard library.
No inference, biography claim, or production export occurs here.
"""
import hashlib
import json
import math
import random
import sys
import time
import traceback
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT/"src"))
from grounded_population import PopulationSampler
from rich_crime_history import CrimeHistorySampler, PARENT, FRAUD
from rich_personality import TRAITS
import rich_personality_aspects as aspects
from rich_personality_history import HistoryPersonalitySampler, logistic_normal, calibrate_intercept
from rich_personality_joint import JointPersonalitySampler, digest
from rich_personality_target import from_population_sampler

N = 50_000
SEED = 2026112997
OUT = ROOT / "artifacts/rich/history_coupling_numeric_v1"
ASSUMPTIONS = [
    "Danish nontraffic conviction coefficient transported to Swedish broader cumulative lagforing: unvalidated outcome/window assumption.",
    "Background-adjusted effect transported across unmeasured differences in adjustment sets and source selection.",
    "History marginal calibrated within each occupation/education/source-history cell; direct job/education history independence retained by design, not established empirically.",
    "Existing Brå cohort/residence/survival transport labels remain; no inferred actual residence history.",
    "Fraud has no further personality relationship conditional on parent history; indirect associations can emerge.",
]


def write(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False)+"\n")


def describe(values):
    a = np.asarray(values, dtype=float)
    return {"n": len(a), "mean": a.mean(axis=0).tolist(), "covariance": np.cov(a, rowvar=False, ddof=1).tolist(),
            "quantiles": {str(q):np.quantile(a,q,axis=0).tolist() for q in [.01,.05,.25,.5,.75,.95,.99]},
            "clipped_score_fraction": ((a<=20)|(a>=80)).mean(axis=0).tolist()}


def paired_difference(a, b):
    """Monte Carlo uncertainty for paired first and raw second moments."""
    a, b = (np.asarray(x,dtype=float) for x in (a,b))
    def stats(d):
        mean, se = d.mean(axis=0), d.std(axis=0,ddof=1)/math.sqrt(len(d))
        z = np.divide(mean,se,out=np.zeros_like(mean),where=se>0)
        return {"difference":mean.tolist(),"mc_standard_error":se.tolist(),"z":z.tolist(),"max_abs_z":float(np.max(np.abs(z)))}
    products = [(i,j) for i in range(5) for j in range(i,5)]
    return {"mean":stats(a-b),
            "second_moment_order":products,
            "raw_second_moment":stats(np.column_stack([a[:,i]*a[:,j]-b[:,i]*b[:,j] for i,j in products]))}


def main():
    if OUT.exists():
        raise ValueError("Preserve prior execution: output folder already exists")
    OUT.mkdir(parents=True)
    started = time.time()
    paths = [Path(__file__), HERE/"HISTORY_COUPLING_PLAN_2026-11-29.md",
             HERE/"history_measurement_mappings_2026-11-29.json", HERE/"crime_relationship_extraction_2026-11-29.json",
             ROOT/"src/rich_personality_history.py", ROOT/"src/rich_personality_joint.py",
             ROOT/"src/rich_personality.py",ROOT/"src/rich_personality_aspects.py",
             ROOT/"src/rich_personality_target.py",ROOT/"src/grounded_population.py",ROOT/"src/rich_crime_history.py"]
    frozen = {str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
    for p in paths:
        target = OUT/"snapshot"/p.relative_to(ROOT)
        target.parent.mkdir(parents=True,exist_ok=True)
        target.write_bytes(p.read_bytes())
    mappings = json.loads((HERE/"history_measurement_mappings_2026-11-29.json").read_text())["mappings"]
    effects = json.loads((HERE/"crime_relationship_extraction_2026-11-29.json").read_text())
    co = next(x for x in effects["effects"] if x["domain"]=="CO")
    population = PopulationSampler()
    weights,target = from_population_sampler(population)
    joint = JointPersonalitySampler(weights,strength=1,target_scope=target["target_scope"])
    crime = CrimeHistorySampler(transport="nearest_cohort")
    aspect_model = aspects.load_model()
    definitions = {"baseline":("kandler2019",0),"kandler_half":("kandler2019",.5),
                   "kandler_reference":("kandler2019",1),"schafer_reference":("schäfer2019",1)}
    samplers = {name:HistoryPersonalitySampler(joint,mappings[mapping],coefficient=co["b_log_odds"],strength=strength,
                    effect_source="bader_2025_single_co_all_background",assumptions=ASSUMPTIONS)
                for name,(mapping,strength) in definitions.items()}
    manifest = {"version":"history-coupling-numeric-0.1","status":"running","started_unix":started,
                "n_bases":N,"seed":SEED,"arms":definitions,"frozen_sha256":frozen,
                "occupation_receipt":joint.receipt,"history_adapter":crime.registry_metadata(),
                "coefficient_source_row":co,"assumptions":ASSUMPTIONS,
                "inference_calls":0,"production_active":False,
                "numerical_screen":"Probability integration <1e-8, calibration <1e-10; paired mean/raw-second moments evaluated with MC SE, |z|>5 triggers investigation; not a source-transport acceptance test."}
    write(OUT/"manifest.json",manifest)
    data = {name:{"domains":[],"aspects":[],"probabilities":[],"proposals":[],"changed":0} for name in definitions}
    population_domains = {name:[] for name in definitions}
    outcome, fraud_outcome, target_p, groups, origins = [],[],[],[],Counter()
    fallback = Counter()
    scope = Counter()
    cohort_hash = hashlib.sha256()
    fixed_hash = hashlib.sha256()
    rows = []
    zero_changed = fallback_changed = checked_fallbacks = 0
    examples = []
    for i in range(N):
        base = population.sample_one(SEED,i)
        cohort_hash.update(digest(base).encode())
        resolved,why = joint.resolve(base)
        original = joint.sample(base,SEED)
        if not (20<=base["age"]<=64) or resolved is None:
            reason = "outside_20_64" if not 20<=base["age"]<=64 else why
            fallback[reason]+=1
            if original is not None:
                for name in definitions:
                    population_domains[name].append([original["scores"][k] for k in TRAITS])
            # Check actual adapter fallback on a deterministic spread of cases.
            if i%97==0:
                candidate=samplers["kandler_reference"].sample(base,SEED,{"assignments":[]})
                fallback_changed += candidate["profile"]!=original
                checked_fallbacks += 1
            continue
        history=crime.sample(base,random.Random(f"fixed-history:{SEED}:{base['uuid']}"))
        if not history["assignments"]:
            fallback["no_history_bundle"]+=1
            for name in definitions:
                population_domains[name].append([original["scores"][k] for k in TRAITS])
            continue
        before=digest([base,history])
        by={x["id"]:x for x in history["assignments"]}
        parent=by[PARENT]
        p=parent["distribution"]["target_probabilities"]["yes"]
        y=int(parent["value"]=="yes")
        f=int(by[FRAUD]["value"]=="yes")
        assert f<=y
        outcome.append(y);fraud_outcome.append(f);target_p.append(p)
        groups.append(resolved[0]);origins[parent["origin"]]+=1
        scope["eligible"]+=1
        for name,sampler in samplers.items():
            value=sampler.sample(base,SEED,history)
            profile=value["profile"]
            d=[profile["scores"][k] for k in TRAITS]
            data[name]["domains"].append(d)
            population_domains[name].append(d)
            data[name]["probabilities"].append(value["receipt"].get("probability_at_accepted_domains",p))
            data[name]["proposals"].append(value["receipt"]["proposals"])
            data[name]["changed"]+=profile["scores"]!=original["scores"]
            if name=="baseline": zero_changed+=profile!=original
            if len(outcome)<=1000:
                a=aspects.sample(base,SEED,profile,aspect_model)
                data[name]["aspects"].append([a["scores"][k] for k in aspects.ASPECTS])
            if len(outcome)<=4:
                examples.append({"uuid":base["uuid"],"age":base["age"],"sex":base["sex"],"arm":name,
                                 "scores":profile["scores"],"receipt":value["receipt"]})
        if before!=digest([base,history]):
            raise ValueError("A fixed base/history changed")
        fixed_hash.update(before.encode())
        rows.append({"uuid":base["uuid"],"age":base["age"],"sex":base["sex"],"group":list(resolved),
                     "history":y,"fraud":f,"target":p,"history_origin":parent["origin"],
                     "history_period":parent["reference_period"],"fixed_sha256":before})
        if i and i%5000<3:
            print(json.dumps({"bases":i+1,"eligible":len(outcome),"elapsed_seconds":round(time.time()-started,1)}),flush=True)
    if zero_changed or fallback_changed:
        raise ValueError("Zero-link or fallback changed a profile")
    y,f,p=np.array(outcome),np.array(fraud_outcome),np.array(target_p)
    summaries={}
    for name,d in data.items():
        a=np.array(d["domains"],dtype=float)
        probability=np.array(d["probabilities"])
        strata={}
        for j,trait in enumerate(TRAITS):
            # Equal-count rank bins; ties retain original deterministic cohort order.
            indices=np.argsort(a[:,j],kind="stable")
            strata[trait]=[]
            for part in np.array_split(indices,5):
                strata[trait].append({"n":len(part),"min_score":float(a[part,j].min()),"max_score":float(a[part,j].max()),
                                     "history_rate":float(y[part].mean()),"fraud_rate":float(f[part].mean()),
                                     "mean_conditional_history_probability":float(probability[part].mean()),
                                     "mean_swedish_target_probability":float(p[part].mean())})
        checks=paired_difference(a,data["baseline"]["domains"])
        summaries[name]={"domains":describe(a),"all_adult_domains_including_fallbacks":describe(population_domains[name]),
                         "aspects":describe(d["aspects"]),"changed_scores":d["changed"],
                         "proposals":{"mean":float(np.mean(d["proposals"])),"max":max(d["proposals"]),"sum":sum(d["proposals"])},
                         "paired_vs_baseline":checks,"trait_quintiles":strata,
                         "within_history_domains":{str(v):describe(a[y==v]) for v in (0,1)},
                         "by_age_sex":{g:describe(a[np.array(groups)==g]) for g in sorted(set(groups))},
                         "calibration_cells":len(samplers[name].links),
                         "max_calibration_error":max([abs(link.receipt()["expected_probability"]-link.target)
                                                       for link in samplers[name].links.values()] or [0])}
    # Higher-order reference independent of the runtime's frozen 32-node table.
    nodes,w=np.polynomial.hermite.hermgauss(96)
    nodes*=math.sqrt(2);w/=math.sqrt(math.pi)
    errors=[]
    for mean in [-12,-6,-2,0,2,6,12]:
        for variance in [0,.01,.1,.5,1]:
            expected=float(np.dot(w,1/(1+np.exp(-(mean+math.sqrt(variance)*nodes)))))
            errors.append(abs(logistic_normal(mean,variance)-expected))
    if max(errors)>1e-8:
        raise ValueError("Quadrature accuracy failed")
    links=list(samplers["kandler_reference"].links.values())[:6]
    rng=random.Random("history-population-coefficient:2026112997")
    parameter_scenarios=[]
    for _ in range(100):
        b=rng.gauss(co["b_log_odds"],co["se_b"])
        checks=[]
        for link in links:
            alpha=calibrate_intercept(link.target,link.z_mean,link.z_variance,b)
            expected=logistic_normal(alpha+b*link.z_mean,b*b*link.z_variance)
            checks.append(abs(expected-link.target))
        parameter_scenarios.append({"shared_beta":b,"max_calibration_error":max(checks)})
    all_checks=[s["paired_vs_baseline"][k]["max_abs_z"] for s in summaries.values() for k in ("mean","raw_second_moment")]
    result={"version":"history-coupling-numeric-result-0.1","status":"completed",
            "n_bases":N,"eligible_n":len(y),"seed":SEED,"fallback_counts":dict(fallback),"history_origins":dict(origins),
            "base_cohort_sha256":cohort_hash.hexdigest(),"fixed_records_sha256":fixed_hash.hexdigest(),
            "fixed_records_changed":0,"zero_link_profiles_changed":zero_changed,"checked_fallback_profiles_changed":fallback_changed,
            "checked_fallback_profiles":checked_fallbacks,
            "history_rate":float(y.mean()),"fraud_rate":float(f.mean()),"mean_history_target":float(p.mean()),
            "history_count_mc_z":float((y.sum()-p.sum())/math.sqrt(np.sum(p*(1-p)))),
            "domain_order":list(TRAITS),"aspect_order":list(aspects.ASPECTS),"arms":summaries,
            "higher_order_quadrature_max_error":max(errors),"parameter_scenarios":parameter_scenarios,
            "parameter_uncertainty_scope":"Shared normal approximation using one rounded source SE; no bridge/transport/selection uncertainty represented.",
            "max_paired_moment_abs_z":max(all_checks),"moment_screen_pass":max(all_checks)<5,
            "elapsed_seconds":time.time()-started,"frozen_sha256":frozen,
            "interpretation":"Numerical development of assumed joint model; not Swedish association validity or portrait acceptance."}
    if any(hashlib.sha256((ROOT/path).read_bytes()).hexdigest()!=value for path,value in frozen.items()):
        raise ValueError("Frozen input changed during run")
    write(OUT/"results.json",result)
    write(OUT/"examples.json",examples)
    with (OUT/"cohort.jsonl").open("w") as handle:
        for i,row in enumerate(rows):
            handle.write(json.dumps({**row,"arms":{name:{"scores":data[name]["domains"][i],"probability":data[name]["probabilities"][i],"proposals":data[name]["proposals"][i]} for name in definitions}},ensure_ascii=False)+"\n")
    manifest.update(status="completed",completed_unix=time.time(),result_sha256=hashlib.sha256((OUT/"results.json").read_bytes()).hexdigest())
    write(OUT/"manifest.json",manifest)
    print(json.dumps({k:result[k] for k in ["eligible_n","history_rate","mean_history_target","history_count_mc_z","higher_order_quadrature_max_error","max_paired_moment_abs_z","moment_screen_pass","elapsed_seconds"]}),flush=True)


if __name__=="__main__":
    try:
        main()
    except Exception as error:
        if OUT.exists():
            write(OUT/"failure.json",{"error_type":type(error).__name__,"message":str(error),"traceback":traceback.format_exc()})
        raise
