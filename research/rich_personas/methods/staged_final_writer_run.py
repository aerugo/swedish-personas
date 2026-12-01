"""Fresh one-call versus four-plus-seven writers on identical frozen lives."""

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
from rich_styleguide import SYSTEM
from rich_writer_interface import normalize_prose, validate_writer_output
from experiments.archive.rich_writer_stages import VERSION, PREVIOUS, system_for, validate_part, combine, next_payload

MODEL = 'nvidia/google/gemma-4-31b-it'
RECIPE = 'rich-swedish-development-0.30'
ARMS = ('control', 'staged')
PLAN = Path(__file__).with_name('STAGED_FINAL_WRITER_PLAN_2026-11-29.md')
CASES = (
    ('artifacts/rich/identity_selection04_recovered', 'f56209a4faa10d770ae897142d89fc48'),
    ('artifacts/rich/history29_pilot3', 'ea11e2534dd45235052221161652bfbb'),
    ('artifacts/rich/history29_pilot3', 'eb4ea6baecefaabc944263ea55381df0'),
)


def read(path):
    return json.loads(Path(path).read_text())


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def messages(system, payload):
    return [{'role': 'system', 'content': system}, {'role': 'user', 'content': payload_text(payload)}]


def prepare(out, key):
    client = GroundedClient(MODEL, key_file=key)
    cases, budgets = [], []
    for relative, ident in CASES:
        source = ROOT / relative
        profile = next(p for p in map(json.loads, (source / 'profiles.jsonl').read_text().splitlines()) if p['id'] == ident)
        final = read(source / 'stages' / ident / 'prose.json')
        number = final['validation_attempts'][-1]['attempt']
        path = source / 'stages' / ident / ('prose.attempt%d.json' % number)
        request = read(path)['receipt']['request']
        assert request['model'] == MODEL and request['messages'][0]['content'] == SYSTEM
        payload = json.loads(request['messages'][1]['content'])
        assert payload_text(payload) == request['messages'][1]['content'] and PREVIOUS not in payload
        assert len(next(a['value'] for a in profile['selected_components'] if a['id'] == 'personality_bfas_aspects')) == 10
        cases.append({'id': ident, 'source_profile': profile, 'source_run': relative,
            'source_receipt': str(path.relative_to(ROOT)), 'source_receipt_sha256': sha(path), 'payload': payload})
        for stage, system, allowance in [('prose', SYSTEM, 8192), ('attributes', system_for('attributes'), 4096)]:
            budget = audit_request_budget(client, messages(system, payload), .7, allowance)
            assert budget['dispatch_allowed'] and not budget['messages_truncated'] and not budget['output_allowance_reduced']
            budgets.append({'id': ident, 'stage': stage, 'budget': budget})
    code = archive_source_hashes(source_code_hashes())
    extra = {str(p.relative_to(ROOT)): sha(p) for p in
        (Path(__file__), PLAN, ROOT / 'tests/experimental/test_rich_writer_stages.py')}
    systems = {'prose': SYSTEM, 'attributes': system_for('attributes'), 'portraits': system_for('portraits')}
    manifest = {'version': VERSION, 'stage_recipe': RECIPE, 'model': MODEL, 'n': 3, 'arms': list(ARMS),
        'planned_responses': 9, 'max_attempts': 1, 'temperature': .7,
        'max_tokens': {'control': 8192, 'attributes': 4096, 'portraits': 4096},
        'code_sha256': code, 'extra_sha256': extra, 'cases_sha256': digest(cases),
        'systems': systems, 'system_sha256': {k: hashlib.sha256(v.encode()).hexdigest() for k, v in systems.items()},
        'scope': 'Familiar fixed-person development comparison; new final-writing stages only. No production acceptance or activation.'}
    for name, value in [('manifest.json', manifest), ('cases.json', cases), ('budget_preflight.json', budgets)]:
        write_fixed_json(out / name, value)
    for relative, expected in {**code, **extra}.items():
        target = out / 'code_snapshot' / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        raw = (ROOT / relative).read_bytes()
        assert hashlib.sha256(raw).hexdigest() == expected
        if target.exists():
            assert target.read_bytes() == raw
        else:
            target.write_bytes(raw)
    print(json.dumps({'people': len(cases), 'planned_responses': 9,
        'minimum_initial_headroom': min(b['budget']['estimated_headroom'] for b in budgets),
        'second_stage_preflight': 'Actual first response is included before dispatch; no truncation or lowered allowance.'}))


def frozen(out):
    manifest, cases = read(out / 'manifest.json'), read(out / 'cases.json')
    assert digest(cases) == manifest['cases_sha256']
    for relative, expected in {**manifest['code_sha256'], **manifest['extra_sha256']}.items():
        assert sha(ROOT / relative) == expected == sha(out / 'code_snapshot' / relative), relative
    assert manifest['systems'] == {'prose': SYSTEM, 'attributes': system_for('attributes'), 'portraits': system_for('portraits')}
    for c in cases:
        assert sha(ROOT / c['source_receipt']) == c['source_receipt_sha256']
        original = read(ROOT / c['source_receipt'])['receipt']['request']['messages']
        assert original == messages(SYSTEM, c['payload'])
    return manifest, cases


