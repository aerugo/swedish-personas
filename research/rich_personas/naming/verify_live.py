"""Verify the complete fixed-person integration and expose exact stage evidence."""
import hashlib
import html
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'src'))
from rich_export import load_run, LISTS
from rich_name_dependencies import reconstruct, validate_row
from rich_pipeline import digest

RUN = ROOT / 'artifacts/rich/dependent_names_nemotron3_v2'
PRIOR = ROOT / 'artifacts/rich/dependent_names_nemotron3'
OUT = ROOT / 'reports/naming-validation-2026-11-30'

def read(path): return json.loads(path.read_text())
def show(title, obj):
    value = obj if isinstance(obj, str) else json.dumps(obj, ensure_ascii=False, indent=2)
    return '<details><summary>' + html.escape(title) + '</summary><pre>' + html.escape(value) + '</pre></details>'

def main():
    bundle = load_run(RUN)  # Normal production reconstruction, stage and cohort gates.
    manifest, registry = read(RUN/'manifest.json'), read(RUN/'registry.json')
    model = reconstruct(RUN, manifest, registry)
    rows = read(RUN/'sampled.json')
    assert rows == read(PRIOR/'sampled.json')
    assert read(RUN/'summary.json')['all_people_accounted_for'] is True
    assert read(RUN/'failures.json') == []
    checks, sections, calls = [], [], []
    for row in rows:
        ident = row['id']; profile = read(RUN/'profiles'/(ident+'.json'))
        name = row['base']['name']; previous = row['base']['naming_receipt']['previous_identifier']
        validate_row(row, profile, model)
        assert len(profile['texts']) == 11 and all(profile['texts'].values())
        all_text = '\n'.join(profile['texts'].values())
        assert name in all_text
        if isinstance(previous, dict): old_name = previous.get('name')
        else: old_name = previous
        assert not old_name or old_name == name or old_name not in all_text
        for field in LISTS:
            assert isinstance(profile[field], list) and profile[field]
        old = PRIOR/'profiles'/(ident+'.json')
        unchanged = None
        if old.exists():
            original = read(old)
            unchanged = all(profile[k] == original[k] for k in ('base','life_record','texts'))
            assert unchanged
        checks.append({'id':ident,'name':name,'full_name_in_prose':True,'text_fields':11,
                       'naming_reconstructed':True,'completed_prior_biography_replayed_unchanged':unchanged})
        parts = ['<section><h2>'+html.escape(name)+'</h2>',show('Complete sampled record: all fixed inputs and naming provenance',row)]
        folder = RUN/'stages'/ident
        for stage in ['believability','editor','temperament','work','life','prose']:
            attempts = sorted(folder.glob(stage+'.attempt*.json'))
            if not attempts:
                continue
            parts.append('<h3>'+stage+'</h3>')
            for f in attempts:
                envelope = read(f); receipt = envelope['receipt']; request = receipt['request']
                is_replay = 'reused_from' in envelope
                calls.append({'id':ident,'stage':stage,'attempt':f.name,'replayed':is_replay,
                    'receipt_sha256':hashlib.sha256(f.read_bytes()).hexdigest(),
                    'usage':receipt.get('usage',{}),'elapsed_seconds':receipt.get('elapsed_seconds')})
                parts.append(show(f.name+' — full request, including every prompt and all context',request))
                parts.append(show(f.name+' — response text',receipt['text']))
                parts.append(show(f.name+' — provenance and usage',{
                    'reused_from':envelope.get('reused_from'),'usage':receipt.get('usage'),
                    'elapsed_seconds':receipt.get('elapsed_seconds'),'request_sha256':receipt.get('request_sha256')}))
            final = folder/(stage+'.json')
            if final.exists(): parts.append(show('Validated stage result, normalization and attempt diagnostics',read(final)))
        parts.append(show('Complete final persona record',profile));parts.append('</section>')
        sections.extend(parts)
    result={'passed':True,'scope':'Three fixed development personas; name retention and pipeline/export integrity, not population or prose-quality acceptance',
        'run':str(RUN),'model':manifest['model'],'thinking':False,'rows':checks,
        'new_calls_in_recovery':sum(not c['replayed'] for c in calls),
        'replayed_receipts_in_recovery':sum(c['replayed'] for c in calls),'calls':calls,
        'source_manifest_sha256':digest(manifest),'previous_failures':read(PRIOR/'failures.json'),
        'gemma_failures':read(ROOT/'artifacts/rich/dependent_names_live3_v2/failures.json')}
    (OUT/'live-verification.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    page='''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Exact live naming trace</title><style>body{font:16px/1.6 system-ui;max-width:1100px;margin:40px auto;padding:0 20px;overflow-wrap:anywhere;color:#21313d;background:#f7f9fa}section{border-top:2px solid #187569;margin:35px 0}details{margin:12px 0;background:white;padding:12px}summary{cursor:pointer;font-weight:600}pre{white-space:pre-wrap;overflow-wrap:anywhere;font-size:12px;max-height:650px;overflow:auto}a{color:#075ca1}</style><h1>Three complete name-to-biography traces</h1><p><a href="report.html">Naming report</a> · <a href="live-personas.html">Read the three biographies</a> · <a href="live-verification.json">Verification ledger</a></p><p>Fixed indices 0, 3 and 9 from seed 20261130181; Nemotron 3.5 Super VL, thinking disabled. This is a targeted development integration check. All prompts, contextual inputs, responses, retry diagnostics and final records are inspectable below. Completed responses from the first Nemotron run were replayed exactly; the recovery made the work-schema error specific without relaxing its validation.</p>'''
    page+=show('Checks and complete failure / recovery ledger',result)+''.join(sections)+'</html>'
    (OUT/'live-trace.html').write_text(page)
    print(json.dumps({k:result[k] for k in ('passed','rows','new_calls_in_recovery','replayed_receipts_in_recovery')},ensure_ascii=False))

if __name__ == '__main__': main()
