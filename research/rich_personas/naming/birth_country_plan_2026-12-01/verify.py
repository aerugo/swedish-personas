"""Reproducible population audit and inspection report; no model/API calls."""
import argparse
import hashlib
import html
import json
import math
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT/'src'))
from rich_name_birthplaces import FamilyBirthplaceSampler, normalise, BACKGROUND
from grounded_population import PopulationSampler

OUT = ROOT/'reports/name-family-birthplaces-2026-12-01'
CASES = [('Muhammed','Hassan','1'),('Muhammed','Nguyen','1'),('Minh','Nguyen','1'),
         ('Anna','Nguyen','2'),('Mikko','Korhonen','1'),('Kim','Okänd🌸','1'),
         ('Unseen𐐷','Okänd🌸','2'),('Minh','Nguyễn','1')]


def write(name,data):
    (OUT/name).write_text(json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False)+'\n')


def simulation(model,n,seed):
    counts = defaultdict(float)
    for (county,age,sex),v in model.background.items():
        if sex in ('1','2'):
            counts[100 if age.startswith('100') else int(age),sex] += float(v.sum())
    contexts = sorted(counts);weights=normalise([counts[c] for c in contexts])
    rng=np.random.default_rng(seed);selected=rng.choice(len(contexts),size=n,p=weights)
    examples=set(rng.choice(n,size=min(n,100),replace=False));sample=[]
    observed=np.zeros(len(model.states),dtype=int);expected=np.zeros(len(model.states));variance=expected.copy()
    max_error=0.;name_tests=0;max_name_z=0.;context_results=[];largest_score_kl=0.
    for ci,(age,sex) in enumerate(contexts):
        positions=np.flatnonzero(selected==ci);size=len(positions)
        fit=model.fit(age,sex);max_error=max(max_error,fit['maximum_population_margin_error'])
        names=model.name_fit(sex,2025-age)['names']
        expected+=size*fit['prior'];variance+=size*fit['prior']*(1-fit['prior'])
        if size:
            batch=model.sample_batch(size,age,sex,seed=seed+ci+1)
            observed+=np.bincount(batch['state_indices'],minlength=len(model.states))
            for key,probs in [('given_group_indices',names['p']),('family_group_indices',names['q'])]:
                actual=np.bincount(batch[key],minlength=len(probs));want=size*probs;sd=np.sqrt(want*(1-probs))
                assert np.all(abs(actual-want)<=7*sd+2)
                eligible=want>=5
                if eligible.any():max_name_z=max(max_name_z,float(np.max(abs(actual[eligible]-want[eligible])/sd[eligible])))
                name_tests+=len(probs)
            for j,position in enumerate(positions):
                if position in examples:
                    sample.append({'sample_index':int(position),'age':age,'registered_sex':sex,
                        'given':batch['given'][j],'family':batch['family'][j],
                        'selected':model.state(int(batch['state_indices'][j]))})
        context_results.append({'age':age,'registered_sex':sex,'population_weight':float(weights[ci]),
            'sample_size':size,'maximum_population_margin_error':fit['maximum_population_margin_error'],
            'name_margin_error':names['marginal_error']})
        # Size of the IPF correction compared with the raw name compatibility score.
        raw=fit['compatibility_scores']*fit['target'][None,:]
        raw/=raw.sum(1)[:,None]
        fitted=fit['conditional_groups'][fit['active_latent_rows']]
        mask=(fitted>0)&(raw>0)
        logs=np.zeros_like(raw);logs[mask]=np.log(fitted[mask]/raw[mask])
        kl=(fitted*logs).sum(1)
        largest_score_kl=max(largest_score_kl,float(kl.max()))
        if ci%25==0:print(f'Population audit: {ci+1}/{len(contexts)} contexts',flush=True)
    assert max_error<1e-8
    assert np.all(abs(observed-expected)<=7*np.sqrt(variance)+2)
    groups=[]
    for code in ('08','4','5','6'):
        mask=model.kinds==code;got=int(observed[mask].sum());want=float(expected[mask].sum())
        # Conditional-on-context variance for an aggregated category, calculated separately.
        var=0.
        for item in context_results:
            prior,_=model.prior(item['age'],item['registered_sex']);p=float(prior[mask].sum())
            var+=item['sample_size']*p*(1-p)
        assert abs(got-want)<=7*math.sqrt(var)+2
        groups.append({'background_code':code,'label':BACKGROUND[code],'observed':got,'expected':want,
                       'standard_error_people':math.sqrt(var),'z_score':(got-want)/math.sqrt(var)})
    # Reconciliation report: every published parent-country cell's adjustment when transported to base totals.
    target_totals={g['background_code']:g['expected']/n*sum(counts.values()) for g in groups}
    origin_total={k:float(v.sum()) for k,v in model.origin.items()}
    scales={'Inr2uS':target_totals['4']*model.same_fraction/origin_total['Inr2uS'],
            'Inr2uOM':target_totals['4']*(1-model.same_fraction)/origin_total['Inr2uOM'],
            'Inr2uOF':target_totals['4']*(1-model.same_fraction)/origin_total['Inr2uOF'],
            'Inr1uM':target_totals['5']*model.mother_fraction/origin_total['Inr1uM'],
            'Inr1uF':target_totals['5']*(1-model.mother_fraction)/origin_total['Inr1uF']}
    # Use exact base counts, not the realized simulation context mix, for source reconciliation.
    raw_background=sum(model.background.values(),np.zeros(4))
    exact={'4':raw_background[1],'5':raw_background[2]}
    scales.update(Inr2uS=exact['4']*model.same_fraction/origin_total['Inr2uS'],
        Inr2uOM=exact['4']*(1-model.same_fraction)/origin_total['Inr2uOM'],
        Inr2uOF=exact['4']*(1-model.same_fraction)/origin_total['Inr2uOF'],
        Inr1uM=exact['5']*model.mother_fraction/origin_total['Inr1uM'],
        Inr1uF=exact['5']*(1-model.mother_fraction)/origin_total['Inr1uF'])
    published=model.reconciliation['published_population_total'];base_total=float(raw_background.sum())
    adjustments=[]
    for category,scale in scales.items():
        for c,raw in zip(model.countries,model.origin[category]):
            fitted=float(raw)*scale*published/base_total
            adjustments.append({'category':category,'country':c,'raw_count':float(raw),
                'reconciled_count_on_published_total':fitted,'adjustment':fitted-float(raw)})
    reconciliation={'priority':'Preserve county/age/sex background proportions; normalize the model population to published national total; retain within-category parent-country proportions.',
        'raw_county_background_leaf_sum':base_total,'published_population_total':published,
        'population_rescaling':published/base_total,
        'raw_county_background':raw_background.tolist(),
        'reconciled_background_counts':(raw_background*published/base_total).tolist(),
        'national_published_background':model.reconciliation['raw_national_background'],
        'parent_country_adjustments':adjustments,
        'caveat':'These are reconciled modeled counts, not recovery of confidential unperturbed counts. The production population context sampler has its own published demographic table; conditional targets are preserved there.'}
    write('reconciliation.json',reconciliation)
    write('sample-100-identities.json',sorted(sample,key=lambda x:x['sample_index']))
    return {'size':n,'seed':seed,'context_frame':'All 101 age categories and both registered-sex categories; county marginalized by cached county counts',
        'actual_names_drawn':True,'sampler':'sample_batch: exact factorization of the name-pair/latent-feature/family-state model',
        'state_checks':len(model.states),'name_group_checks':name_tests,'maximum_name_group_z_when_expected_at_least_5':max_name_z,
        'maximum_population_margin_error':max_error,'maximum_raw_score_to_fitted_conditional_kl_nats':largest_score_kl,
        'acceptance':'Every state and tested name group within 7 standard deviations + 2 people; analytical margins <1e-8',
        'background':groups,'country_rates':model.summarize(observed/n),
        'expected_country_rates':model.summarize(expected/n),'contexts':context_results,
        'independent_probability_calibration':False,'passed':True}