def one(out, arm, case, key):
    run, ident = out / 'arms' / arm, case['id']
    failure = run / 'failures' / (ident + '.json')
    if failure.exists():
        return read(failure)
    try:
        runner = StageRunner(run, GroundedClient(MODEL, key_file=key), recipe=RECIPE)
        if arm == 'control':
            raw = runner.run(ident, 'prose', SYSTEM, case['payload'], validate_writer_output,
                temperature=.7, max_tokens=8192, max_attempts=1)
        else:
            first = runner.run(ident, 'attributes', system_for('attributes'), case['payload'],
                lambda value: validate_part(value, 'attributes'), temperature=.7, max_tokens=4096,
                max_attempts=1, validation_policy=VERSION + ':attributes')
            print(json.dumps({'id': ident, 'arm': arm, 'stage': 'attributes', 'status': 'complete'}), flush=True)
            payload = next_payload(case['payload'], first)
            assert {k: v for k, v in payload.items() if k != PREVIOUS} == case['payload']
            second = runner.run(ident, 'portraits', system_for('portraits'), payload,
                lambda value: validate_part(value, 'portraits'), temperature=.7, max_tokens=4096,
                max_attempts=1, validation_policy=VERSION + ':portraits')
            raw = combine(first, second)
        write_fixed_json(run / 'assembled' / (ident + '.json'), raw)
        profile = copy.deepcopy(case['source_profile'])
        for key_name in ('review', 'life_audit', 'writer_contract', 'generation_contract'):
            profile.pop(key_name, None)
        profile.update(normalize_prose(raw), recipe=VERSION, experiment_arm=arm,
            assessment_status='unreviewed', population_certified=False,
            export_scope='research_final_stages_not_production_compatible',
            writing_lineage={'source_profile_sha256': digest(case['source_profile']),
                'source_run': case['source_run'], 'facts_or_selection_changed': False,
                'stages': ['prose'] if arm == 'control' else ['attributes', 'portraits'],
                'assembly_edits_text': False})
        write_fixed_json(run / 'profiles' / (ident + '.json'), profile)
        return {'id': ident, 'arm': arm, 'status': 'complete'}
    except Exception as error:
        result = {'id': ident, 'arm': arm, 'status': 'terminal_failure', 'type': type(error).__name__, 'error': str(error)}
        write_fixed_json(failure, result)
        return result


def summarize(out):
    manifest, cases = frozen(out)
    total = {'responses': 0, 'prompt_tokens': 0, 'completion_tokens': 0, 'total_tokens': 0}
    result = {'arms': {}, 'usage': total, 'second_stage_headroom': {}}
    for arm in ARMS:
        run = out / 'arms' / arm
        profiles, failures = [], []
        usage = {k: 0 for k in total}
        for c in cases:
            ident = c['id']
            path, failed = run / 'profiles' / (ident + '.json'), run / 'failures' / (ident + '.json')
            folder = run / 'stages' / ident
            if failed.exists():
                failures.append(read(failed))
            stages = ['prose'] if arm == 'control' else ['attributes', 'portraits']
            for stage in stages:
                attempts = list(folder.glob(stage + '.attempt*.json'))
                assert len(attempts) <= 1
                if not attempts:
                    continue
                assert attempts[0].name == stage + '.attempt1.json'
                envelope = read(attempts[0])
                assert not envelope.get('reused_from')
                StageRunner.validate_saved_attempt(folder, ident, stage, 1, envelope, require=True)
                payload = c['payload'] if stage != 'portraits' else next_payload(c['payload'], read(folder / 'attributes.json')['result'])
                request = envelope['receipt']['request']
                assert request['messages'] == messages(manifest['systems'][stage], payload)
                assert request['temperature'] == .7 and request['max_tokens'] == (8192 if stage == 'prose' else 4096)
                usage['responses'] += 1
                for k in ('prompt_tokens', 'completion_tokens', 'total_tokens'):
                    usage[k] += envelope['receipt']['usage'][k]
                if stage == 'portraits':
                    result['second_stage_headroom'][ident] = read(folder / 'portraits.budget1.json')['budget']['estimated_headroom']
            if path.exists():
                assert not failed.exists()
                raw = read(folder / 'prose.json')['result'] if arm == 'control' else combine(
                    read(folder / 'attributes.json')['result'], read(folder / 'portraits.json')['result'])
                assert raw == read(run / 'assembled' / (ident + '.json'))
                p = read(path)
                for k, v in normalize_prose(raw).items():
                    assert p[k] == v
                for k in ('base', 'initial_components', 'selected_components', 'life_record', 'narrative_selection', 'established_work'):
                    assert p[k] == c['source_profile'][k]
                profiles.append(p)
        run.mkdir(parents=True, exist_ok=True)
        (run / 'profiles.jsonl').write_text(''.join(json.dumps(p, ensure_ascii=False) + '\n' for p in profiles))
        write_json(run / 'failures.json', failures)
        result['arms'][arm] = {'complete': len(profiles), 'failures': failures, 'usage': usage,
            'words': {p['id']: sum(len(t.split()) for t in p['texts'].values()) for p in profiles}}
        for k in total:
            total[k] += usage[k]
    write_json(out / 'summary.json', result)
    return result


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--run', type=Path, required=True)
    ap.add_argument('--infer', action='store_true')
    ap.add_argument('--verify', action='store_true')
    ap.add_argument('--key-file', default='/Users/hugi/Desktop/inference-key.txt')
    args = ap.parse_args()
    if args.verify:
        print(json.dumps(summarize(args.run))); return
    if not args.infer:
        prepare(args.run, args.key_file); return
    _, cases = frozen(args.run)
    with ThreadPoolExecutor(max_workers=2) as pool:
        jobs = [pool.submit(one, args.run, arm, c, args.key_file) for c in cases for arm in ARMS]
        for job in as_completed(jobs):
            print(json.dumps(job.result()), flush=True)
    print(json.dumps(summarize(args.run)), flush=True)


if __name__ == '__main__':
    main()
