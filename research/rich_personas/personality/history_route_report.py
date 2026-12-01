"""Render the numerical route comparison; no generated biographies are implied."""
import html
import json
import math
from pathlib import Path

import numpy as np
from audit_history_routes import ROOT, HERE, OUT, ARMS, sha, write
from grounded_population import PopulationSampler
from rich_personality import TRAITS
from rich_personality_history import group_moments, logistic_normal
from rich_personality_joint import JointPersonalitySampler
from rich_personality_target import from_population_sampler


def main():
    result = json.loads((OUT / 'results.json').read_text())
    manifest = json.loads((OUT / 'manifest.json').read_text())
    assert manifest['status'] == 'completed'
    assert sha(OUT / 'results.json') == manifest['result_sha256']
    assert sha(OUT / 'cohort.jsonl') == manifest['cohort_sha256']
    assert all(sha(ROOT / p) == value for p, value in manifest['frozen_sha256'].items())
    examples = json.loads((OUT / 'examples.json').read_text())
    first_uuid = examples[0]['base']['uuid']
    cases = {x['scenario']: x for x in examples if x['base']['uuid'] == first_uuid}
    weights, target = from_population_sampler(PopulationSampler())
    joint = JointPersonalitySampler(weights, strength=1, target_scope=target['target_scope'])
    assert joint.receipt == manifest['occupation_receipt']
    mappings = json.loads((HERE / 'history_measurement_mappings_2026-11-29.json').read_text())['mappings']
    base = examples[0]['base']
    resolved, _ = joint.resolve(base)
    mean, covariance, _ = group_moments(joint, resolved)
    covariance = np.array(covariance)
    cidx = list(TRAITS).index('conscientiousness')
    c_sd = math.sqrt(covariance[cidx, cidx])
    curves = {}
    for arm, case in cases.items():
        receipt = case['forward']['receipt']
        loading = np.array(mappings[ARMS[arm][0]]['loading'])
        cov_z_c = float(loading @ covariance[:, cidx])
        conditional_var = receipt['z_variance_in_group'] - cov_z_c**2 / covariance[cidx, cidx]
        points = []
        for z in (-2, 0, 2):
            conditional_mean = receipt['z_mean_in_group'] + cov_z_c / c_sd * z
            probability = logistic_normal(receipt['alpha'] + receipt['beta'] * conditional_mean,
                receipt['beta']**2 * conditional_var)
            points.append({'conscientiousness_group_sd': z, 'probability': probability})
        curves[arm] = points
    explanation = {'scope': 'Illustration for first eligible base only; not an additional acceptance gate or measured Swedish conditional rate.',
        'uuid': first_uuid, 'age': base['age'], 'sex': base['sex'], 'cell': list(resolved),
        'history_period': examples[0]['specification']['reference_period'],
        'target': examples[0]['specification']['parent_target'], 'curves': curves,
        'method': 'Integrate the Gaussian conditional distribution of all other domains and the measurement residual given group-standardized conscientiousness.'}
    write(OUT / 'probability_illustration.json', explanation)
    rendered = {}
    def value(key, number, percent=False):
        display = f'{number * 100:.3f}%' if percent else f'{number:.3f}'
        rendered[key] = display
        return '<span data-check="' + html.escape(key) + '">' + display + '</span>'
    def table(headers, rows):
        return '<div class="scroll"><table><thead><tr>' + ''.join('<th>' + h + '</th>' for h in headers) + '</tr></thead><tbody>' + ''.join('<tr>' + ''.join('<td>' + str(c) + '</td>' for c in row) + '</tr>' for row in rows) + '</tbody></table></div>'
    rate_rows = []
    for arm, details in result['arms'].items():
        a, b = (details['routes'][route] for route in ('forward', 'reverse'))
        rate_rows.append([html.escape(arm), value(arm + '-f-parent', a['history_rate'], True),
            value(arm + '-r-parent', b['history_rate'], True), value(arm + '-f-subset', a['fraud_rate'], True),
            value(arm + '-r-subset', b['fraud_rate'], True)])
    probability_rows = [[html.escape(arm)] + [value(arm + '-p-' + str(point['conscientiousness_group_sd']),
        point['probability'], True) for point in points] for arm, points in curves.items()]
    spread_rows = []
    for arm, details in result['arms'].items():
        for route in ('forward', 'reverse'):
            stats = details['routes'][route]['within_history_latent_domains']
            spread_rows.append([html.escape(arm), route] + [value(arm + '-' + route + '-sd-' + h,
                stats[h]['sd'][cidx] * 10) for h in ('0', '1')])
    reference = result['arms']['kandler_reference']
    aspect_rows = []
    for i, name in enumerate(result['aspect_order']):
        a, b = reference['routes']['forward']['aspects'], reference['routes']['reverse']['aspects']
        aspect_rows.append([html.escape(name), value(name + '-fm', a['mean'][i]), value(name + '-rm', b['mean'][i]),
            value(name + '-fs', a['sd'][i]), value(name + '-rs', b['sd'][i])])
    status = 'Passes the declared numerical screens' if result['screen_pass'] else 'Requires investigation: numerical screen failed'
    body = '''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; img-src data:">
<title>Swedish Personas · Probabilities and individual variation</title>
<style>body{font:17px/1.6 system-ui,sans-serif;background:#f4f2eb;color:#19312e;margin:0}main{max-width:1120px;margin:auto;padding:32px}h1,h2{font-family:Georgia,serif;line-height:1.2}h1{font-size:2.5rem}section{background:white;border:1px solid #d8ded6;border-radius:12px;padding:26px;margin:24px 0}a{color:#006c59}table{border-collapse:collapse;width:100%;font-size:.9rem}th,td{padding:10px;text-align:left;border-bottom:1px solid #d8ded6}th{background:#edf3ef}.scroll{overflow-x:auto}code{overflow-wrap:anywhere}nav{display:flex;gap:18px;flex-wrap:wrap}.status{font-weight:700}.note{color:#53645e}@media(max-width:600px){main{padding:16px}section{padding:18px}h1{font-size:2rem}}</style><main>
<h1>Probability, not prescription</h1>
<p>Two sampling orders for the same assumed personality/history model. Numerical development only: no new biographies, inference calls or production activation.</p>
<nav><a href="#rates">Population rates</a><a href="#chance">Unusual combinations</a><a href="#aspects">Ten aspects</a><a href="#evidence">Evidence</a></nav>
<section><h2>Decision</h2><p class="status">''' + status + '</p><p>' + str(result['eligible_n']) + ''' eligible cases from 50,000 actual generated bases, four declared coefficient/mapping scenarios and two sampling orders. Fixed base records and established histories remain unchanged. Each forward outcome is a separate research draw, not an edit to the reverse-route person.</p>
<p>The largest paired or reference-moment discrepancy is ''' + value('maximum-z', result['max_paired_or_absolute_z']) + ''' Monte Carlo standard errors; the declared investigation threshold is 5. Checks cover rates, all five domains’ first and second moments, joint tail probabilities, conditional means and a 2,048-case ten-aspect prefix. They are numerical diagnostics, not proof that the imported association is true in Sweden.</p>
<p>The two orders are: <strong>history → conditional personality</strong>, using the existing sampler; and <strong>personality → probabilistic new history</strong>, using the same joint likelihood. The arrows describe calculation order, not causation.</p></section>
<section id="rates"><h2>Population rates are retained within sampling error</h2><p>Mean source-adapter targets in the eligible cohort: parent history ''' + value('target-parent', result['mean_parent_target'], True) + ', nested fraud history ' + value('target-subset', result['mean_subset_target'], True) + '''. Different random draws need not produce identical observed totals.</p>''' + table(['Scenario', 'Forward: history', 'Reverse: history', 'Forward: fraud', 'Reverse: fraud'], rate_rows) + '''<p class="note">“History” is the adapter’s source-window lagföring measure. Fraud is a specified subset. These are neither lifetime offending rates nor predictions of future crime. The existing residence/cohort model-prior labels remain attached.</p></section>
<section id="chance"><h2>Unusual combinations remain possible</h2><p>Illustration for the first eligible case, fixed before looking at outcomes: age ''' + str(base['age']) + ', ' + html.escape(base['sex']) + '. Integrated parent target: ' + value('illustration-target', explanation['target'], True) + '''. Each column conditions on conscientiousness within that person’s demographic/education/occupation group and integrates the other traits.</p>''' + table(['Scenario', '2 group SD below mean', 'At group mean', '2 group SD above mean'], probability_rows) + '''<p>These are model probabilities under explicitly transported assumptions, not observed Swedish rates. A random outcome draw remains necessary. No fixed percentage of “exceptions” is manufactured. The full reference scenario is a sensitivity setting, not a recommended stronger effect.</p>
<h3>People with the same history still vary</h3><p>Within-history conscientiousness standard deviation, expressed in T-score points before rounding and clipping:</p>''' + table(['Scenario', 'Route', 'History absent: SD', 'History present: SD'], spread_rows) + '''<p>Broad spread persists in both groups. A history is not converted into a temperament label or a compulsory organising theme for the biography.</p></section>
<section id="aspects"><h2>All ten aspects survive both routes</h2><p>First 2,048 eligible cases, Kandler reference scenario. Means and standard deviations of the existing modeled aspect scores:</p>''' + table(['Aspect', 'Forward mean', 'Reverse mean', 'Forward SD', 'Reverse SD'], aspect_rows) + '''<p>All four scenarios’ covariance, quantiles and history/aspect checks are in the structured results. This uses the existing imported aspect model; no aspect-specific crime coefficient or Swedish BFAS norm has been established.</p></section>
<section><h2>What this changes in the pipeline plan</h2><p>The two sampling routes now have numerical development evidence. Keep the foundation-first route for already assigned histories. A future new-outcome interface can use the other conditional of the same joint, provided it retains unrounded domains, source windows, subset constraints and reproducible draws.</p><p>Using rounded and clipped public scores in the likelihood instead of the original latent values changes a probability by as much as ''' + value('maximum-rounding-gap', result['max_probability_change_if_rounded_scores_used'] * 100) + ''' percentage points in this run. The largest differences involve clipping. Preserve the unrounded joint state, or reconstruct it exactly from versioned receipts, before sampling another linked outcome.</p><p>Before adding another outcome, specify its supported joint dependencies and audit induced correlations. Do not combine unrelated published effects as independent corrections. Editing linked anchors, wider source coverage, transport validity, rich Swedish prose and fresh release acceptance remain open. No new generator flag or production export is enabled by this report.</p></section>
<section id="evidence"><h2>Evidence and reproducibility</h2><ul>
<li><a href="results.json">Complete numeric results and checks</a></li><li><a href="manifest.json">Frozen inputs, runtime and model assumptions</a></li>
<li><a href="cohort.jsonl">Every paired outcome and domain draw</a></li><li><a href="specifications.json">Source-defined marginal specifications</a></li>
<li><a href="examples.json">First four cases: complete draw receipts</a></li><li><a href="probability_illustration.json">Probability illustration and derivation</a></li>
<li><a href="rounding_diagnostic.json">Rounded-score diagnostic and clipping distinction</a></li>
<li><a href="../../../research/rich_personas/personality/HISTORY_ROUTE_PLAN_2026-11-29.md">Predeclared plan and stopping rule</a></li>
<li><a href="../../../docs/RICH_PERSONAS_POR.md">Plan of record</a></li></ul>
<p class="note">The source coefficient concerns Danish nontraffic convictions; the Swedish target is a broader cumulative lagföring measure. The measurement mappings and the BFAS bridge are transported. Passing arithmetic checks cannot resolve these evidence limitations.</p></section></main></html>'''
    (OUT / 'report.html').write_text(body)
    verification = {'report_sha256': sha(OUT / 'report.html'), 'results_sha256': sha(OUT / 'results.json'),
        'expected_display_values': rendered, 'illustration_sha256': sha(OUT / 'probability_illustration.json')}
    write(OUT / 'report_verification.json', verification)
    print(json.dumps({'report_sha256': verification['report_sha256'], 'checked_values': len(rendered),
        'first_case': first_uuid, 'screen_pass': result['screen_pass']}))


if __name__ == '__main__':
    main()
