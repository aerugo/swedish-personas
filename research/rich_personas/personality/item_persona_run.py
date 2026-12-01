"""Frozen eight-call comparison using actual StageRunner and the unchanged Gemma guide."""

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
import random
import tempfile
from concurrent.futures import ThreadPoolExecutor, as_completed

ROOT = Path(__file__).resolve().parents[3]
from experiments.archive import rich_personality_items as tendency
import rich_pipeline as pipeline
from inference_client import GroundedClient
from rich_request_budget import audit_request_budget
from rich_request_representation import payload_text
from rich_run_inputs import freeze_hashes
from rich_styleguide import SYSTEM
from rich_writer_interface import FIELD_NAMES, normalize_prose, validate_writer_output

RUN = ROOT / 'artifacts/rich/gemma_item_tendencies4_v1'
SOURCE = ROOT / 'artifacts/rich/gemma_current30_fresh20_verified'
MODEL = 'nvidia/google/gemma-4-31b-it'
ARMS = ('control', 'tendencies')
PLAN = Path(__file__).with_name('ITEM_PERSONA_PLAN_2026-11-30.md')


def read(path): return json.loads(Path(path).read_text())
def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def client(): return GroundedClient(MODEL, key_file='/Users/hugi/Desktop/inference-key.txt',
                                   timeout=240, enable_thinking=False, max_transport_attempts=1)
def messages(c, arm): return [{'role': 'system', 'content': SYSTEM},
                             {'role': 'user', 'content': payload_text(c['payloads'][arm])}]


def prepare():
    if RUN.exists(): raise ValueError('Refusing to overwrite an existing comparison')
    audit = read(ROOT / 'artifacts/rich/bfas_item_adapter_v1/audit.json')
    assert audit['status'] == 'passed' and audit['source_sha256'] == sha(SOURCE / 'profiles.jsonl')
    for path, h in audit['code_sha256'].items(): assert sha(ROOT / path) == h
    profiles = [json.loads(s) for s in (SOURCE / 'profiles.jsonl').read_text().splitlines()]
    source_hashes = {'profiles.jsonl': sha(SOURCE / 'profiles.jsonl')}
    cases, budgets = [], []
    bundle = tendency.load_bundle()
    for index in (2, 3, 12, 19):
        profile = profiles[index]
        relative = 'stages/' + profile['id'] + '/prose.attempt1.json'
        source_hashes[relative] = sha(SOURCE / relative)
        request = read(SOURCE / relative)['receipt']['request']
        assert request['messages'][0]['content'] == SYSTEM
        payload = json.loads(request['messages'][1]['content'])
        receipt = tendency.sample(profile, 2026113014, bridge=1., bundle=bundle)
        candidate = tendency.writer_payload(payload, receipt)
        assert {k:v for k,v in candidate.items() if k != tendency.KEY} == payload
        c = {'id': profile['id'], 'index': index, 'source_profile': profile,
             'source_request': relative, 'tendency_receipt': receipt,
             'payloads': {'control': payload, 'tendencies': candidate}}
        for arm in ARMS:
            budget = audit_request_budget(client(), messages(c, arm), .7, 8192)
            assert budget['dispatch_allowed'] and not budget['messages_truncated'] and not budget['output_allowance_reduced']
            budgets.append({'id': c['id'], 'arm': arm, 'budget': budget})
            with tempfile.TemporaryDirectory() as folder:
                mock = client(); seen = []
                raw = {'texter': {f: ' '.join(['Teknisk'] * 10) for f in FIELD_NAMES},
                       'kunskaper': ['Teknisk kontroll'], 'intressen': ['Teknisk kontroll']}
                def chat(msgs, **options):
                    seen.append(msgs)
                    return {'text': json.dumps(raw, ensure_ascii=False), 'model': MODEL,
                            'request': {'model': MODEL, 'messages': msgs, **options, 'stream': False,
                                        'chat_template_kwargs': {'enable_thinking': False}},
                            'transport_config': mock.transport_config(), 'http_attempts': 1}
                mock.chat = chat
                answer = pipeline.StageRunner(Path(folder), mock, recipe=pipeline.RECIPE).run(
                    c['id'], 'prose', SYSTEM, c['payloads'][arm], validate_writer_output,
                    temperature=.7, max_tokens=8192, max_attempts=1)
                assert answer == raw and seen == [messages(c, arm)]
        cases.append(c)
    order = [(i, a) for i in range(4) for a in ARMS]; random.Random(2026113015).shuffle(order)
    pipeline.source_code_hashes.cache_clear(); hashes = archive_source_hashes(pipeline.source_code_hashes())
    additional = [Path(__file__), PLAN, ROOT / 'tests/experimental/test_rich_personality_items.py',
                  ROOT / 'artifacts/rich/bfas_item_adapter_v1/audit.json', tendency.DICTIONARY,
                  tendency.MODEL_DIR / 'model_bundle.json']
    additional += [tendency.MODEL_DIR / name for name in bundle['receipt']['files_sha256']]
    hashes = {**hashes, **{str(p.relative_to(ROOT)): sha(p) for p in additional}}
    manifest = {'version': tendency.VERSION, 'model': MODEL, 'temperature': .7, 'max_tokens': 8192,
                'max_http_attempts': 1, 'max_stage_attempts': 1, 'thinking': False, 'max_calls': 8,
                'cases_sha256': pipeline.digest(cases), 'code_and_model_sha256': hashes,
                'source_sha256': source_hashes, 'request_order': order,
                'scope': 'Four familiar adults; writer-only diagnostic; no production adoption'}
    for name, value in [('manifest', manifest), ('cases', cases), ('budget_preflight', budgets)]:
        pipeline.write_fixed_json(RUN / (name + '.json'), value)
    freeze_hashes(ROOT, RUN / 'code_snapshot', hashes)
    freeze_hashes(SOURCE, RUN / 'source_snapshot', source_hashes)
    print(json.dumps({'cases': 4, 'planned_calls': 8, 'offline_dispatches': 8,
                      'minimum_headroom': min(b['budget']['estimated_headroom'] for b in budgets)}))


