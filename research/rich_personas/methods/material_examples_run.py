"""Fresh paired worked-example test within the existing life call."""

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
import tempfile
from concurrent.futures import ThreadPoolExecutor, as_completed

import action_material_run as previous
from action_material_run import (ROOT, MODEL, pipeline, guide, GroundedClient,
    choose_entrypoint, audit_request_budget, payload_text, normalize_prose,
    freeze_hashes, converted, validator)
from rich_relationships import build_context
from rich_salience import anchor_selection, passage_selection, prompt_selection
from experiments.archive.rich_material_examples import select, augment, KEY
import build_material_examples as example_source

VERSION = 'worked-life-examples-pair-0.1'
SOURCE = ROOT / 'artifacts/rich/gemma_life_reasoning_pair3'
RUN = ROOT / 'artifacts/rich/gemma_material_examples_pair3'
PLAN = Path(__file__).with_name('MATERIAL_EXAMPLES_PLAN_2026-11-29.md')
LIBRARY = Path(__file__).with_name('source_material_examples_v1.json')
SEED = 20261129103
ARMS = ('direct', 'examples')


def read(p): return json.loads(Path(p).read_text())
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def client(thinking=False, key=None):
    return GroundedClient(MODEL, key_file=key or '/Users/hugi/Desktop/inference-key.txt',
                          timeout=300, enable_thinking=thinking)
def messages(c, arm):
    return [{'role':'system','content':c['systems']['notes']},
            {'role':'user','content':payload_text(c['comparison_payloads'][arm])}]


def writer_messages(c, life, ep):
    p = c['source_profile']
    anchors = c['anchor_plan']
    passages = passage_selection(c['id'], life, anchors, variant_seed=0)
    payload = guide.build_payload(c['row']['base'], p['selected_components'], life,
        anchors, passages, established_work=p['established_work'], entrypoint=ep,
        precise=True, scope_clarifications=True,
        relationship_context=build_context(c['row']['base'], p['selected_components']))
    return [{'role': 'system', 'content': guide.SYSTEM},
            {'role': 'user', 'content': payload_text(payload)}]