def report(model,audit,cases,sensitivity):
    details={'sources':model.sources,'model':model.metadata(),'audit':audit,'cases':cases,'sensitivity':sensitivity}
    content=json.dumps(details,ensure_ascii=False,allow_nan=False).replace('<','\\u003c')
    markup='''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Name and family birthplace model</title><style>
body{font:16px/1.5 system-ui,sans-serif;background:#f3f5f4;color:#14251e;margin:0}main{max-width:1120px;margin:auto;padding:32px}
h1{font-size:30px;line-height:1.2}h2{font-size:22px;margin-top:30px}.status{border-left:5px solid #27845b;padding:16px;background:white}
button,select{padding:9px;font:inherit;border:1px solid #8da49a;border-radius:4px;background:white;cursor:pointer}button.active{background:#d9eee2}
canvas{display:block;width:100%;height:220px;background:white;border-radius:8px;margin:18px 0}.grid{display:grid;grid-template-columns:1fr 1fr;gap:18px}
article{background:white;padding:20px;border-radius:8px}pre{white-space:pre-wrap;overflow-wrap:anywhere;max-height:520px;overflow:auto;background:#edf1ef;padding:16px;font-size:12px}
table{width:100%;border-collapse:collapse;font-size:14px}td,th{text-align:left;padding:8px;border-bottom:1px solid #d5ded8}.note{color:#4d6257}a{color:#11633c}
@media(max-width:750px){main{padding:16px}.grid{grid-template-columns:1fr}canvas{height:310px}}
</style><main><p>Swedish Personas · experimental implementation · 1 December 2026</p>
<h1>Name → joint person and parental birth countries</h1>
<p class="status"><strong>Numerical and sampling checks passed.</strong> The model preserves its reconciled demographic targets and source name marginals. Name-to-birthplace probabilities remain uncalibrated; parents of foreign-born people remain unresolved. The default rich-persona generator is unchanged.</p>
<p>This inspection report is local and uses no inference service. Every assignment is synthetic. Naming features are overlapping associations, not ethnic labels.</p>
<canvas id="flow" role="img" aria-label="Six-step name and birthplace pipeline; select a step with the buttons below"></canvas><div id="steps"></div>
<article><h2 id="stepTitle"></h2><p id="stepText"></p><details><summary>Inspect step inputs and outputs</summary><pre id="stepData"></pre></details></article>
<h2>Follow a name through the model</h2><label>Name and age <select id="case"></select></label>
<p class="note">Probabilities are model outputs, not observed frequencies. Country-linked means the person or at least one parent has that birth country. It does not mean ethnicity or citizenship.</p>
<div class="grid"><article><h2>Country-linked probability</h2><table><thead><tr><th>Country</th><th>Prior</th><th>With name</th></tr></thead><tbody id="links"></tbody></table></article>
<article><h2>Reproducible joint draw</h2><pre id="selected"></pre><p>The single draw is one possible outcome; inspect the distribution before judging the example.</p></article></div>
<details><summary>Full query receipt: features, probabilities, alternatives, seed and assumptions</summary><pre id="receipt"></pre></details>
<h2>Population audit</h2><p id="auditText"></p><table><thead><tr><th>Background</th><th>Observed</th><th>Expected</th><th>Difference / standard error</th></tr></thead><tbody id="auditRows"></tbody></table>
<h2>Name influence sensitivity at age 35</h2><p>Zero removes name influence. Higher values strengthen the declared compatibility score; they are not confidence levels. The reference scenario is 1.0, chosen for directional behavior, without a claim of empirical optimality.</p>
<table><thead><tr><th>Name</th><th>Strength</th><th>Vietnam-linked</th><th>Finland-linked</th><th>Born in Sweden</th></tr></thead><tbody id="sensitivity"></tbody></table>
<h2>Evidence limits and activation</h2><ul><li>No independent Swedish name / own-country / parental-country evaluation set was found in the accessible sources used for this work. Log loss, Brier score and calibration against real outcomes are unavailable.</li>
<li>Parental country mixtures are all-age national mixtures transported across cohorts. A validated cohort-specific replacement remains unavailable; the uncertainty is not removed by passing numerical tests.</li>
<li>Different-country mother/father dependence is a maximum-entropy assumption, checked against an alternative seed with the same margins.</li><li>The 24-cluster model is reused from the prior names-only experiment. A birthplace-specific comparison with 96 clusters needs independent target evidence.</li>
<li>Explicit opt-in support is implemented at the early demographic boundary. Full rich-text generation and export are not activated for this experimental model.</li></ul>
<h2>Inspect artifacts</h2><p><a href="verification.json">Audit and sensitivity JSON</a> · <a href="tests.json">Focused and regression test results</a> · <a href="model.json">Model, source hashes and policy</a> · <a href="reconciliation.json">Every parental-country count adjustment</a> · <a href="cases.json">All query receipts</a> · <a href="sample-100-identities.json">100 identities from the simulation</a> · <a href="early-pipeline-12.json">12 early-pipeline records</a> · <a href="minh-nguyen-distribution.json">Full example distribution and compatibility scores</a></p>
<details><summary>Source registry</summary><pre id="sources"></pre></details></main><script>
const DATA=__DATA__;const $=id=>document.getElementById(id);const pct=x=>(100*x).toFixed(2)+'%';const pretty=x=>JSON.stringify(x,null,2);
const steps=[['Context','Preserve the supplied name and observed age, registered sex and county. Missing context is marginalized with population counts, never inferred from a name.'],
['Name features','Keep original Unicode and component roles. Use overlapping clusters and provisional naming associations, with explicit unresolved mass. Documented Nguyễn / Nguyen variants share features.'],
['Family prior','Build coherent person / mother / father country states from SCB background, own-country and parental-origin counts. Different-country parental margins are fitted jointly. Foreign-born parents stay unresolved.'],
['Constrained fit','Couple latent name features and country profiles using a positive compatibility score. IPF preserves the name distribution and demographic targets. Fully unresolved names retain the exact prior.'],
['Joint draw','Draw one complete state using the recorded deterministic seed. Background is derived consistently. Supplied birthplace facts condition the distribution.'],
['Early handoff','Set names, background and countries before downstream consumers. The household sampler reuses the established birthplace, consuming no second country draw.']];
let active=0,chosen=0;steps.forEach((s,i)=>{const b=document.createElement('button');b.textContent=(i+1)+'. '+s[0];b.onclick=()=>{active=i;renderStep();draw()};$('steps').appendChild(b)});
DATA.cases.forEach((c,i)=>{const o=document.createElement('option');o.value=i;o.textContent=c.receipt.name.given.original+' '+c.receipt.name.family.original+' · age '+c.receipt.context.age;$('case').appendChild(o)});
function renderStep(){const r=DATA.cases[chosen].receipt;const data=[r.context,r.name,DATA.model.reconciliation,{fit:r.numerical_fit,population_margin_error:r.maximum_population_margin_error,hash:r.fit_sha256,policy:DATA.model.association_policy}, {selected:r.selected,probability:r.selected_probability,seed:r.seed,uniform:r.draw}, {adapter:'PopulationSampler.sample_one(..., identity_sampler=model)',consumer:'HouseholdSampler.sample',default_rich_generator_changed:false}];$('stepTitle').textContent=(active+1)+'. '+steps[active][0];$('stepText').textContent=steps[active][1];$('stepData').textContent=pretty(data[active]);[...$('steps').children].forEach((b,i)=>b.className=i===active?'active':'')}
function draw(){const c=$('flow'),d=devicePixelRatio||1,w=c.clientWidth,h=c.clientHeight;c.width=w*d;c.height=h*d;const x=c.getContext('2d');x.scale(d,d);const cols=w<700?2:3,bw=(w-60)/cols,bh=64;
 const boxes=steps.map((s,i)=>({x:15+(i%cols)*(bw+10),y:15+Math.floor(i/cols)*(bh+35)}));
 x.strokeStyle='#398762';x.fillStyle='#398762';x.lineWidth=1.5;
 for(let i=0;i<5;i++){const a=boxes[i],b=boxes[i+1];x.beginPath();if(b.y===a.y){x.moveTo(a.x+bw,a.y+32);x.lineTo(b.x-2,b.y+32);x.stroke();x.beginPath();x.moveTo(b.x-2,b.y+32);x.lineTo(b.x-7,b.y+28);x.lineTo(b.x-7,b.y+36)}else{const y=a.y+bh+17;x.moveTo(a.x+bw/2,a.y+bh);x.lineTo(a.x+bw/2,y);x.lineTo(b.x+bw/2,y);x.lineTo(b.x+bw/2,b.y-2);x.stroke();x.beginPath();x.moveTo(b.x+bw/2,b.y-2);x.lineTo(b.x+bw/2-4,b.y-7);x.lineTo(b.x+bw/2+4,b.y-7)}x.closePath();x.fill()}
 boxes.forEach((b,i)=>{x.fillStyle=i===active?'#c5e8d4':'#eaf0ec';x.fillRect(b.x,b.y,bw,bh);x.fillStyle='#153e29';x.font='bold 14px system-ui';x.fillText((i+1)+'. '+steps[i][0],b.x+12,b.y+37)});
 c.onclick=e=>{const r=c.getBoundingClientRect(),xx=e.clientX-r.left,yy=e.clientY-r.top;const i=boxes.findIndex(b=>xx>=b.x&&xx<=b.x+bw&&yy>=b.y&&yy<=b.y+bh);if(i>=0){active=i;renderStep();draw()}};c.style.cursor='pointer';}
function renderCase(){const c=DATA.cases[chosen];$('links').replaceChildren();c.linked.forEach(v=>{const tr=document.createElement('tr');[v.country,pct(v.prior),pct(v.posterior)].forEach(s=>{const td=document.createElement('td');td.textContent=s;tr.appendChild(td)});$('links').appendChild(tr)});$('selected').textContent=pretty({countries:c.receipt.selected,probability:c.receipt.selected_probability,seed:c.receipt.seed});$('receipt').textContent=pretty(c.receipt);renderStep()}
$('case').onchange=e=>{chosen=+e.target.value;renderCase()};$('auditText').textContent=DATA.audit.size.toLocaleString()+' synthetic people across '+DATA.audit.contexts.length+' age/sex contexts. Maximum analytical population-margin error: '+DATA.audit.maximum_population_margin_error.toExponential(3)+'. Every eligible source name retains positive support.';
DATA.audit.background.forEach(v=>{const tr=document.createElement('tr');[v.label,v.observed.toLocaleString(),v.expected.toFixed(1),v.z_score.toFixed(2)].forEach(s=>{const td=document.createElement('td');td.textContent=s;tr.appendChild(td)});$('auditRows').appendChild(tr)});
DATA.sensitivity.name_strength.forEach(v=>{const tr=document.createElement('tr');[v.name,v.strength,pct(v.vn_linked),pct(v.fi_linked),pct(v.swedish_born)].forEach(s=>{const td=document.createElement('td');td.textContent=s;tr.appendChild(td)});$('sensitivity').appendChild(tr)});$('sources').textContent=pretty(DATA.sources);renderCase();draw();addEventListener('resize',draw);
</script></html>'''
    (OUT/'report.html').write_text(markup.replace('__DATA__',content))


