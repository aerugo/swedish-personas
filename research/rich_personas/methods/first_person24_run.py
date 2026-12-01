"""Paired fictional-note voice diagnostic using production stages and writer.

No production default changes. Prepare offline, then explicitly --infer. Each
stage gets one attempt. A stopped/unknown case is never automatically rerun.
"""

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
from experiments.archive import rich_life_account as material
import rich_pipeline as pipeline
import rich_styleguide as guide
from inference_client import GroundedClient, NVIDIA_URL
from rich_material import choose_entrypoint
from rich_request_budget import MODEL, audit_request_budget
from rich_request_representation import payload_text
from rich_run_inputs import freeze_hashes, freeze_request_inputs, request_policy, validate_request_inputs
from rich_writer_interface import normalize_prose

VERSION = 'first-person-notes-diagnostic-0.1'
ARMS = ('control', 'first_person')
IDS = ('21c78862c1d8bf838c457b0274d1fabd', '8703e22d2e6c4ef69b183fade8b86531',
       'b5956590587abf676f77511f23a8441a')
SOURCE = ROOT / 'artifacts/rich/gemma_family23_check'
PLAN = Path(__file__).with_name('FIRST_PERSON24_PLAN_2026-11-29.md')
VOICE = ('Skriv texten i details i jagform, som den fiktiva personens egna minnen och '
         'iakttagelser. Detta är påhittat livsunderlag, inte verkliga intervjusvar '
         'eller empirisk självrapport; metadata och ursprung behåller samma betydelse.')


def read(path):
    return json.loads(Path(path).read_text())


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def prompts():
    original = material.life_system('notes')
    # Both arms receive exactly the same operational anchor clarification.
    common = original.replace('base:-id', 'base: följt av en faktisk nyckel, exempelvis base:background eller base:kommun')
    return {'control': common, 'first_person': common + '\n\n' + VOICE}


def cases_from_source():
    rows = {p['id']: p for p in read(SOURCE / 'sampled.json')}
    cases = []
    for ident in IDS:
        profile = read(SOURCE / 'profiles' / (ident + '.json'))
        core = {k: copy.deepcopy(profile['life_record'][k]) for k in material.CORE_KEYS}
        payload = material.life_payload(rows[ident], profile['selected_components'],
            profile['narrative_selection']['anchors'], core, profile.get('established_work'))
        cases.append({'id': ident, 'row': rows[ident], 'source_profile': profile,
                      'fixed_core': core, 'life_payload': payload})
    return cases


def arm_manifest(manifest, arm):
    return {**manifest, 'arm': arm, 'writer_style': guide.STYLE,
            'writer_contract': guide.contract(integrated=True),
            'life_material_mode': 'concrete-notes', 'prelife_work': True}


def prepare(output):
    if output.exists() and any(output.iterdir()):
        raise ValueError('Prepare a new empty directory')
    cases = cases_from_source()
    pipeline.source_code_hashes.cache_clear()
    code = archive_source_hashes(pipeline.source_code_hashes())
    assert code == read(SOURCE / 'manifest.json')['source_code_hashes']
    policy = request_policy(MODEL)
    source_files = ['manifest.json', 'registry.json', 'sampled.json'] + [f'profiles/{i}.json' for i in IDS]
    sources = {name: sha(SOURCE / name) for name in source_files}
    manifest = {'recipe': VERSION, 'production_recipe': pipeline.RECIPE, 'arms': list(ARMS),
        'model': MODEL, 'endpoint': NVIDIA_URL, 'n': len(IDS), 'ids': list(IDS),
        'planned_responses': 12, 'max_workers': 2, 'temperature': 0.7, 'max_tokens': 8192,
        'max_attempts': 1, 'source_run': str(SOURCE), 'source_input_hashes': sources,
        'source_code_hashes': code, 'runner_sha256': sha(__file__), 'plan_sha256': sha(PLAN),
        'cases_sha256': pipeline.digest(cases), 'prompts_sha256': pipeline.digest(prompts()),
        'writer_prompt_sha256': guide.PROMPT_SHA256, 'request_policy': policy,
        'stage_scope': 'fresh_life_material_and_writer', 'population_certified': False,
        'export_scope': 'Paired diagnostic only; not canonical production export.',
        'scope': 'Same core, sampled facts and work; only note voice differs. All new responses count, including failures. No prior prose or detail drafts enter either model request.'}
    output.mkdir(parents=True)
    pipeline.write_fixed_json(output / 'manifest.json', manifest)
    pipeline.write_fixed_json(output / 'cases.json', cases)
    pipeline.write_fixed_json(output / 'prompts.json', prompts())
    for name in source_files:
        p = output / 'source_snapshot' / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes((SOURCE / name).read_bytes())
    for p, name in ((Path(__file__), 'runner.py'), (PLAN, 'plan.md')):
        (output / name).write_bytes(p.read_bytes())
    freeze_hashes(ROOT, output / 'code_snapshot', code)
    budget_client = type('Config', (), dict(model=MODEL, url=NVIDIA_URL,
        reasoning_effort=None, enable_thinking=None))()
    budgets = []
    for arm in ARMS:
        run = output / 'arms' / arm
        pipeline.write_fixed_json(run / 'manifest.json', arm_manifest(manifest, arm))
        freeze_request_inputs(run, policy)
        for c in cases:
            messages = [{'role': 'system', 'content': prompts()[arm]},
                        {'role': 'user', 'content': payload_text(c['life_payload'])}]
            budget = audit_request_budget(budget_client, messages, 0.7, 8192)
            assert budget['dispatch_allowed'], c['id']
            budgets.append({'arm': arm, 'id': c['id'], **budget})
    pipeline.write_fixed_json(output / 'offline_budgets.json', budgets)
    return {'prepared_people': len(cases), 'planned_responses': 12, 'inference_calls': 0}