def prepare():
    if RUN.exists() and any(RUN.iterdir()): raise ValueError('Use an empty run directory')
    cases = read(SOURCE / 'cases.json')
    assert pipeline.digest(cases) == read(SOURCE / 'manifest.json')['cases_sha256']
    library = read(LIBRARY)
    assert library == example_source.build()
    budgets, checks = [], []
    for c in cases:
        old_anchors = c['source_profile']['narrative_selection']['anchors']
        c['anchor_plan'] = anchor_selection(c['row'], c['source_profile']['selected_components'], variant_seed=0)
        assert c['anchor_plan']['candidates'] == old_anchors['candidates']
        assert c['anchor_plan']['selected'] == old_anchors['selected']
        assert prompt_selection(c['anchor_plan']) == prompt_selection(old_anchors)
        selection = select(library, c['id'], c['source_profile']['base']['age'], SEED)
        c['example_selection'] = selection
        c['example_budget_fallback'] = False
        c['comparison_payloads'] = {'direct': copy.deepcopy(c['payloads']['notes']),
                                   'examples': augment(c['payloads']['notes'], selection)}
        candidate_budget = audit_request_budget(client(False), messages(c, 'examples'), .7, 8192)
        if not candidate_budget['dispatch_allowed'] and len(selection['selected_ids']) == 3:
            selection = select(library, c['id'], c['source_profile']['base']['age'], SEED, maximum=2)
            c['example_selection'] = selection
            c['example_budget_fallback'] = True
            c['comparison_payloads']['examples'] = augment(c['payloads']['notes'], selection)
        assert {k:v for k,v in c['comparison_payloads']['examples'].items() if k != KEY} == c['comparison_payloads']['direct']
        raw = {'details': copy.deepcopy(c['source_profile']['life_record']['details']),
               'major_attribute_additions': []}
        for arm in ARMS:
            mode = False
            b = audit_request_budget(client(mode), messages(c, arm), .7, 8192)
            assert b['dispatch_allowed'] and not b['messages_truncated']
            budgets.append({'id': c['id'], 'arm': arm, 'stage': 'life', 'budget': b})
            mock, captured = client(mode), []
            def fake_chat(msgs, **settings):
                request = {'model': MODEL, 'messages': msgs, **settings, 'stream': False,
                           'chat_template_kwargs': {'enable_thinking': mode}}
                captured.append(request)
                return {'text': json.dumps(raw, ensure_ascii=False), 'model': MODEL,
                        'request': request}
            mock.chat = fake_chat
            with tempfile.TemporaryDirectory(prefix='life-reasoning-preflight-') as folder:
                result = pipeline.StageRunner(folder, mock, recipe=previous.LIFE_RECIPE).run(
                    c['id'], 'life', c['systems']['notes'], c['comparison_payloads'][arm],
                    validator(c, 'notes'), temperature=.7, max_tokens=8192,
                    max_attempts=1, validation_policy=VERSION)
                assert result == raw and len(captured) == 1
                assert captured[0]['messages'] == messages(c, arm)
                assert captured[0]['chat_template_kwargs'] == {'enable_thinking': mode}
                _, _, life = converted(result, c, 'notes')
                ep = choose_entrypoint(life, c['id'], 0)
                wb = audit_request_budget(client(False), writer_messages(c, life, ep), .7, 8192)
                assert wb['dispatch_allowed']
                budgets.append({'id': c['id'], 'arm': arm, 'stage': 'writer_fixture', 'budget': wb})
            checks.append({'id': c['id'], 'arm': arm, 'guarded_offline_dispatch': True,
                           'life_mode': mode, 'writer_mode': client(False).enable_thinking})
    pipeline.source_code_hashes.cache_clear()
    code = archive_source_hashes(pipeline.source_code_hashes())
    extra = {str(p.relative_to(ROOT)): sha(p) for p in (Path(__file__), PLAN, Path(previous.__file__), LIBRARY, Path(example_source.__file__), example_source.SOURCE, example_source.EDITS, ROOT / 'tests/experimental/test_rich_material_examples.py')}
    sources = {n: sha(SOURCE / n) for n in ('cases.json', 'manifest.json')}
    manifest = {'version': VERSION, 'model': MODEL, 'arms': list(ARMS),
                'max_attempts': 1, 'max_tokens': 8192, 'temperature': .7,
                'response_limit': 12, 'writer_enable_thinking': False, 'life_enable_thinking': False,
                'example_seed': SEED, 'library_sha256': pipeline.digest(library),
                'code_sha256': code, 'extra_sha256': extra, 'source_sha256': sources,
                'cases_sha256': pipeline.digest(cases), 'fresh_person_acceptance': False}
    for name, value in [('manifest.json', manifest), ('cases.json', cases),
                        ('budget_preflight.json', budgets), ('offline_preflight.json', checks)]:
        pipeline.write_fixed_json(RUN / name, value)
    freeze_hashes(ROOT, RUN / 'code_snapshot', {**code, **extra})
    freeze_hashes(SOURCE, RUN / 'source_snapshot', sources)
    print(json.dumps({'people': len(cases), 'offline_dispatches': len(checks),
                      'minimum_fixture_headroom': min(b['budget']['estimated_headroom'] for b in budgets)}))


def frozen():
    m, cases = read(RUN / 'manifest.json'), read(RUN / 'cases.json')
    assert pipeline.digest(cases) == m['cases_sha256']
    for rel, expected in {**m['code_sha256'], **m['extra_sha256']}.items():
        assert sha(ROOT / rel) == sha(RUN / 'code_snapshot' / rel) == expected, rel
    for rel, expected in m['source_sha256'].items():
        assert sha(SOURCE / rel) == sha(RUN / 'source_snapshot' / rel) == expected, rel
    library = read(LIBRARY)
    assert library == example_source.build() and pipeline.digest(library) == m['library_sha256']
    for c in cases:
        plan = select(library,c['id'],c['source_profile']['base']['age'],SEED,maximum=c['example_selection']['maximum'])
        assert plan == c['example_selection']
        assert c['comparison_payloads']['direct'] == c['payloads']['notes']
        assert c['comparison_payloads']['examples'] == augment(c['payloads']['notes'],plan)
    return m, cases


