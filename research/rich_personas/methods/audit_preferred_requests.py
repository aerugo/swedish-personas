"""Read-only comparison of archived preferred and later writer requests."""
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/'artifacts/rich/preferred_request_audit_v1'
SOURCES={'preferred':ROOT/'artifacts/rich/gemma_styleguide_v1_8k',
    'worked_examples':ROOT/'artifacts/rich/gemma_material_examples_pair3',
    'authored_material':ROOT/'artifacts/rich/gemma_enriched_material_pair3'}
sha=lambda b:hashlib.sha256(b).hexdigest()


def main():
    if OUT.exists():raise ValueError('Preserve existing request audits')
    OUT.mkdir(parents=True)
    records=[]
    for label,folder in SOURCES.items():
        for p in sorted(folder.glob('**/prose.attempt1.json')):
            raw=p.read_bytes();env=json.loads(raw);rec=env['receipt'];req=rec['request']
            body=json.loads(req['messages'][1]['content']); material=body['berattelsematerial']
            records.append({'group':label,'path':str(p.relative_to(ROOT)),'sha256':sha(raw),
                'model':req['model'],'temperature':req['temperature'],'max_tokens':req['max_tokens'],
                'system_sha256':sha(req['messages'][0]['content'].encode()),
                'thinking_setting':req.get('chat_template_kwargs'),
                'reported_reasoning_tokens':rec.get('usage',{}).get('completion_tokens_details',{}).get('reasoning_tokens'),
                'prompt_tokens':rec.get('usage',{}).get('prompt_tokens'),
                'payload_keys':list(body),'payload_chars':{k:len(json.dumps(v,ensure_ascii=False)) for k,v in body.items()},
                'material_count':len(material),'material_words':sum(len(d['text'].split()) for d in material),
                'prioritized_material_count':sum(d.get('prioriterad') is True for d in material),
                'field_tagged_material_count':sum(bool(d.get('fields')) for d in material),
                'statistical_row_counts':{k:len(body['statistiska_ramar'][k]) for k in ('innehall','endast_kontroll')}})
    assert len(records)==14
    assert len({r['system_sha256'] for r in records})==1
    assert {(r['model'],r['temperature'],r['max_tokens']) for r in records}=={('nvidia/google/gemma-4-31b-it',.7,8192)}
    assert {r['reported_reasoning_tokens'] for r in records}=={0}
    result={'scope':'Different people and material; observational request comparison, not causal inference or provider-weight identity.',
        'records':records,'same_writer_system':True,'same_reported_model_temperature_output_allowance':True,
        'all_report_zero_reasoning':True,'inputs_unchanged':all(sha((ROOT/r['path']).read_bytes())==r['sha256'] for r in records)}
    (OUT/'audit.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({'requests':len(records),'same_system':True,'same_settings':True,'source_files_unchanged':result['inputs_unchanged']}))
    for r in records:print(r['group'],r['path'].split('/')[-2],r['material_count'],r['material_words'],r['prioritized_material_count'],r['statistical_row_counts'],r['prompt_tokens'])


if __name__=='__main__':main()
