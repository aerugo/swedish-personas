"""Frozen paired diagnostic of automatic everyday follow-up answers."""

import sys
from pathlib import Path

# Explicit research entry point; archived modules are outside the current src tree.
sys.path[:0] = [str(Path(__file__).resolve().parents[3]),
                str(Path(__file__).resolve().parents[3] / "src")]
from experiments.archive import archive_source_hashes
import argparse
import copy
import hashlib
import json
from concurrent.futures import ThreadPoolExecutor, as_completed

ROOT = Path(__file__).resolve().parents[3]
from inference_client import GroundedClient
from rich_pipeline import StageRunner, digest, source_code_hashes, write_fixed_json, write_json
from rich_request_budget import audit_request_budget
from rich_request_representation import payload_text
from rich_styleguide import SYSTEM as WRITER
from rich_writer_interface import normalize_prose, validate_writer_output
from experiments.archive.rich_material_questions import VERSION, SYSTEM, MAX_TOKENS, payload_for, validate_answers
from material_enrichment_run import enrich

BASE = ROOT / 'artifacts/rich/history29_pilot3'
MODEL = 'nvidia/google/gemma-4-31b-it'
RECIPE = 'rich-swedish-development-0.29'
PLAN = Path(__file__).with_name('MATERIAL_QUESTIONS_PLAN_2026-11-29.md')
SEED = 2026112999
ARMS = ('control', 'elicited')


def read(path): return json.loads(path.read_text())
def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()


def prepare(out):
    if out.exists():
        raise ValueError('Use a new output folder to preserve prior runs')
    cases, budgets = [], []
    client = GroundedClient(MODEL, key_file='/Users/hugi/Desktop/inference-key.txt')
    for line in (BASE / 'profiles.jsonl').read_text().splitlines():
        p = json.loads(line)
        stage = read(BASE / 'stages' / p['id'] / 'prose.json')
        attempt = stage['validation_attempts'][-1]['attempt']
        path = BASE / 'stages' / p['id'] / ('prose.attempt' + str(attempt) + '.json')
        request = read(path)['receipt']['request']
        assert request['messages'][0]['content'] == WRITER
        full = json.loads(request['messages'][1]['content'])
        plan, payload = payload_for(p, full, SEED)
        assert plan['questions']
        for name, system, data, tokens in [('material', SYSTEM, payload, MAX_TOKENS), ('control', WRITER, full, 8192)]:
            budget = audit_request_budget(client, [{'role': 'system', 'content': system},
                {'role': 'user', 'content': payload_text(data)}], .7, tokens)
            assert budget['dispatch_allowed'], (name, p['id'])
            budgets.append({'id': p['id'], 'stage': name, 'budget': budget})
        cases.append({'id': p['id'], 'source_profile': p, 'writer_payload': full,
                      'material_plan': plan, 'material_payload': payload,
                      'source_writer_receipt_sha256': sha(path)})
    sources = archive_source_hashes(source_code_hashes())
    for path in (Path(__file__), PLAN, Path(__file__).with_name('material_enrichment_run.py')):
        sources[str(path.relative_to(ROOT))] = sha(path)
    manifest = {'version': VERSION, 'source_run': str(BASE), 'model': MODEL, 'seed': SEED,
        'stage_recipe': RECIPE, 'writer_max_tokens': 8192, 'material_max_tokens': MAX_TOKENS,
        'temperature': .7, 'max_attempts': 1, 'response_ceiling': 9,
        'code_hashes': sources, 'cases_sha256': digest(cases),
        'writer_system_sha256': hashlib.sha256(WRITER.encode()).hexdigest(),
        'material_system_sha256': hashlib.sha256(SYSTEM.encode()).hexdigest(),
        'scope': 'Previously observed development cases; not representative or production accepted'}
    write_fixed_json(out / 'manifest.json', manifest)
    write_fixed_json(out / 'cases.json', cases)
    write_fixed_json(out / 'preflight.json', budgets)
    for path, value in sources.items():
        dest = out / 'code_snapshot' / path
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes((ROOT / path).read_bytes())
        assert sha(dest) == value
    print(json.dumps({'prepared': len(cases), 'selected': {c['id']: [q['id'] for q in c['material_plan']['questions']] for c in cases},
                      'minimum_control_headroom': min(b['budget']['estimated_headroom'] for b in budgets if b['stage'] == 'control')}))


def verify(out):
    manifest, cases = read(out / 'manifest.json'), read(out / 'cases.json')
    assert manifest['cases_sha256'] == digest(cases)
    for path, expected in manifest['code_hashes'].items():
        assert sha(ROOT / path) == expected == sha(out / 'code_snapshot' / path)
    for c in cases:
        plan, payload = payload_for(c['source_profile'], c['writer_payload'], SEED)
        assert plan == c['material_plan'] and payload == c['material_payload']
    return manifest, cases


