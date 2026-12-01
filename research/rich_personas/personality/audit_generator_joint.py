"""Compare the implied target with actual bases drawn by the real generator."""
import hashlib
import json
import math
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
sys.path.insert(0,str(ROOT/'src'))
from grounded_population import PopulationSampler
import rich_personality as broad
import rich_personality_aspects as aspects
from rich_personality_target import from_population_sampler
from rich_personality_joint import JointPersonalitySampler,digest
from audit_joint_sampler import Moments

N=100_000
SEED=2026112994


def main():
    population=PopulationSampler()
    weights,target=from_population_sampler(population)
    linked=JointPersonalitySampler(weights,strength=1,target_scope=target['target_scope'])
    model,aspect_model=broad.load_model(),aspects.load_model()
    observed,fallbacks=Counter(),Counter()
    stats={arm:Moments(5) for arm in ('independent','linked')}
    aspect_stats={arm:Moments(10) for arm in stats}
    cell_stats={arm:defaultdict(lambda:Moments(5)) for arm in stats}
    changed=changed_fallback=0
    n_aspects=0
    cohort_hash=hashlib.sha256()
    for i in range(N):
        base=population.sample_one(SEED,i)
        before=digest(base)
        cohort_hash.update(before.encode())
        resolved,reason=linked.resolve(base)
        if resolved:observed['/'.join(resolved)]+=1
        else:fallbacks[reason]+=1
        original=broad.sample(base,SEED,model)
        candidate=linked.sample(base,SEED)
        if before!=digest(base):raise ValueError('Base facts mutated')
        if resolved is None and original!=candidate:changed_fallback+=1
        if original is not None:
            changed+=original['scores']!=candidate['scores']
            for arm,profile in [('independent',original),('linked',candidate)]:
                values=[(profile['scores'][name]-50)/10 for name in broad.TRAITS]
                stats[arm].add(values)
                cell_stats[arm][f"{profile['age_cell']}:{profile['source_reported_gender']}"].add(values)
                if n_aspects<5000:
                    values=aspects.sample(base,SEED,profile,aspect_model)['scores']
                    aspect_stats[arm].add([(values[name]-50)/10 for name in aspects.ASPECTS])
            n_aspects+=1
        if i in (24999,49999,74999):print(json.dumps({'bases_checked':i+1}),flush=True)
    expected={f'{c}/{g}':w/target['population_total'] for c,groups in weights.items() for g,w in groups.items()}
    expected_fallback={k:v/target['population_total'] for k,v in target['expected_fallback_counts'].items()}
    def compare(probabilities,counts):
        if set(counts)-set(probabilities):raise ValueError('Unexpected sampled target group')
        return {k:{'expected':N*p,'observed':counts[k],
                   'binomial_standard_deviations':(counts[k]-N*p)/math.sqrt(N*p*(1-p))}
                for k,p in probabilities.items()}
    group_check,fallback_check=compare(expected,observed),compare(expected_fallback,fallbacks)
    if changed_fallback:raise ValueError('Baseline fallback changed')
    output={'version':'generator-joint-audit-0.1','n':N,'seed':SEED,'target':target,'target_weights':weights,
        'population_model_receipt':linked.receipt,'base_cohort_hash':cohort_hash.hexdigest(),
        'all_base_facts_unchanged':True,'fallbacks_changed':changed_fallback,'adult_score_profiles_changed':changed,
        'eligible_sample_n':sum(observed.values()),'group_count_comparison':group_check,'fallback_count_comparison':fallback_check,
        'max_abs_group_standard_deviations':max(abs(x['binomial_standard_deviations']) for x in group_check.values()),
        'max_abs_fallback_standard_deviations':max(abs(x['binomial_standard_deviations']) for x in fallback_check.values()),
        'domains_order':list(broad.TRAITS),'aspects_order':list(aspects.ASPECTS),
        'domains':{k:v.result() for k,v in stats.items()},'aspects':{k:v.result() for k,v in aspect_stats.items()},
        'domains_by_age_sex':{arm:{c:s.result() for c,s in cells.items()} for arm,cells in cell_stats.items()},
        'limitations':['Validates the generator-calibration implementation, not the underlying base transport assumptions.',
            'Rounded moments and finite cohort counts fluctuate; exact moment calibration is latent and in expectation.',
            'No inference or biography acceptance. The source fit has no overall predictive improvement.']}
    paths=[Path(__file__),ROOT/'src/grounded_population.py',ROOT/'src/rich_personality_target.py',ROOT/'src/rich_personality_joint.py',ROOT/'src/rich_personality.py',ROOT/'src/rich_personality_aspects.py']
    output['code_sha256']={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
    (HERE/'generator_joint_audit_2026-11-29.json').write_text(json.dumps(output,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({k:output[k] for k in ['n','eligible_sample_n','adult_score_profiles_changed','fallbacks_changed','max_abs_group_standard_deviations','max_abs_fallback_standard_deviations']}),flush=True)


if __name__=='__main__':main()
