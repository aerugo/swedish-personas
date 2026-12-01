"""Validate source extraction, not the production sampling distribution."""
import hashlib
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
doc=json.loads((HERE/'findings.json').read_text())
checks=[]
def check(label,condition,detail=None):
    checks.append({'check':label,'passed':bool(condition),'detail':detail})

check('Distinct active evidence families',len({c['id'] for c in doc['components']})==len(doc['components']))
source_ids={s['id'] for s in doc['sources']}
check('All component source references exist',all(s in source_ids for c in doc['components'] for s in c['source_ids']))
for f in doc['files']:
    p=(ROOT/f['repo_path']) if 'repo_path' in f else (HERE/f['path'])
    check('Source file hash: '+str(p.relative_to(ROOT)),hashlib.sha256(p.read_bytes()).hexdigest()==f['sha256'])

records=[]; can={}; ntu=[]
for c in doc['components']:
    records.extend(c['records'])
    for table in c.get('evidence_tables',[]):
        if 'table' in table:can[table['table']]=table
        else:ntu.append(table); records.extend(table['records'])
check('All record percentages bounded',all(0<=r['percent']<=100 for r in records if 'percent' in r))
check('All extracted confidence intervals ordered',all(r['ci95_low']<=r['percent']<=r['ci95_high'] for r in records if r.get('ci95_low') is not None and r.get('ci95_high') is not None))
check('No empty numeric extraction for NTU table',all(t['records'] for t in ntu))
for n in ['5','33','42','56','62']:
    for sex in ['Män','Kvinnor','Alla']:
        total=sum(c['value'] for c in can[n]['cells'] if c['subgroup']==sex)
        check(f'CAN table{n} categorical sum {sex}',abs(total-100)<=.051,{'sum':total,'tolerance_percentage_points':.051})
for n in ['64','65']:
    for age in ['18-29 år','30-49 år','50-64 år','65-84 år']:
        total=sum(c['value'] for c in can[n]['cells'] if c['subgroup']==age)
        check(f'CAN PGSI table{n} categorical sum {age}',abs(total-100)<=.051,{'sum':total})
quarantined=[c for t in can.values() for c in t['cells'] if c.get('quarantine')]
check('Two impossible all-sex daily-vaping aggregates quarantined',len(quarantined)==2)
check('Small-cell formatting preserved',any(c.get('small_cell_warning') for t in can.values() for c in t['cells']))
import sys
sys.path.insert(0,str(ROOT/'src'))
from rich_health_crime import HealthCrimeSampler
sampler=HealthCrimeSampler(ROOT)
needed={family for c in sampler.components for family in c['research_families']}
check('Evidence contains exactly the active sampler families',needed=={c['id'] for c in doc['components']})
out={'checked':'2026-11-28','scope':'Source extraction and measurement boundary checks only; no production distribution validation','checks':checks,'passed':sum(x['passed'] for x in checks),'failed':sum(not x['passed'] for x in checks)}
(HERE/'qa.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({'passed':out['passed'],'failed':out['failed'],'failures':[x for x in checks if not x['passed']]},ensure_ascii=False,indent=2))
assert out['failed']==0
