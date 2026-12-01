"""Controlled prose-first diagnostic with exact-span field assembly."""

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
from experiments.archive.rich_prose_assembly import (VERSION, COMPOSER_SYSTEM, ALLOCATOR_SYSTEM,
    COMPOSE_TOKENS, ALLOCATE_TOKENS, validate_composition, allocation_payload,
    allocation_errors, assemble)

BASE = ROOT / 'artifacts/rich/history29_pilot3'
MODEL = 'nvidia/google/gemma-4-31b-it'
RECIPE = 'rich-swedish-development-0.29'
PLAN = Path(__file__).with_name('PROSE_ASSEMBLY_PLAN_2026-11-29.md')
ARMS = ('control', 'assembled')


def read(path): return json.loads(path.read_text())
def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()


def prepare(out):
    if out.exists(): raise ValueError('Preserve prior execution; use a new folder')
    cases, budgets = [], []
    client = GroundedClient(MODEL, key_file='/Users/hugi/Desktop/inference-key.txt')
    for line in (BASE / 'profiles.jsonl').read_text().splitlines():
        profile = json.loads(line); ident = profile['id']
        stage = read(BASE / 'stages' / ident / 'prose.json')
        attempt = stage['validation_attempts'][-1]['attempt']
        receipt = BASE / 'stages' / ident / ('prose.attempt' + str(attempt) + '.json')
        request = read(receipt)['receipt']['request']
        assert request['messages'][0]['content'] == WRITER
        payload = json.loads(request['messages'][1]['content'])
        cases.append({'id': ident, 'source_profile': profile, 'payload': payload,
                      'source_receipt_sha256': sha(receipt)})
        for name, system in [('control', WRITER), ('composition', COMPOSER_SYSTEM)]:
            budget = audit_request_budget(client, [{'role': 'system', 'content': system},
                {'role': 'user', 'content': payload_text(payload)}], .7, COMPOSE_TOKENS)
            assert budget['dispatch_allowed'], (ident, name)
            budgets.append({'id': ident, 'stage': name, 'budget': budget})
    code = dict(archive_source_hashes(source_code_hashes()))
    for path in (Path(__file__), PLAN, ROOT / 'tests/experimental/test_rich_prose_assembly.py'):
        code[str(path.relative_to(ROOT))] = sha(path)
    manifest = {'version': VERSION, 'source_run': str(BASE), 'model': MODEL,
        'stage_recipe': RECIPE, 'code_hashes': code, 'cases_sha256': digest(cases),
        'max_attempts': 1, 'response_ceiling': 9, 'compose_max_tokens': COMPOSE_TOKENS,
        'allocate_max_tokens': ALLOCATE_TOKENS,
        'prompt_hashes': {k: hashlib.sha256(v.encode()).hexdigest() for k, v in
            [('control', WRITER), ('composition', COMPOSER_SYSTEM), ('allocation', ALLOCATOR_SYSTEM)]},
        'scope': 'Author-assessed development comparison; no population or release acceptance'}
    write_fixed_json(out / 'manifest.json', manifest)
    write_fixed_json(out / 'cases.json', cases)
    write_fixed_json(out / 'preflight.json', budgets)
    for path, expected in code.items():
        dest = out / 'code_snapshot' / path
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes((ROOT / path).read_bytes())
        assert sha(dest) == expected
    print(json.dumps({'prepared': len(cases), 'minimum_context_headroom': min(b['budget']['estimated_headroom'] for b in budgets)}))


def verify(out):
    m, cases = read(out / 'manifest.json'), read(out / 'cases.json')
    assert digest(cases) == m['cases_sha256']
    for path, expected in m['code_hashes'].items():
        assert sha(ROOT / path) == expected == sha(out / 'code_snapshot' / path)
    return m, cases


def save_profile(out, arm, case, fields, receipt=None):
    profile = copy.deepcopy(case['source_profile'])
    for key in ('review', 'life_audit', 'writer_contract', 'generation_contract'):
        profile.pop(key, None)
    profile.update(fields, recipe=VERSION, experiment_arm=arm,
        assessment_status='unreviewed', population_certified=False,
        export_scope='research_only_not_production_compatible',
        composition_lineage={'source_profile_sha256': digest(case['source_profile']),
                             'source_payload_sha256': digest(case['payload']), 'assembly': receipt})
    write_fixed_json(out / 'arms' / arm / 'profiles' / (case['id'] + '.json'), profile)


