"""Create and verify an actual sample-only CLI run. Never overwrite a prior audit."""
import hashlib
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT/'src'))
import rich_pipeline as rp
from rich_migration_integration import KEY, REGISTRY_KEY, IDS, reconstruct, validate_row, carry_to_profile
from rich_run_inputs import validate_source_inputs, validate_request_inputs


def main():
    output = ROOT/'artifacts/rich/migration_generator_integration_v1'
    if output.exists():
        raise ValueError('Refusing to overwrite the prior integration audit')
    output.mkdir(parents=True)
    run = output/'run'
    command = [sys.executable, str(ROOT/'src/rich_generate.py'), '--output', str(run),
        '--size','32','--seed','2026113004','--religious-practice','--persist-joint-state',
        '--migration-scenario','reference','--sample-only','--writer-style','swedish-guide-v1',
        '--life-material','concrete-notes','--transport-attempts','1']
    result = subprocess.run(command, cwd=ROOT, capture_output=True, text=True)
    rp.write_json(output/'command.json', {'argv':command,'returncode':result.returncode,
        'stdout':result.stdout,'stderr':result.stderr,'inference_requests':0})
    result.check_returncode()
    read = lambda name: json.loads((run/(name+'.json')).read_text())
    manifest, registry, rows = read('manifest'), read('registry'), read('sampled')
    validate_source_inputs(run, manifest, registry)
    validate_request_inputs(run, manifest)
    for name, expected in manifest['source_code_hashes'].items():
        assert hashlib.sha256((run/'code_snapshot'/name).read_bytes()).hexdigest() == expected
    assert manifest['sample_sha256'] == rp.digest(rows)
    assert manifest['registry_sha256'] == rp.digest(registry)
    sampler = reconstruct(run, manifest, registry)
    baseline, prior_registry = rp.sample_rich(32, 2026113004,
        recipe=rp.RELIGIOUS_PRACTICE_RECIPE, persist_joint_state=True)
    rp.write_json(output/'baseline_sampled.json', baseline)
    rp.write_json(output/'baseline_registry.json', prior_registry)
    comparisons = []
    for row, old in zip(rows, baseline):
        profile = {'initial_components': row['components']['assignments'],
                   'selected_components': row['components']['assignments']}
        carry_to_profile(row, profile)
        validate_row(row, profile, sampler)
        assert row['registry_sha256'] == rp.digest(registry)
        assert row['base'] == old['base']
        assert row['personality_joint_state'] == old['personality_joint_state']
        a = {item['id']:item for item in row['components']['assignments']}
        b = {item['id']:item for item in old['components']['assignments']}
        assert set(a) == set(b)
        assert {k:v for k,v in a.items() if k not in IDS} == {k:v for k,v in b.items() if k not in IDS}
        assert {k:v for k,v in row['components'].items() if k != 'assignments'} == {
            k:v for k,v in old['components'].items() if k != 'assignments'}
        if 'foreign_birth_country' in a:
            for key in ('value','draw','distribution'):
                assert a['foreign_birth_country'][key] == b['foreign_birth_country'][key]
        comparisons.append({'id':row['id'],'index':row['index'],'name':row['base']['name'],
            'status':row[KEY]['status'],'changed_assignments':[k for k in a if a[k] != b[k]],
            'changed_values':[k for k in a if a[k]['value'] != b[k]['value']],
            'country':a.get('foreign_birth_country',{}).get('value'),
            'history_before':b.get('migration_residence_history',{}).get('value'),
            'history_after':a.get('migration_residence_history',{}).get('value'),
            'fit_sha256':row[KEY]['fit_sha256']})
    rp.write_json(output/'comparisons.json', comparisons)
    snapshot = output/'audit_code.py'
    snapshot.write_bytes(Path(__file__).read_bytes())
    checks = {'status':'passed','scope':'source, sample, lineage and unrelated-draw invariance',
        'prose_generated':False,'inference_requests':0,'population_accepted':False,
        'n':len(rows),'foreign_born':sum(r[KEY]['status']=='sampled' for r in rows),
        'fitted_strata':len(registry[REGISTRY_KEY]['fits']),
        'histories_changed':sum(bool(c['changed_values']) for c in comparisons),
        'unrelated_component_or_personality_changes':0,
        'code_files_verified':len(manifest['source_code_hashes']),
        'source_files_verified':len(manifest['source_input_hashes']),
        'sha256':{str(p.relative_to(output)):hashlib.sha256(p.read_bytes()).hexdigest()
            for p in [run/'manifest.json',run/'registry.json',run/'sampled.json',
                output/'baseline_sampled.json',output/'baseline_registry.json',
                output/'comparisons.json',output/'command.json',snapshot]}}
    rp.write_json(output/'verification.json', checks)
    print(json.dumps({k:v for k,v in checks.items() if k != 'sha256'}, ensure_ascii=False))


if __name__ == '__main__':
    main()
