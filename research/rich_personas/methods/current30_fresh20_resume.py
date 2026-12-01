"""Prepare an explicit retry of unfinished stages; preserve the original run."""
import hashlib
import json
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
SOURCE=ROOT/(sys.argv[1] if len(sys.argv)>1 else 'artifacts/rich/gemma_current30_fresh20')
TARGET=ROOT/(sys.argv[2] if len(sys.argv)>2 else 'artifacts/rich/gemma_current30_fresh20_resume_inputs')
assert (SOURCE/'summary.json').exists(), 'Wait for the original generator to terminate.'
summary=json.loads((SOURCE/'summary.json').read_text())
assert summary['failures'], 'No recovery is necessary.'
assert all('Request exceeds the context budget; no dispatch made.' in f['error'] for f in summary['failures']), summary['failures']
assert not TARGET.exists()
TARGET.mkdir()
links=[];excluded=[]
for path in sorted((SOURCE/'stages').glob('*/*.attempt*.json')):
    stage=path.name.split('.')[0]
    valid_stage=path.with_name(stage+'.json').exists()
    if not valid_stage:
        excluded.append({'path':str(path),'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'reason':'stage never validated; prior attempt and budget refusal remain in original run'})
        continue
    target=TARGET/'stages'/path.parent.name/path.name
    target.parent.mkdir(parents=True,exist_ok=True)
    target.symlink_to(path)
    assert target.resolve()==path and target.read_bytes()==path.read_bytes()
    links.append({'source':str(path),'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'stage':stage,'id':path.parent.name})
ledger={
 'purpose':'One bounded fresh start of each unfinished life stage after context-budget refusal. Same twenty sampled people, source code, facts, personality, upstream successful responses and writer settings.',
 'original_run':str(SOURCE),'original_manifest_sha256':hashlib.sha256((SOURCE/'manifest.json').read_bytes()).hexdigest(),
 'original_profiles_sha256':hashlib.sha256((SOURCE/'profiles.jsonl').read_bytes()).hexdigest(),
 'original_failures':summary['failures'],'complete_original_profiles':summary['fully_completed_n'],
 'valid_stage_receipts':links,'excluded_failed_stage_receipts':excluded,
 'sample_replacements':False,'manual_life_or_prose_edits':False,'source_code_changes':False,
 'retry_scope':'The unchanged real generator replays exact successful requests and makes fresh calls only where a completed stage is absent. Original failed raw receipts are retained and linked here. This recovery is not an independent fresh cohort.'}
(TARGET/'recovery_lineage.json').write_text(json.dumps(ledger,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({'original_complete':summary['fully_completed_n'],'original_failed':len(summary['failures']),'valid_receipts_available_for_exact_replay':len(links),'excluded_failed_attempts':len(excluded)}))