def one(c, arm, key):
    run = RUN / 'arms' / arm; ident = c['id']; folder = run / 'stages' / ident
    done, fail = run / 'profiles' / (ident + '.json'), run / 'failures' / (ident + '.json')
    if done.exists(): return {'id': ident, 'arm': arm, 'status': 'already_complete'}
    if fail.exists(): return read(fail)
    if list(folder.glob('*.dispatch*.json')): raise RuntimeError('Investigate existing dispatch before resume')
    p = c['source_profile']
    try:
        raw = pipeline.StageRunner(run, client(False, key), recipe=previous.LIFE_RECIPE).run(
            ident, 'life', c['systems']['notes'], c['comparison_payloads'][arm], validator(c, 'notes'),
            temperature=.7, max_tokens=8192, max_attempts=1, validation_policy=VERSION)
        notes, receipt, life = converted(raw, c, 'notes')
        for name, value in [('compiled_notes.json', notes), ('material_adapter.json', receipt),
                            ('life_record.json', life)]: pipeline.write_fixed_json(folder / name, value)
        ep = choose_entrypoint(life, ident, 0)
        prose = pipeline.write_person_prose(c['row'], p['selected_components'], life, run,
            client(False, key), narrative_seed=0, writer_style='swedish-guide-v1',
            anchors=c['anchor_plan'], established_work=p['established_work'],
            entrypoint=ep, precise=True, relationship_context=True,
            recipe=previous.WRITER_RECIPE, writer_max_attempts=1)
        profile = copy.deepcopy(p)
        for k in ('review', 'life_audit', 'generation_contract'): profile.pop(k, None)
        profile.update(prose, recipe=VERSION, life_record=life, entrypoint_plan=ep,
                       generation_contract=None, experimental_arm=arm,
                       life_field_diagnostics=pipeline.life_field_diagnostics(life),
                       family_diagnostics=pipeline.family_diagnostics(life,p['base'],p['selected_components'],require_timeline_shape=True),
                       assessment_status='unreviewed', population_certified=False,
                       export_scope='research_only_not_production_compatible',
                       material_lineage={'source': str(SOURCE.relative_to(ROOT)),
                           'life_enable_thinking': False,
                           'worked_example_ids': c['example_selection']['selected_ids'] if arm == 'examples' else [], 'writer_enable_thinking': False,
                           'fixed_core_sha256': pipeline.digest(c['fixed_core'])})
        pipeline.write_fixed_json(done, profile)
        return {'id': ident, 'arm': arm, 'status': 'complete'}
    except Exception as exc:
        result = {'id': ident, 'arm': arm, 'status': 'failed', 'error': str(exc),
                  'policy': 'Preserved without retry or replacement'}
        pipeline.write_fixed_json(fail, result)
        return result


