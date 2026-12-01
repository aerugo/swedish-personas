"""Dependent-name integration: fixed three-person cohort, existing Nemotron route."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'src'))
import rich_pipeline as pipeline
import rich_generate as cli
from inference_client import GroundedClient
from rich_run_inputs import freeze_hashes, validate_source_inputs
from rich_work import load_assets
from rich_recondition_integration import reconstruct

RUN = ROOT / 'artifacts/rich/dependent_names_nemotron3_v2'
PLAN = Path(__file__).with_name('LIVE_RECOVERY_PLAN.md')
MODEL = 'nvidia/nvidia/nemotron-3.5-super-vl'
SEED = 20261130181
BASE_RUNNER = pipeline.StageRunner


def read(path): return json.loads(Path(path).read_text())
def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()



def prepare():
    if RUN.exists(): raise ValueError('Refusing to overwrite an existing trial')
    sys.argv = ['rich_generate', '--output', str(RUN), '--size', '12', '--development-indices', '0,3,9', '--seed', str(SEED),
        '--model', MODEL, '--transport-attempts', '1', '--writer-style', 'swedish-guide-v1',
        '--life-material', 'concrete-notes', '--work-before-life', '--religious-practice',
        '--name-model', 'dependent', '--birth-chronology',
        '--writer-brief', 'budget-canonical', '--reuse-run', str(ROOT / 'artifacts/rich/dependent_names_nemotron3'), '--sample-only']
    cli.main()
    manifest = read(RUN / 'manifest.json')
    manifest['transport_config'] = {'max_attempts': 1, 'timeout_seconds': 600}
    manifest['experimental_runtime'] = {
        'name': 'dependent-names-nemotron-integration-0.1', 'enable_thinking': False,
        'max_stage_attempts': 3, 'output_limits': 'unchanged production limits',
        'default_pipeline_changed': False,
        'wrapper_sha256': sha(__file__), 'plan_sha256': sha(PLAN)}
    pipeline.write_json(RUN / 'manifest.json', manifest)
    extra = {str(Path(__file__).relative_to(ROOT)): sha(__file__),
             str(PLAN.relative_to(ROOT)): sha(PLAN)}
    pipeline.write_json(RUN / 'experiment_code.json', extra)
    freeze_hashes(ROOT, RUN / 'code_snapshot', extra)
    rows = read(RUN / 'sampled.json')
    prior = read(ROOT / 'artifacts/rich/dependent_names_live3_v2/sampled.json')
    assert rows == prior, 'The same exact three records must be retained'
    print(json.dumps({'sampled': [{'id': r['id'], 'name': r['base']['name'],
                                  'age': r['base']['age'], 'occupation': r['base'].get('occupation')}
                                 for r in rows]}, ensure_ascii=False))


def frozen():
    manifest, registry = read(RUN / 'manifest.json'), read(RUN / 'registry.json')
    for relative, expected in {**manifest['source_code_hashes'], **read(RUN / 'experiment_code.json')}.items():
        assert sha(ROOT / relative) == sha(RUN / 'code_snapshot' / relative) == expected, relative
    rows = read(RUN / 'sampled.json')
    assert pipeline.digest(rows) == manifest['sample_sha256']
    assert pipeline.digest(registry) == manifest['registry_sha256']
    validate_source_inputs(RUN, manifest, registry)
    return manifest, registry, rows


def run():
    manifest, registry, rows = frozen()
    assets = load_assets(catalogue_path=RUN / 'prelife_work_inputs/catalogue.parquet',
                         taxonomy_path=RUN / 'prelife_work_inputs/taxonomy.json')
    reconditioning = reconstruct(RUN, manifest, registry)
    client = GroundedClient(MODEL, key_file='/Users/hugi/Desktop/inference-key.txt',
                            enable_thinking=False, timeout=600, max_transport_attempts=1)
    def one(row):
        target = RUN / 'profiles' / (row['id'] + '.json')
        if target.exists(): return read(target)
        result = pipeline.run_person(row, RUN, client, editor=True, narrative_seed=0,
            writer_style='swedish-guide-v1', work_assets=assets, life_material='concrete-notes',
            reuse_run=ROOT / 'artifacts/rich/dependent_names_nemotron3',
            writer_brief='budget-canonical', recipe=pipeline.RELIGIOUS_PRACTICE_RECIPE,
            birth_chronology=True, history_reconditioning=reconditioning)
        result['experiment'] = {'model': MODEL, 'scope': 'three-person development sample',
                                'runtime': manifest['experimental_runtime']}
        pipeline.write_fixed_json(target, result)
        return result
    failures = []
    with ThreadPoolExecutor(max_workers=2) as pool:
        jobs = {pool.submit(one, row): row['id'] for row in rows}
        for job in as_completed(jobs):
            try:
                result = job.result()
                print(json.dumps({'completed': result['base']['name'], 'id': result['id']}, ensure_ascii=False), flush=True)
            except Exception as exc:
                failure = {'id': jobs[job], 'error': str(exc)}; failures.append(failure)
                print(json.dumps({'failed': failure}), flush=True)
    profiles = [read(RUN / 'profiles' / (r['id'] + '.json')) for r in rows
                if (RUN / 'profiles' / (r['id'] + '.json')).exists()]
    (RUN / 'profiles.jsonl').write_text(''.join(json.dumps(p, ensure_ascii=False) + '\n' for p in profiles))
    pipeline.write_json(RUN / 'failures.json', failures)
    pipeline.write_json(RUN / 'summary.json', {**pipeline.cohort_summary(profiles),
        'expected_n': 3, 'fully_completed_n': len(profiles), 'generated_n': len(profiles),
        'all_people_accounted_for': len(profiles) == 3, 'failures': failures})
    if failures: raise SystemExit(1)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(); parser.add_argument('action', choices=('prepare', 'run'))
    args = parser.parse_args()
    prepare() if args.action == 'prepare' else run()