def frozen(output):
    m, cases = read(output / 'manifest.json'), read(output / 'cases.json')
    pipeline.source_code_hashes.cache_clear()
    assert m['source_code_hashes'] == archive_source_hashes(pipeline.source_code_hashes())
    assert m['runner_sha256'] == sha(__file__) == sha(output / 'runner.py')
    assert m['plan_sha256'] == sha(PLAN) == sha(output / 'plan.md')
    assert m['cases_sha256'] == pipeline.digest(cases)
    assert m['prompts_sha256'] == pipeline.digest(prompts()) == pipeline.digest(read(output / 'prompts.json'))
    for name, h in m['source_input_hashes'].items():
        assert sha(SOURCE / name) == h == sha(output / 'source_snapshot' / name)
    for name, h in m['source_code_hashes'].items():
        assert sha(output / 'code_snapshot' / name) == h
    assert [c['id'] for c in cases] == list(IDS)
    assert m['request_policy'] == request_policy(MODEL)
    for arm in ARMS:
        run = output / 'arms' / arm
        assert read(run / 'manifest.json') == arm_manifest(m, arm)
        validate_request_inputs(run, arm_manifest(m, arm))
        for case in cases:
            path = run / 'profiles' / (case['id'] + '.json')
            if path.exists():
                verify_profile(run, arm, case, read(path))
    return m, cases


def verify_profile(run, arm, case, profile):
    """Verify received stages before treating any saved completion as reusable."""
    folder = run / 'stages' / case['id']
    for stage in ('life', 'prose'):
        envelope = read(folder / (stage + '.attempt1.json'))
        pipeline.StageRunner.validate_saved_attempt(folder, case['id'], stage, 1, envelope, require=True)
        receipt = envelope['receipt']
        assert receipt['model'] == MODEL and receipt['endpoint'] == NVIDIA_URL
        assert receipt['response']['choices'][0]['finish_reason'] == 'stop'
        assert receipt['request']['max_tokens'] == 8192 and receipt['request']['temperature'] == 0.7
        accepted = read(folder / (stage + '.json'))
        assert accepted['result'] == pipeline.parse_json(receipt['text'])
        assert accepted['validation_attempts'] == [{'attempt': 1, 'errors': []}]
        messages = receipt['request']['messages']
        if stage == 'life':
            assert messages == [{'role': 'system', 'content': prompts()[arm]},
                {'role': 'user', 'content': payload_text(case['life_payload'])}]
            assert profile['life_record'] == material.assemble_life(case['fixed_core'], accepted['result'], 'notes')
        else:
            assert messages[0]['content'] == guide.SYSTEM
            normalized = normalize_prose(accepted['result'])
            assert all(profile[k] == v for k, v in normalized.items())
    assert profile['base'] == case['row']['base']
    assert profile['selected_components'] == case['source_profile']['selected_components']