def verify():
    _, cases = frozen()
    summary = {'arms': {}, 'unknown_dispatches': [], 'attempts': []}
    for arm in ARMS:
        run = RUN / 'arms' / arm; profiles, failures = [], []
        usage = dict(responses=0, prompt_tokens=0, completion_tokens=0, total_tokens=0, reasoning_tokens=0)
        for c in cases:
            ident = c['id']; folder = run / 'stages' / ident
            path, failed = run / 'profiles' / (ident + '.json'), run / 'failures' / (ident + '.json')
            if failed.exists(): failures.append(read(failed))
            if path.exists():
                assert not failed.exists()
                p = read(path); profiles.append(p)
                notes, receipt, life = converted(read(folder / 'life.json')['result'], c, 'notes')
                assert life == p['life_record'] == read(folder / 'life_record.json')
                assert p['life_field_diagnostics'] == pipeline.life_field_diagnostics(life)
                assert p['family_diagnostics'] == pipeline.family_diagnostics(life,p['base'],p['selected_components'],require_timeline_shape=True)
                assert notes == read(folder / 'compiled_notes.json') and receipt == read(folder / 'material_adapter.json')
                for k in ('base', 'selected_components', 'personality_joint_receipt', 'established_work'):
                    assert p[k] == c['source_profile'][k]
                assert normalize_prose(read(folder / 'prose.json')['result']) == {
                    k: p[k] for k in ('texts', 'skills_and_expertise_list', 'hobbies_and_interests_list')}
            for attempt in folder.glob('*.attempt*.json'):
                stage = attempt.name.split('.')[0]
                assert attempt.name == stage + '.attempt1.json' and stage in ('life', 'prose')
                env = read(attempt)
                pipeline.StageRunner.validate_saved_attempt(folder, ident, stage, 1, env, require=True)
                assert not env.get('reused_from')
                rec = env['receipt']; req = rec['request']; mode = False
                assert req['model'] == MODEL and req['temperature'] == .7 and req['max_tokens'] == 8192
                assert req['chat_template_kwargs'] == {'enable_thinking': mode}
                expected = messages(c, arm) if stage == 'life' else writer_messages(c, read(folder / 'life_record.json'), read(folder / 'narrative_entrypoint.json'))
                assert req['messages'] == expected
                if stage == 'prose': assert KEY not in json.loads(req['messages'][1]['content'])
                reasoning = rec['usage'].get('completion_tokens_details', {}).get('reasoning_tokens')
                assert isinstance(reasoning, int) and (reasoning == 0)
                usage['responses'] += 1; usage['reasoning_tokens'] += reasoning
                for k in ('prompt_tokens', 'completion_tokens', 'total_tokens'): usage[k] += rec['usage'][k]
                summary['attempts'].append({'id': ident, 'arm': arm, 'stage': stage,
                    'usage': rec['usage'], 'finish_reason': rec['response']['choices'][0]['finish_reason'],
                    'elapsed_seconds': rec['elapsed_seconds'], 'transport_errors': rec['transport_errors']})
            for path in folder.glob('*.dispatch*.json'):
                if not path.with_name(path.name.replace('.dispatch', '.attempt')).exists():
                    summary['unknown_dispatches'].append(str(path.relative_to(RUN)))
        run.mkdir(parents=True, exist_ok=True)
        (run / 'profiles.jsonl').write_text(''.join(json.dumps(p, ensure_ascii=False) + '\n' for p in profiles))
        pipeline.write_json(run / 'failures.json', failures)
        summary['arms'][arm] = {'complete': len(profiles), 'failures': failures, 'usage': usage,
            'words': {p['id']: sum(len(t.split()) for t in p['texts'].values()) for p in profiles},
            'life_words': {p['id']: sum(len(d['text'].split()) for d in p['life_record']['details']) for p in profiles}}
    assert sum(s['usage']['responses'] for s in summary['arms'].values()) <= 12
    pipeline.write_json(RUN / 'summary.json', summary)
    return {k: v for k, v in summary.items() if k != 'attempts'}


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--infer', action='store_true'); ap.add_argument('--verify', action='store_true')
    ap.add_argument('--key-file', default='/Users/hugi/Desktop/inference-key.txt'); args = ap.parse_args()
    if args.verify: print(json.dumps(verify()))
    elif args.infer:
        _, cases = frozen()
        with ThreadPoolExecutor(max_workers=2) as pool:
            jobs = [pool.submit(one, c, a, args.key_file) for i, c in enumerate(cases)
                    for a in (ARMS if i % 2 == 0 else ARMS[::-1])]
            for job in as_completed(jobs): print(json.dumps(job.result()), flush=True)
        print(json.dumps(verify()), flush=True)
    else: prepare()
