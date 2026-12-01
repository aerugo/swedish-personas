"""Recover research joint states beside an existing, unmodified generation run."""
import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'src'))
from rich_pipeline import digest as pipeline_digest
from rich_personality_joint import digest
from rich_personality_history_integration import reconstruct, validate_row, history_bundle
from rich_personality_joint_state import JointHistoryState, DEPENDENCIES, VERSION


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_text())


def recover(run, output):
    run, output = run.resolve(), output.resolve()
    if output == run or run in output.parents or output.exists():
        raise ValueError('Use a new output directory outside the original run')
    manifest, registry, rows = (read(run/name) for name in ('manifest.json','registry.json','sampled.json'))
    if manifest.get('recipe') not in ('rich-swedish-development-0.29','rich-swedish-development-0.30'):
        raise ValueError('Unsupported generation recipe')
    if pipeline_digest(registry)!=manifest['registry_sha256'] or pipeline_digest(rows)!=manifest['sample_sha256']:
        raise ValueError('Generation inputs differ from the manifest')
    hashes = {name:sha(run/name) for name in ('manifest.json','registry.json','sampled.json','profiles.jsonl')}
    for relative, expected in manifest['source_input_hashes'].items():
        if sha(run/'source_inputs'/relative)!=expected:
            raise ValueError('Archived source changed: '+relative)
    for relative, expected in manifest['source_code_hashes'].items():
        if sha(run/'code_snapshot'/relative)!=expected:
            raise ValueError('Archived implementation changed: '+relative)
    # Reconstruct through the same relevant implementation, never silently run
    # a newer sampler against an older receipt. A future migration needs a version.
    for name in DEPENDENCIES:
        if name == 'rich_personality_joint_state.py':
            continue
        relative = 'src/'+name
        if sha(ROOT/relative)!=manifest['source_code_hashes'].get(relative):
            raise ValueError('Sampler code differs from original run: '+relative)
    sampler, aspect_model = reconstruct(run,manifest,registry)
    api = JointHistoryState(sampler,aspect_model)
    profiles = {p['id']:p for p in map(json.loads,(run/'profiles.jsonl').read_text().splitlines())}
    if len(profiles)!=len(rows) or set(profiles)!={r['id'] for r in rows}:
        raise ValueError('This recovery requires every original completed profile')
    records=[]
    for row in rows:
        profile=profiles[row['id']]
        if profile['base']!=row['base']:
            raise ValueError('Profile base changed')
        validate_row(row,profile,sampler,aspect_model)
        status=row['components']['personality_history_receipt']['status']
        record={'id':row['id'],'profile_sha256':digest(profile),'sampled_row_sha256':digest(row),
                'original_status':status}
        if status in ('conditioned_research','unchanged_independent'):
            state=api.from_generation_row(row)
            api.restore(json.loads(json.dumps(state,allow_nan=False)),row['base'],row['seed'],
                        fixed_history=history_bundle(row['components']['assignments']))
            record.update(status='recovered',state=state)
        else:
            record.update(status='outside_joint_state_scope',state=None)
        records.append(record)
    for name,expected in hashes.items():
        if sha(run/name)!=expected:
            raise ValueError('Original run changed during recovery')
    output.mkdir(parents=True)
    dest=output/'states.jsonl'
    dest.write_text(''.join(json.dumps(r,ensure_ascii=False,allow_nan=False)+'\n' for r in records))
    receipt={'version':VERSION,'source_run':str(run),'source_artifact_sha256':hashes,
        'recipe':manifest['recipe'],'profiles':len(rows),
        'recovered':sum(r['status']=='recovered' for r in records),
        'outside_scope':sum(r['status']!='recovered' for r in records),
        'original_profiles_unchanged':True,'inference_calls':0,'production_active':False,
        'states_sha256':sha(dest),'recovery_script_sha256':sha(Path(__file__)),
        'state_code_sha256':sha(ROOT/'src/rich_personality_joint_state.py'),
        'scope':'Research sidecar; original generation/export contracts and every biography remain unchanged.'}
    (output/'receipt.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(receipt))


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--run',type=Path,required=True)
    ap.add_argument('--output',type=Path,required=True)
    args=ap.parse_args()
    recover(args.run,args.output)