def main():
    p=argparse.ArgumentParser();p.add_argument('--size',type=int,default=100000);p.add_argument('--seed',type=int,default=20261201);a=p.parse_args()
    if a.size<100000:p.error('Acceptance audit requires at least 100000 synthetic people')
    OUT.mkdir(exist_ok=True,parents=True);m=FamilyBirthplaceSampler()
    audit=simulation(m,a.size,a.seed);write('model.json',m.metadata())
    cases=[]
    for g,s,sex in CASES:
        for age in (10,35,70):
            receipt=m.query(g,s,age,sex,seed=a.seed);posterior,fit=m.distribution(g,s,age,sex)
            links=[]
            for c in ('SE','VN','FI','SY','IQ'):
                mask=[c in state for state in m.states]
                links.append({'country':m.country_labels[c],'code':c,'prior':float(fit['prior'][mask].sum()),'posterior':float(posterior[mask].sum())})
            cases.append({'receipt':receipt,'linked':links})
    write('cases.json',cases)
    sensitivity={'name_strength':[],'parent_pair_scenarios':[],'cohort_transport':{'implemented':'all_age_national_transport',
        'alternative_calibrated_cohort_transport':'unavailable_without_population_compatible_data'}}
    for strength in (0.,.25,.5,1.):
        model=m if strength==1 else FamilyBirthplaceSampler(strength=strength)
        for g,s,sex in CASES[:5]:
            probabilities,fit=model.distribution(g,s,35,sex)
            sensitivity['name_strength'].append({'name':g+' '+s,'strength':strength,
                'vn_linked':float(probabilities[['VN' in state for state in model.states]].sum()),
                'fi_linked':float(probabilities[['FI' in state for state in model.states]].sum()),
                'swedish_born':float(probabilities[model.kinds!='08'].sum()),
                'total_variation_from_prior':float(abs(probabilities-fit['prior']).sum()/2)})
    for parameter in (0.,1.):
        model=m if parameter==0 else FamilyBirthplaceSampler(pair_association=parameter)
        q=model.query('Muhammed','Nguyen',35,'1',seed=a.seed)
        sensitivity['parent_pair_scenarios'].append({'association':parameter,'fit':model.parent_pair_fit,
            'parent_pair_total_variation_from_reference':float(abs(model.parent_pair-m.parent_pair).sum()/2),
            'query_probabilities':q['country_probabilities']})
    population=PopulationSampler();early=[population.sample_one(a.seed,i,identity_sampler=m) for i in range(12)]
    write('early-pipeline-12.json',{'model':m.metadata(),'records':early})
    verification={'numerical_and_behavioral_scope_passed':True,'independent_conditional_calibration':False,
        'full_rich_generation_activated':False,'model_sha256':m.model_sha256,
        'verification_code_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'simulation':audit,'sensitivity':sensitivity,'deferred_evidence_gates':[
            'Independent Swedish name and parental-country outcome calibration',
            'Exact parental-country completion for foreign-born people',
            'Country-by-cohort parental transport calibration',
            'Birthplace-specific 24-versus-96 cluster selection']}
    write('verification.json',verification);report(m,audit,cases,sensitivity)
    print(json.dumps({'passed':True,'n':a.size,'contexts':len(audit['contexts']),
        'max_margin_error':audit['maximum_population_margin_error'],'report':str(OUT/'report.html')}))


if __name__=='__main__':main()
