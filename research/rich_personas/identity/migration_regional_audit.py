"""Numerical development evidence for regional dependence; no prose inference."""
import bisect
import csv
import hashlib
import itertools
import json
import math
import random
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'src'))
from rich_households import HouseholdSampler
from rich_migration_joint import RegionalMigrationSampler, REGIONS, SCENARIOS, VERSION, digest

OUT=ROOT/'artifacts/rich/migration_regional_joint_v2'

def run():
    if OUT.exists():raise ValueError('Audit output already exists; preserve it')
    households=HouseholdSampler();models={k:RegionalMigrationSampler(households,k) for k in SCENARIOS}
    fits=[];worst=0.;positive_lost=0;country_error=0.;independence_error=0.
    conditional={};sensitivity=[]
    for band,sex in households.birthplaces:
        representative={}
        for c,n in households.birthplaces[(band,sex)]:
            if n>0:representative.setdefault(models['reference'].crosswalk[c]['region'],c)
        conditional[(band,sex)]={}
        for scenario,model in models.items():
            fit=model.fit(band,sex);fits.append(fit)
            recovered=[0.]*len(fit['fine_states']);byregion={}
            for i,region in enumerate(REGIONS):
                if region not in representative:continue
                d=model.distribution(band,sex,representative[region]);p=d['probabilities'];byregion[region]=p
                for j,value in enumerate(p):
                    recovered[j]+=fit['row_probabilities'][i]*value
                    positive_lost+=int(fit['fine_probabilities'][j]>0 and value<=0)
                    if scenario=='independent':independence_error=max(independence_error,abs(value-fit['fine_probabilities'][j]))
            worst=max(worst,max(abs(a-b) for a,b in zip(recovered,fit['fine_probabilities'])))
            country_total=sum(n for _,n in fit['country_counts'])
            for country,n in fit['country_counts']:
                if not n:continue
                p=byregion[model.crosswalk[country]['region']]
                country_error=max(country_error,abs(n/country_total*sum(p)-n/country_total))
            conditional[(band,sex)][scenario]=byregion
        for region in representative:
            low=conditional[(band,sex)]['suppressed_low'][region]
            high=conditional[(band,sex)]['suppressed_high'][region]
            sensitivity.append({'age_band':band,'sex':sex,'region':region,
                'total_variation_low_high':sum(abs(a-b) for a,b in zip(low,high))/2})
    assert worst<1e-10 and independence_error<1e-10 and country_error<1e-10 and not positive_lost
    # Check actual draw() frequencies in two ordinary strata. This uses the real
    # conditional sampler, not a replacement Monte Carlo implementation.
    simulations=[]
    for sex in ['1','2']:
        band='35-39';model=models['reference'];fit=model.fit(band,sex)
        countries=[c for c,n in fit['country_counts']];counts=[n for c,n in fit['country_counts']]
        total=sum(counts);cdf=list(itertools.accumulate(n/total for n in counts))
        rng=random.Random(2026113001+int(sex));n=10000;observed=[0]*len(fit['fine_states'])
        state_index={tuple(s.values()):i for i,s in enumerate(fit['fine_states'])}
        for _ in range(n):
            country=countries[min(bisect.bisect_right(cdf,rng.random()),len(countries)-1)]
            state,d,u=model.draw(band,sex,country,rng)
            assert 0<=u<1 and d['selected_probability']>0
            observed[state_index[tuple(state.values())]]+=1
        failures=[]
        for i,p in enumerate(fit['fine_probabilities']):
            error=abs(observed[i]/n-p);limit=max(.003,6*math.sqrt(p*(1-p)/n))
            if error>limit:failures.append({'state':fit['fine_states'][i],'error':error,'limit':limit})
        assert not failures,failures
        simulations.append({'band':band,'sex':sex,'draws':n,'observed_counts':observed,
            'target':fit['fine_probabilities'],'criterion':'6 binomial standard errors or 0.003 absolute, whichever larger; diagnostic only','failures':failures})
    examples=[]
    for country in ['US','SY','CD','TR','ÖOF']:
        row={'country':country,'age_band':'35-39','registered_sex':'2','probabilities':{}}
        for scenario,model in models.items():
            d=model.distribution('35-39','2',country)
            row['region']=d['model']['region']
            row['probabilities'][scenario]={
                'protection_without_family':sum(p for s,p in zip(d['states'],d['probabilities']) if s['latest_residence_ground']=='170'),
                'work_or_study':sum(p for s,p in zip(d['states'],d['probabilities']) if s['latest_residence_ground'] in ['130','140'])}
        row['interpretation']='Regional transported model, not observed country-specific rates'
        examples.append(row)
    # Current country table offers independent broad Africa/Asia totals.
    regional_checks=[];raw=list(csv.DictReader((ROOT/'data/scb/birth_country_by_age_2025.csv').open()))
    for region in ['030','040']:
        for band,sex in households.birthplaces:
            aggregate=next((float(r['count']) for r in raw if r['Fodelseland']==region and r['Alder']==band and r['Kon']==sex), None)
            derived=sum(n for c,n in households.birthplaces[(band,sex)] if models['reference'].crosswalk[c]['region']==region)
            regional_checks.append({'region':region,'age_band':band,'sex':sex,'published_aggregate':aggregate,'country_sum':derived,'difference':None if aggregate is None else derived-aggregate})
    plan=Path(__file__).with_name('MIGRATION_REGIONAL_SHRINKAGE_PLAN_2026-11-30.md')
    manifest={'method_version':VERSION,'plan_sha256':hashlib.sha256(plan.read_bytes()).hexdigest(),
        'source_hashes':{**households.input_hashes,**models['reference'].input_hashes},
        'code_hashes':{name:hashlib.sha256((ROOT/name).read_bytes()).hexdigest() for name in
            ['src/rich_migration_joint.py','src/rich_households.py','research/rich_personas/identity/migration_regional_audit.py']},
        'scenarios':SCENARIOS,'simulation_seed_base':2026113001,'population_acceptance':False,'production_activation':False}
    result={'age_sex_strata':len(households.birthplaces),'fitted_matrices':len(fits),
        'maximum_fine_history_marginal_error':worst,'maximum_country_marginal_error':country_error,
        'maximum_independence_error':independence_error,'positive_baseline_combinations_lost':positive_lost,
        'maximum_fit_iterations':max(f['convergence']['iterations'] for f in fits),
        'simulation_draws':sum(s['draws'] for s in simulations),
        'maximum_suppression_scenario_total_variation':max(x['total_variation_low_high'] for x in sensitivity),
        'largest_suppression_sensitivities':sorted(sensitivity,key=lambda x:-x['total_variation_low_high'])[:12],
        'missing_country_aggregate_rows':[x for x in regional_checks if x['published_aggregate'] is None],
        'maximum_country_aggregate_difference':max(abs(x['difference']) for x in regional_checks if x['difference'] is not None),
        'examples':examples,'claim':'Calibration and software evidence; uncertainty, country-level association and temporal transport remain unaccepted.'}
    OUT.mkdir(parents=True)
    for name,obj in [('manifest.json',manifest),('audit.json',result),('fits.json',fits),('simulations.json',simulations),('suppression_sensitivity.json',sensitivity),('country_aggregate_checks.json',regional_checks)]:
        (OUT/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n')
    for rel in manifest['code_hashes']:
        p=OUT/'code_snapshot'/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((ROOT/rel).read_bytes())
    (OUT/'protocol.md').write_bytes(plan.read_bytes())
    print(json.dumps(result,ensure_ascii=False))

if __name__=='__main__':run()