def run_case(out, c, key):
    ident = c['id']
    client = GroundedClient(MODEL, key_file=key, timeout=240)
    material_runner = StageRunner(out / 'material', client, recipe=RECIPE)
    candidate = None
    try:
        answers = material_runner.run(ident, 'material_questions', SYSTEM, c['material_payload'],
            lambda raw: validate_answers(raw, c['material_plan']), temperature=.7,
            max_tokens=MAX_TOKENS, max_attempts=1)
        edits = {x['id']: {'text': x['text'], 'reason': 'Gemma fictional answer to a seeded everyday question; semantic compatibility is assessed separately.'}
                 for x in answers['svar']}
        candidate, payload, changes = enrich(c['source_profile'], c['writer_payload'], edits)
        write_fixed_json(out / 'material' / 'compiled' / (ident + '.json'),
                         {'profile': candidate, 'payload': payload, 'changes': changes})
    except Exception as error:
        write_fixed_json(out / 'material' / 'failures' / (ident + '.json'),
                         {'id': ident, 'error': str(error), 'type': type(error).__name__})
    for arm in ARMS:
        run = out / 'arms' / arm
        try:
            if arm == 'elicited' and candidate is None:
                raise ValueError('Material stage failed; no replacement or candidate writer call')
            p = c['source_profile'] if arm == 'control' else candidate
            q = c['writer_payload'] if arm == 'control' else payload
            write_fixed_json(run / 'inputs' / (ident + '.json'), q)
            result = StageRunner(run, client, recipe=RECIPE).run(ident, 'prose', WRITER, q,
                validate_writer_output, temperature=.7, max_tokens=8192, max_attempts=1)
            result_profile = copy.deepcopy(p)
            for k in ('review', 'life_audit', 'writer_contract', 'generation_contract'):
                result_profile.pop(k, None)
            result_profile.update(normalize_prose(result), recipe=VERSION, experiment_arm=arm,
                assessment_status='unreviewed', population_certified=False,
                export_scope='research_only_not_production_compatible',
                material_lineage={'source_run': str(BASE), 'source_profile_sha256': digest(c['source_profile']),
                    'changes': [] if arm == 'control' else changes})
            write_fixed_json(run / 'profiles' / (ident + '.json'), result_profile)
        except Exception as error:
            write_fixed_json(run / 'failures' / (ident + '.json'),
                             {'id': ident, 'arm': arm, 'error': str(error), 'type': type(error).__name__})
    return {'id': ident, 'material_complete': candidate is not None}


def summarize(out):
    _, cases = verify(out)
    result = {'usage': {'responses': 0, 'prompt_tokens': 0, 'completion_tokens': 0, 'total_tokens': 0}, 'arms': {}}
    for arm in ARMS:
        run = out / 'arms' / arm
        profiles = [read(run / 'profiles' / (c['id'] + '.json')) for c in cases if (run / 'profiles' / (c['id'] + '.json')).exists()]
        failures = [read(f) for f in sorted((run / 'failures').glob('*.json'))]
        (run / 'profiles.jsonl').write_text(''.join(json.dumps(p, ensure_ascii=False) + '\n' for p in profiles))
        write_json(run / 'failures.json', failures)
        result['arms'][arm] = {'complete': len(profiles), 'failures': failures,
            'words': {p['id']: sum(len(t.split()) for t in p['texts'].values()) for p in profiles}}
    for path in out.glob('**/stages/*/*.attempt*.json'):
        envelope = read(path)
        assert path.name.endswith('.attempt1.json')
        usage = envelope['receipt']['usage']
        result['usage']['responses'] += 1
        for k in ('prompt_tokens', 'completion_tokens', 'total_tokens'):
            result['usage'][k] += usage[k]
    assert result['usage']['responses'] <= 9
    write_json(out / 'summary.json', result)
    return result


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--output', type=Path, required=True)
    ap.add_argument('--infer', action='store_true')
    ap.add_argument('--verify', action='store_true')
    ap.add_argument('--key-file', type=Path)
    args = ap.parse_args()
    if args.verify:
        print(json.dumps(summarize(args.output))); return
    if not args.infer:
        prepare(args.output); return
    if not args.key_file:
        ap.error('--infer requires --key-file')
    _, cases = verify(args.output)
    with ThreadPoolExecutor(max_workers=3) as pool:
        jobs = [pool.submit(run_case, args.output, c, args.key_file) for c in cases]
        for job in as_completed(jobs):
            print(json.dumps(job.result()), flush=True)
    print(json.dumps(summarize(args.output)), flush=True)


if __name__ == '__main__':
    main()