def one(out, case, key):
    ident = case['id']; client = GroundedClient(MODEL, key_file=key, timeout=240)
    try:
        raw = StageRunner(out / 'arms/control', client, recipe=RECIPE).run(ident, 'prose',
            WRITER, case['payload'], validate_writer_output, temperature=.7,
            max_tokens=COMPOSE_TOKENS, max_attempts=1)
        save_profile(out, 'control', case, normalize_prose(raw))
    except Exception as error:
        write_fixed_json(out / 'arms/control/failures' / (ident + '.json'),
            {'id': ident, 'stage': 'prose', 'error': str(error), 'type': type(error).__name__})
    stage = 'composition'
    try:
        runner = StageRunner(out / 'arms/assembled', client, recipe=RECIPE)
        composition = runner.run(ident, 'composition', COMPOSER_SYSTEM, case['payload'],
            validate_composition, temperature=.7, max_tokens=COMPOSE_TOKENS, max_attempts=1)
        stage = 'allocation'
        allocation = runner.run(ident, 'allocation', ALLOCATOR_SYSTEM, allocation_payload(composition),
            lambda x: allocation_errors(composition, x, require_coverage=False),
            temperature=0, max_tokens=ALLOCATE_TOKENS, max_attempts=1)
        stage = 'coverage'
        result = assemble(composition, allocation)
        write_fixed_json(out / 'assemblies' / (ident + '.json'), result)
        save_profile(out, 'assembled', case, result['profile_fields'], result['receipt'])
    except Exception as error:
        write_fixed_json(out / 'arms/assembled/failures' / (ident + '.json'),
            {'id': ident, 'stage': stage, 'error': str(error), 'type': type(error).__name__})
    return {'id': ident, 'control_complete': (out / 'arms/control/profiles' / (ident + '.json')).exists(),
            'assembled_complete': (out / 'arms/assembled/profiles' / (ident + '.json')).exists()}


def summarize(out):
    _, cases = verify(out)
    result = {'usage': {'responses': 0, 'prompt_tokens': 0, 'completion_tokens': 0, 'total_tokens': 0}, 'arms': {}}
    for arm in ARMS:
        root = out / 'arms' / arm
        profiles = [read(root / 'profiles' / (c['id'] + '.json')) for c in cases if (root / 'profiles' / (c['id'] + '.json')).exists()]
        failures = [read(p) for p in sorted((root / 'failures').glob('*.json'))]
        (root / 'profiles.jsonl').write_text(''.join(json.dumps(p, ensure_ascii=False) + '\n' for p in profiles))
        write_json(root / 'failures.json', failures)
        result['arms'][arm] = {'complete': len(profiles), 'failures': failures,
            'words': {p['id']: sum(len(t.split()) for t in p['texts'].values()) for p in profiles}}
    for path in out.glob('arms/*/stages/*/*.attempt*.json'):
        assert path.name.endswith('.attempt1.json')
        usage = read(path)['receipt']['usage']; result['usage']['responses'] += 1
        for k in ('prompt_tokens', 'completion_tokens', 'total_tokens'): result['usage'][k] += usage[k]
    assert result['usage']['responses'] <= 9
    write_json(out / 'summary.json', result)
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--infer', action='store_true')
    parser.add_argument('--verify', action='store_true')
    parser.add_argument('--key-file', type=Path)
    args = parser.parse_args()
    if args.verify: print(json.dumps(summarize(args.output))); return
    if not args.infer: prepare(args.output); return
    if not args.key_file: parser.error('--infer requires --key-file')
    _, cases = verify(args.output)
    with ThreadPoolExecutor(max_workers=3) as pool:
        jobs = [pool.submit(one, args.output, c, args.key_file) for c in cases]
        for job in as_completed(jobs): print(json.dumps(job.result()), flush=True)
    print(json.dumps(summarize(args.output)), flush=True)


if __name__ == '__main__': main()
