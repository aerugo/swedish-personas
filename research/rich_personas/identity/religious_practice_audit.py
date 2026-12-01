"""Verify the real recipe0.30 run and its saved provider receipts, offline."""
import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'src'))
from rich_pipeline import StageRunner
from rich_religious_practice import AttendanceModel,validate_row,FREQUENCY,THRESHOLD


def read(p):return json.loads(p.read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--run',type=Path,required=True)
    run=ap.parse_args().run;manifest=read(run/'manifest.json')
    rows={x['id']:x for x in read(run/'sampled.json')}
    profiles=[json.loads(x) for x in (run/'profiles.jsonl').read_text().splitlines()]
    model=AttendanceModel(run/'source_inputs');checks=[];usage={'responses':0,'prompt_tokens':0,'completion_tokens':0,'total_tokens':0}
    for p in profiles:
        row=rows[p['id']];validate_row(row,p,model)
        a={x['id']:x for x in p['selected_components']}
        assert len(a['personality_bfas_aspects']['value'])==10
        checks.append({'id':p['id'],'frequency':a[FREQUENCY]['value'],'threshold':a[THRESHOLD]['value'],
            'components_changed_by_editor':[x['id'] for x in p['selected_components'] if x.get('edit')],
            'complete_fields':len(p['texts']),'words':sum(len(s.split()) for s in p['texts'].values())})
    requests=[];headroom=[]
    for path in sorted(run.glob('stages/*/*.attempt*.json')):
        envelope=read(path);stage,number=path.name.split('.attempt');number=int(number.split('.')[0])
        budget=StageRunner.validate_saved_attempt(path.parent,path.parent.name,stage,number,envelope,require=True)
        assert budget['dispatch_allowed'] and not budget['messages_truncated'] and not budget['output_allowance_reduced']
        headroom.append(budget['estimated_headroom'])
        receipt=envelope['receipt'];assert not envelope.get('reused_from')
        usage['responses']+=1
        for k in ('prompt_tokens','completion_tokens','total_tokens'):usage[k]+=receipt['usage'][k]
        if stage=='prose':assert receipt['request']['max_tokens']==8192
        requests.append({'path':str(path.relative_to(run)),'sha256':sha(path),'request_sha256':receipt['request_sha256']})
    for relative,expected in manifest['source_code_hashes'].items():
        assert sha(run/'code_snapshot'/relative)==expected
    result={'checks':checks,'usage':usage,'requests':requests,'minimum_context_headroom':min(headroom),
        'profiles_sha256':sha(run/'profiles.jsonl'),'manifest_sha256':sha(run/'manifest.json'),
        'scope':'Draws, source/seed reconstruction, ten-aspect retention and dispatch integrity. Text meaning and quality require the separate complete reading.'}
    (run/'mechanical_verification.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({k:v for k,v in result.items() if k!='requests'},ensure_ascii=False))


if __name__=='__main__':main()
