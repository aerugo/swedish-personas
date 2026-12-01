"""Static scientific plot and inspectable research report, no inference."""
import html
import json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

ROOT=Path(__file__).resolve().parents[3]
RUN=ROOT/'artifacts/rich/aspect_bridge_sensitivity_v1'


def main():
    data=json.loads((RUN/'results.json').read_text());scenario=data['results']['kandler_reference']
    levels=[0.,.5,.8,1.];fig,axes=plt.subplots(5,2,figsize=(10,13),sharex=True,sharey=True)
    for i,(ax,name) in enumerate(zip(axes.flat,data['aspects'])):
        expected=[scenario[str(l)]['expected_history_mean_contrast'][i]*10 for l in levels]
        observed=[scenario[str(l)]['history_mean_contrast'][i]*10 for l in levels]
        ax.plot(levels,expected,color='#17624e',label='Conditional expectation')
        ax.scatter(levels,observed,color='#b45c39',s=25,label='One simulation')
        ax.axhline(0,color='#bbb',linewidth=.8);ax.set_title(name.capitalize());ax.grid(alpha=.16)
        ax.set_xticks(levels)
    for ax in axes[-1]:ax.set_xlabel('Assumed instrument link λ')
    fig.supylabel('Difference between assigned history groups (T points)',fontsize=11,x=.015)
    axes[0,0].legend(fontsize=8)
    fig.suptitle('The assumed bridge changes induced aspect/history associations\n19,345 fixed fictional employees; Kandler-reference research scenario',fontsize=12)
    fig.tight_layout(rect=(.03,0,1,.95));fig.savefig(RUN/'aspect_history_sensitivity.png',dpi=150);plt.close(fig)
    esc=html.escape
    rows=[]
    for l in levels[::-1]:
        v=scenario[str(l)]
        rows.append(f'<tr><td>{l:g}</td><td>{v["mean_absolute_display_change"]:.2f}</td><td>{100*v["changed_display_scores_fraction"]:.1f}%</td><td>{min(v["latent"]["low_tail"])*100:.1f}–{max(v["latent"]["low_tail"])*100:.1f}%</td><td>{min(v["latent"]["high_tail"])*100:.1f}–{max(v["latent"]["high_tail"])*100:.1f}%</td></tr>')
    page='''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Aspect bridge sensitivity</title><style>*{box-sizing:border-box}body{max-width:1100px;margin:auto;padding:24px;font:17px/1.6 system-ui;background:#f3f2ed;color:#25332e}h1,h2{font-family:Georgia,serif}article{background:#fffefa;padding:24px;border:1px solid #d9ded5;border-radius:12px;margin:24px 0}a{color:#17624e}img{width:100%;height:auto}table{border-collapse:collapse;width:100%}td,th{text-align:left;padding:10px;border-bottom:1px solid #ddd}.scroll{overflow:auto}p,li{overflow-wrap:anywhere}@media(max-width:600px){body{padding:12px}article{padding:16px}}</style><h1>The ten-aspect bridge matters</h1><p>Research sensitivity audit · 19,345 archived fictional employees · No new biographies or inference</p><article><h2>Finding</h2><p><strong>Population-looking distributions can conceal substantial differences in individuals.</strong> Weakening the assumed domain-to-aspect link to 0.8 changes an aspect score by 4.39 T points on average in the reference scenario, while the Swedish domain scores and histories remain exactly fixed. This is a sensitivity result, not evidence that 0.8 is the right value.</p><p>The baseline equates standardized BFAS composites with the Swedish BFI-2-XS model input. We add explicit independent instrument discrepancy at weaker links, retaining all ten aspects and their residual variation. The zero-link case is a diagnostic, not a proposed production model.</p><div class="scroll"><table><thead><tr><th>Link λ</th><th>Mean absolute score change</th><th>Individual scores changed</th><th>Lower-tail range</th><th>Upper-tail range</th></tr></thead><tbody>'''+''.join(rows)+'''</tbody></table></div><p>Tail ranges span the ten latent aspects, using thresholds of −1.5 and +1.5 standard units. Changes compare rounded 20–80 T scores to λ=1. The table uses one declared history-effect scenario; all four scenarios are retained in the full results.</p></article><article><h2>What the chart means</h2><p>These are unadjusted differences between assigned history groups in a synthetic cohort. They include its demographic and occupational composition. They are neither causal crime effects nor measured Swedish aspect associations. Lines are conditional expectations for the fixed inputs; points include finite-simulation variation.</p><a href="aspect_history_sensitivity.png"><img src="aspect_history_sensitivity.png" alt="Ten aspect panels showing history-group differences at four assumed instrument-link strengths"></a><p><a href="aspect_history_sensitivity.png">Open the full-resolution chart</a></p></article><article><h2>Checks and boundaries</h2><p>All 16 numerical conditions pass the predeclared six-Monte-Carlo-standard-error screens; the largest standardized discrepancy is 2.637. At the original link, 1,024 comparisons reproduce the existing sampler's public aspect scores exactly. All 4,018 assigned histories and 229 subset histories are unchanged. Domain inputs, source files and conditioning cells are unchanged.</p><p>This does not identify the correct cross-instrument link or validate Swedish aspect norms. Scalar attenuation, Gaussian discrepancy and transported Swiss covariance remain explicit assumptions. The current adapter's rounded-domain boundary is retained. No strength is selected and no production default changes.</p><p>The underlying covariance comes from a <a href="https://journals.sagepub.com/doi/full/10.1177/27000710251391609">Swiss BFAS validation study</a>; it does not establish this Swedish cross-instrument bridge.</p><p><a href="../../../research/rich_personas/personality/ASPECT_BRIDGE_SENSITIVITY_PLAN_2026-11-29.md">Predeclared method</a> · <a href="results.json">Full numeric results</a> · <a href="manifest.json">Frozen inputs and runtime</a> · <a href="../../../research/rich_personas/personality/audit_aspect_bridge.py">Reproducible analysis</a></p></article></html>'''
    (RUN/'report.html').write_text(page)
    print(json.dumps({'report':str(RUN/'report.html'),'plot':str(RUN/'aspect_history_sensitivity.png')}))


if __name__=='__main__':main()
