"""Complete frozen pairs after confirmed host timeout; no quality retries."""
import json
from concurrent.futures import ThreadPoolExecutor,as_completed
from pathlib import Path
import measurement_contract_run as exp

cases=exp.frozen()
original=exp.RUN
target=original/'completion'
# The timed-out command is terminal. Two Marie requests have dispatch markers
# but no response. Preserve them and count their provider outcome as unknown.
lost=[]
for arm in exp.ARMS:
    folder=original/arm/'stages'/cases[1]['row']['id']
    assert (folder/'life.dispatch1.json').exists()
    assert not list(folder.glob('*.attempt*.json'))
    assert not (folder/'life.json').exists()
    lost.append(str((folder/'life.dispatch1.json').relative_to(exp.ROOT)))
assert sum(len(list((original/arm).glob('stages/*/*.dispatch*.json'))) for arm in exp.ARMS)==6
exp.pipeline.write_fixed_json(target/'manifest.json',{
    'source_manifest_sha256':exp.sha(original/'manifest.json'),
    'operations_amendment_sha256':exp.sha(Path(__file__).with_name('MEASUREMENT_CONTRACT_OPERATIONS_2026-11-30.md')),
    'completion_script_sha256':exp.sha(Path(__file__)),
    'lost_dispatches':lost,'lost_provider_outcome':'unknown; no response received before confirmed host termination',
    'max_additional_calls':8,'max_total_attempted_calls':14,
    'cases':[c['row']['id'] for c in cases[1:]],'quality_retries':0,
    'frozen_messages_settings_unchanged':True})
exp.RUN=target
with ThreadPoolExecutor(max_workers=2) as pool:
    futures=[pool.submit(exp.one,c,arm) for c in cases[1:] for arm in exp.ARMS]
    for f in as_completed(futures):print(json.dumps(f.result(),ensure_ascii=False),flush=True)