def one(output, arm, case, client):
    run, ident = output / 'arms' / arm, case['id']
    folder = run / 'stages' / ident
    completed, failed = run / 'profiles' / (ident + '.json'), run / 'failures' / (ident + '.json')
    if completed.exists():
        return {'arm': arm, 'id': ident, 'status': 'already_complete'}
    if failed.exists():
        return {'arm': arm, 'id': ident, 'status': 'preserved_failure'}
    # A missing final file after any dispatch requires explicit investigation.
    if folder.exists() and list(folder.glob('*.dispatch*.json')):
        state = ('interrupted_after_accepted_life' if (folder / 'life.json').exists()
                 else 'interrupted_dispatch_requires_receipt_investigation')
        failure = {'arm': arm, 'id': ident, 'error': state,
                   'policy': 'Interrupted case preserved; no automatic redispatch or assumption of missing usage.'}
        pipeline.write_fixed_json(failed, failure)
        return {**failure, 'status': 'failed'}
    p = case['source_profile']
    try:
        def validate(raw):
            return material.validate_result(raw, case['row'], p['selected_components'],
                case['fixed_core'], 'notes', p.get('established_work'))
        raw = pipeline.StageRunner(run, client).run(ident, 'life', prompts()[arm], case['life_payload'],
            validate, temperature=0.7, max_tokens=8192, max_attempts=1)
        life = material.assemble_life(case['fixed_core'], raw, 'notes')
        assert {k: life[k] for k in material.CORE_KEYS if k != 'major_attributes'} == {
            k: case['fixed_core'][k] for k in material.CORE_KEYS if k != 'major_attributes'}
        pipeline.write_fixed_json(folder / 'life_record.json', life)
        entrypoint = choose_entrypoint(life, ident, 0)
        prose = pipeline.write_person_prose(case['row'], p['selected_components'], life, run, client,
            anchors=p['narrative_selection']['anchors'], established_work=p.get('established_work'),
            entrypoint=entrypoint, precise=True, writer_max_attempts=1)
        profile = copy.deepcopy(p)
        profile.update(prose)
        profile.update(recipe=VERSION, life_record=life, entrypoint_plan=entrypoint,
            assessment_status='development_reading_pending', population_certified=False,
            experimental_arm=arm, historical_upstream_context=True,
            life_field_diagnostics=pipeline.life_field_diagnostics(life),
            family_diagnostics=pipeline.family_diagnostics(life, p['base'], p['selected_components'],
                require_timeline_shape=True))
        verify_profile(run, arm, case, profile)
        pipeline.write_fixed_json(completed, profile)
        return {'arm': arm, 'id': ident, 'status': 'complete'}
    except Exception as exc:
        failure = {'arm': arm, 'id': ident, 'error': str(exc), 'policy': 'Retained; no retry or replacement.'}
        pipeline.write_fixed_json(failed, failure)
        return {**failure, 'status': 'failed'}


def summarize(output):
    result = {'arms': {}, 'usage': {'responses': 0, 'prompt_tokens': 0, 'completion_tokens': 0, 'total_tokens': 0},
              'unknown_dispatches': [], 'usage_limit': 'Received response totals only; unreceipted dispatches have unknown cost, never assumed zero.'}
    for arm in ARMS:
        run = output / 'arms' / arm
        profiles = [read(run / 'profiles' / (i + '.json')) for i in IDS if (run / 'profiles' / (i + '.json')).exists()]
        failures = [read(p) for p in sorted((run / 'failures').glob('*.json'))]
        (run / 'profiles.jsonl').write_text(''.join(json.dumps(p, ensure_ascii=False) + '\n' for p in profiles))
        pipeline.write_json(run / 'failures.json', failures)
        summary = {**pipeline.cohort_summary(profiles), 'expected_n': 3,
                   'fully_completed_n': len(profiles), 'failures': failures}
        pipeline.write_json(run / 'summary.json', summary)
        result['arms'][arm] = {'complete': len(profiles), 'failed': len(failures)}
        for marker in sorted((run / 'stages').glob('*/*.dispatch*.json')):
            attempt = marker.with_name(marker.name.replace('.dispatch', '.attempt'))
            if not attempt.exists():
                result['unknown_dispatches'].append(str(marker.relative_to(output)))
        for path in sorted((run / 'stages').glob('*/*.attempt*.json')):
            receipt = read(path)['receipt']; result['usage']['responses'] += 1
            for key in ('prompt_tokens', 'completion_tokens', 'total_tokens'):
                result['usage'][key] += receipt.get('usage', {}).get(key, 0)
    pipeline.write_json(output / 'summary.json', result)
    return result


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--output', type=Path, required=True)
    ap.add_argument('--prepare', action='store_true')
    ap.add_argument('--infer', action='store_true')
    ap.add_argument('--key-file', type=Path)
    args = ap.parse_args(); out = args.output.resolve()
    if args.prepare:
        print(json.dumps(prepare(out)))
    elif args.infer:
        _, cases = frozen(out)
        client = GroundedClient(MODEL, key_file=args.key_file, timeout=240)
        with ThreadPoolExecutor(max_workers=2) as pool:
            tasks = [pool.submit(one, out, arm, c, client) for c in cases for arm in ARMS]
            for future in as_completed(tasks):
                print(json.dumps(future.result()), flush=True)
        print(json.dumps(summarize(out)), flush=True)
    else:
        frozen(out)
        print(json.dumps(summarize(out)))


if __name__ == '__main__':
    main()
