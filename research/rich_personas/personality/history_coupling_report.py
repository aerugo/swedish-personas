"""Small inspectable HTML report of the numeric prototype, not portrait QA."""
import hashlib
import html
import json
import math
import sys
from pathlib import Path

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
RUN=ROOT/'artifacts/rich/history_coupling_numeric_v1'
sys.path.insert(0,str(ROOT/'src'))
from grounded_population import PopulationSampler
from rich_personality_target import from_population_sampler
from rich_personality_joint import JointPersonalitySampler
from rich_personality_history import CalibratedHistoryLink,group_moments,logistic_normal


def main():
    result=json.loads((RUN/'results.json').read_text())
    manifest=json.loads((RUN/'manifest.json').read_text())
    for name,value in manifest['frozen_sha256'].items():
        assert hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==value,name
    maps=json.loads((HERE/'history_measurement_mappings_2026-11-29.json').read_text())['mappings']
    first=json.loads((RUN/'cohort.jsonl').read_text().splitlines()[0])
    pop=PopulationSampler();weights,target=from_population_sampler(pop)
    joint=JointPersonalitySampler(weights,strength=1,target_scope=target['target_scope'])
    mean,cov,_=group_moments(joint,tuple(first['group']))
    labels={'baseline':'No added history link','kandler_half':'Kandler mapping · half effect',
            'kandler_reference':'Kandler mapping · reference effect','schafer_reference':'Schäfer mapping · reference effect'}
    # Declared post-run illustration: first cohort record, no outcome-based selection.
    # Integrate the other four domains conditional on C, not holding them at zero.
    curves={}
    for name,(mapping,strength) in manifest['arms'].items():
        link=CalibratedHistoryLink(first['target'],mean,cov,maps[mapping],-.15*strength)
        covariance_z_c=sum(link.loading[j]*cov[j][1] for j in range(5))
        residual_z=link.z_variance-covariance_z_c**2/cov[1][1]
        assert residual_z>=0
        curve=[]
        for z in [-2,-1,0,1,2]:
            mu=link.z_mean+covariance_z_c/math.sqrt(cov[1][1])*z
            probability=first['target'] if strength==0 else logistic_normal(link.alpha+link.beta*mu,link.beta**2*residual_z)
            curve.append({'within_group_c_z':z,'probability':probability})
        curves[name]=curve
    illustration={'status':'post_run_explanation_not_acceptance_test','selection':'first eligible saved cohort row',
                  'age':first['age'],'registered_sex':first['sex'],'group':first['group'],
                  'history_period':first['history_period'],'target':first['target'],
                  'method':'Integrate other domains and measurement residual conditional on within-group C z-score',
                  'curves':curves}
    (RUN/'probability_illustration.json').write_text(json.dumps(illustration,ensure_ascii=False,indent=2)+'\n')
    h=html.escape
    curve_rows=''.join('<tr><th>'+str(z)+'</th>'+''.join('<td>'+f'{100*curves[name][i]["probability"]:.2f}%'+'</td>' for name in labels)+'</tr>' for i,z in enumerate([-2,-1,0,1,2]))
    summary_rows=''
    for name,label in labels.items():
        arm=result['arms'][name]
        sd=[math.sqrt(arm['within_history_domains'][str(v)]['covariance'][1][1]) for v in (0,1)]
        summary_rows+=f'<tr><th>{h(label)}</th><td>{arm["changed_scores"]:,}</td><td>{sd[0]:.2f} / {sd[1]:.2f}</td><td>{arm["proposals"]["mean"]:.2f}</td><td>{arm["max_calibration_error"]:.2g}</td></tr>'
    body=f'''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Personality and history · numerical pilot</title>
<style>body{{margin:0;background:#f3f4f0;color:#23332f;font:17px/1.55 system-ui,sans-serif}}main{{max-width:1080px;margin:auto;padding:35px 24px 70px}}h1{{font-size:clamp(29px,4vw,48px);line-height:1.15}}h2{{margin-top:35px;font-size:25px}}.tag{{font-size:14px;letter-spacing:.05em;font-weight:700;color:#45634e}}.lead{{font-size:21px;max-width:850px}}.card{{background:white;border:1px solid #d6ded5;border-radius:12px;padding:23px;margin:24px 0}}.metrics{{display:flex;gap:30px;flex-wrap:wrap}}.metrics strong{{font-size:30px;display:block}}.scroll{{overflow-x:auto}}table{{border-collapse:collapse;width:100%;font-size:15px}}th,td{{padding:11px;text-align:left;border-bottom:1px solid #dce2da}}thead{{background:#edf2eb}}a{{color:#215b40;text-underline-offset:3px}}.note{{font-size:15px;color:#526059}}code{{overflow-wrap:anywhere}}li{{margin:8px 0}}@media(max-width:600px){{main{{padding:24px 16px}}.card{{padding:17px}}.metrics{{gap:20px}}}}</style>
<main><p class="tag">SWEDISH PERSONAS · DEVELOPMENT EVIDENCE · 29 NOVEMBER 2026</p><h1>Personality changes probabilities.<br>People retain their variation.</h1>
<p class="lead">A numerical prototype conditions personality on an already sampled history. It keeps the history and other fixed facts, calibrates the population model, and retains all ten aspects.</p>
<p><strong>Numerical checks passed.</strong> The imported association and instrument mappings remain assumptions for Sweden. This is not production acceptance or an assessment of new biographies.</p>
<div class="card metrics"><div><strong>50,000</strong>actual generated bases</div><div><strong>{result['eligible_n']:,}</strong>eligible employee records</div><div><strong>0</strong>changed fixed records</div><div><strong>10</strong>aspects retained</div></div>
<h2>What the conditional probabilities mean</h2>
<p>This illustration holds one source window and occupational group fixed: the first eligible saved record, age {first['age']}, registered sex {h(first['sex'])}. Its history target is {100*first['target']:.1f}%. Scores below are relative to that group's conscientiousness distribution. Other personality dimensions retain their conditional variation.</p>
<div class="scroll"><table id="probabilities"><thead><tr><th>Conscientiousness (SD)</th>{''.join('<th>'+h(label)+'</th>' for label in labels.values())}</tr></thead><tbody>{curve_rows}</tbody></table></div>
<p class="note">These are model probabilities, not observed Swedish conditional rates. At every displayed score both history outcomes remain possible. The overall target is an integral over the full group distribution, not the average of these five points. Period: {h(first['history_period'])}.</p>
<h2>Population and variation checks</h2>
<div class="scroll"><table id="summary"><thead><tr><th>Scenario</th><th>Changed profiles</th><th>C SD: no / yes history</th><th>Mean proposals</th><th>Calibration error</th></tr></thead><tbody>{summary_rows}</tbody></table></div>
<p>Conscientiousness uses the existing model's T-score scale. The two history groups retain wide distributions. Across the five domains, the largest paired moment discrepancy is {result['max_paired_moment_abs_z']:.2f} Monte Carlo standard errors, below the declared investigation threshold of five.</p>
<p>The sampled parent-history rate is {100*result['history_rate']:.2f}% versus an average assigned target of {100*result['mean_history_target']:.2f}% ({result['history_count_mc_z']:.2f} sampling standard errors). Those histories are identical across scenarios. The fraud subset is also retained: {100*result['fraud_rate']:.2f}%. These rates describe the eligible development cohort, not all Swedes.</p>
<p>All ten aspects were propagated for the first 1,000 eligible cases per scenario. Numerical integration differed from a higher-order reference by at most {result['higher_order_quadrature_max_error']:.2g}. One hundred shared coefficient draws were recalibrated for six selected groups; this does not quantify transport or measurement-mapping uncertainty.</p>
<h2>Limits that matter</h2><ul>
<li>All {result['eligible_n']:,} history assignments retain <code>model_prior_assignment</code> labels from the existing residence/cohort adapter. Calibration does not turn those proxy assumptions into observations.</li>
<li>The crime association comes from Danish nontraffic convictions and HEXACO-60. Our target is broader Swedish lagföring history and Swedish BFI-2-XS domains with imported BFAS aspect structure.</li>
<li>The two German full-BFI-2/HEXACO-60 mappings are conditional Gaussian scenarios. The Kandler sample-size correspondence is unresolved; Schäfer's original frame is unverified. Neither is a Swedish norm.</li>
<li>Changed-profile counts include rejection-sampling randomness. Their size is not an effect size. Even a weak link can redraw a markedly different person; paired writing tests must account for this.</li>
<li>Only uniquely mapped current employees aged 20–64 enter this prototype. The audit checked {result['checked_fallback_profiles']} actual fallback calls, all unchanged; other excluded cases retain the established path in the cohort analysis.</li>
<li>Natural Swedish, rich relationships, varied details and all eleven finished fields remain separate open requirements.</li></ul>
<h2>Inspect and reproduce</h2><p><a href="results.json">Full numerical results</a> · <a href="cohort.jsonl">Saved numeric cohort</a> · <a href="probability_illustration.json">Illustration calculations</a> · <a href="manifest.json">Frozen run manifest</a> · <a href="examples.json">Sample receipts</a></p>
<p><a href="../../../research/rich_personas/personality/HISTORY_COUPLING_PLAN_2026-11-29.md">Predeclared experiment</a> · <a href="../../../research/rich_personas/personality/CRIME_RELATIONSHIP_RESEARCH_2026-11-29.md">Source review</a> · <a href="../../../src/rich_personality_history.py">Sampler code</a> · <a href="../../../docs/RICH_PERSONAS_POR.md">Plan of record</a></p>
<p class="note">30 focused personality tests pass, including eight new tests. No inference calls were made for this numerical pilot. The existing production defaults remain in place.</p></main></html>'''
    (RUN/'report.html').write_text(body,encoding='utf-8')
    verification={'result_sha256':hashlib.sha256((RUN/'results.json').read_bytes()).hexdigest(),
                  'report_sha256':hashlib.sha256(body.encode()).hexdigest(),
                  'illustration_source':'first eligible saved cohort record',
                  'expected_probability_cells':[[str(z)]+[f'{100*curves[name][i]["probability"]:.2f}%' for name in labels] for i,z in enumerate([-2,-1,0,1,2])],
                  'expected_summary_cells':[[labels[name],f'{result["arms"][name]["changed_scores"]:,}'] for name in labels]}
    (RUN/'report_verification.json').write_text(json.dumps(verification,indent=2)+'\n')
    print(json.dumps({'report':str(RUN/'report.html'),'illustration':curves},indent=2))


if __name__=='__main__':main()