def frozen():
    manifest, cases = read(RUN / 'manifest.json'), read(RUN / 'cases.json')
    assert pipeline.digest(cases) == manifest['cases_sha256']
    for rel, h in manifest['code_and_model_sha256'].items(): assert sha(ROOT / rel) == sha(RUN / 'code_snapshot' / rel) == h, rel
    for rel, h in manifest['source_sha256'].items(): assert sha(SOURCE / rel) == sha(RUN / 'source_snapshot' / rel) == h, rel
    for c in cases:
        assert c['payloads']['tendencies'] == tendency.writer_payload(c['payloads']['control'], c['tendency_receipt'])
    return manifest, cases


def one(c, arm):
    out = RUN / arm; ident = c['id']; folder = out / 'stages' / ident
    done, fail = out / 'profiles' / (ident + '.json'), out / 'failures' / (ident + '.json')
    if done.exists(): return {'id': ident, 'arm': arm, 'status': 'already_complete'}
    if fail.exists(): return read(fail)
    if list(folder.glob('prose.dispatch*.json')): raise ValueError('Existing dispatch; inspect without redispatch')
    try:
        raw = pipeline.StageRunner(out, client(), recipe=pipeline.RECIPE).run(
            ident, 'prose', SYSTEM, c['payloads'][arm], validate_writer_output,
            temperature=.7, max_tokens=8192, max_attempts=1, validation_policy=tendency.VERSION)
        p = copy.deepcopy(c['source_profile'])
        for key in ('writer_contract', 'generation_contract'): p.pop(key, None)
        p.update(normalize_prose(raw), recipe=tendency.VERSION, experiment_arm=arm,
                 assessment_status='unreviewed', population_certified=False,
                 export_scope='research_only_not_production_export',
                 source_profile_sha256=pipeline.digest(c['source_profile']))
        if arm == 'tendencies': p['personality_item_receipt'] = c['tendency_receipt']
        pipeline.write_fixed_json(done, p)
        return {'id': ident, 'arm': arm, 'status': 'complete'}
    except Exception as exc:
        failed = {'id': ident, 'arm': arm, 'status': 'failed', 'error': str(exc), 'retry': 'none'}
        pipeline.write_fixed_json(fail, failed); return failed


def verify():
    _, cases = frozen(); result = {'arms': {}, 'unknown_provider_outcomes': []}
    for arm in ARMS:
        profiles, failures = [], []
        usage = {k: 0 for k in ('responses', 'dispatches', 'prompt_tokens', 'completion_tokens', 'total_tokens')}
        for c in cases:
            out = RUN / arm; ident = c['id']; folder = out / 'stages' / ident
            done, fail = out / 'profiles' / (ident + '.json'), out / 'failures' / (ident + '.json')
            dispatches = list(folder.glob('prose.dispatch*.json')); attempts = list(folder.glob('prose.attempt*.json'))
            assert len(dispatches) <= 1 and len(attempts) <= 1
            usage['dispatches'] += len(dispatches)
            if dispatches and not attempts: result['unknown_provider_outcomes'].append(str(folder.relative_to(RUN)))
            if fail.exists(): failures.append(read(fail))
            if done.exists():
                p = read(done); profiles.append(p)
                assert not fail.exists()
                raw = read(folder / 'prose.json')['result']
                for k, v in normalize_prose(raw).items(): assert p[k] == v
                for k in ('base', 'initial_components', 'selected_components', 'life_record', 'narrative_selection', 'established_work', 'work_record'):
                    assert p.get(k) == c['source_profile'].get(k)
            for attempt in attempts:
                env = read(attempt); pipeline.StageRunner.validate_saved_attempt(folder, ident, 'prose', 1, env, require=True)
                receipt = env['receipt']; request = receipt['request']
                assert request['messages'] == messages(c, arm) and request['model'] == MODEL
                assert request['max_tokens'] == 8192 and request['temperature'] == .7
                assert receipt['http_attempts'] == 1 and receipt['transport_config']['max_attempts'] == 1
                assert json.loads(receipt['raw_response']) == receipt['response']
                assert receipt['response']['choices'][0]['message']['content'] == receipt['text']
                if done.exists():
                    assert receipt['response']['choices'][0]['finish_reason'] == 'stop'
                    assert pipeline.parse_json(receipt['text']) == raw
                usage['responses'] += 1
                for k in ('prompt_tokens', 'completion_tokens', 'total_tokens'): usage[k] += receipt['usage'][k]
        (RUN / arm / 'profiles.jsonl').write_text(''.join(json.dumps(p, ensure_ascii=False) + '\n' for p in profiles))
        result['arms'][arm] = {'complete': len(profiles), 'failures': failures, 'usage': usage}
    pipeline.write_json(RUN / 'verification.json', result)
    print(json.dumps(result))


def main():
    parser = argparse.ArgumentParser(); parser.add_argument('action', choices=('prepare', 'run', 'verify'))
    args = parser.parse_args()
    if args.action == 'prepare': prepare()
    elif args.action == 'verify': verify()
    else:
        manifest, cases = frozen()
        with ThreadPoolExecutor(max_workers=2) as pool:
            jobs = [pool.submit(one, cases[i], a) for i, a in manifest['request_order']]
            for job in as_completed(jobs): print(json.dumps(job.result()), flush=True)
        verify()


if __name__ == '__main__': main()
