"""Paired action/notes life generation using guarded real pipeline stages."""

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

ROOT = Path(__file__).resolve().parents[3]
from experiments.archive import rich_action_material as action
from experiments.archive import rich_life_account as material
import rich_material_references as refs
import rich_pipeline as pipeline
import rich_styleguide as guide
from inference_client import GroundedClient
from rich_material import choose_entrypoint
from experiments.archive.rich_personality_context import context, LIFE_APPENDIX
from rich_relationships import validate_interpretation
from rich_request_budget import audit_request_budget
from rich_request_representation import payload_text
from rich_run_inputs import freeze_hashes
from rich_writer_interface import normalize_prose

SOURCE = ROOT / 'artifacts/rich/material_models_pair3_v2'
PLAN = Path(__file__).with_name('ACTION_MATERIAL_PLAN_2026-11-29.md')
ARMS = ('notes', 'actions')
MODEL = 'nvidia/google/gemma-4-31b-it'
LIFE_RECIPE = 'rich-swedish-development-0.24'
WRITER_RECIPE = 'rich-swedish-development-0.28'
VERSION = 'paired-action-material-0.1'


def read(path): return json.loads(Path(path).read_text())
def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def client(key=None): return GroundedClient(MODEL, key_file=key or '/Users/hugi/Desktop/inference-key.txt', timeout=240)
def messages(case, arm):
    return [{'role': 'system', 'content': case['systems'][arm]},
            {'role': 'user', 'content': payload_text(case['payloads'][arm])}]


def converted(raw, case, arm):
    notes, receipt = action.adapt(raw, case['reference_catalog'], action=arm == 'actions')
    life = material.assemble_life(case['fixed_core'], notes, 'notes')
    return notes, receipt, life


def validator(case, arm):
    def check(raw):
        p = case['source_profile']
        errors = action.validate(raw, case['row'], p['selected_components'], case['fixed_core'],
                                 p['established_work'], case['reference_catalog'], action=arm == 'actions')
        if not errors:
            errors += validate_interpretation(converted(raw, case, arm)[2], p['relationship_context'])
        return errors
    return check


def prepare(out):
    if out.exists() and any(out.iterdir()): raise ValueError('Use a new empty output folder')
    old_cases = read(SOURCE / 'cases.json')
    assert pipeline.digest(old_cases) == read(SOURCE / 'manifest.json')['cases_sha256']
    cases, budgets = [], []
    for old in old_cases:
        p, core = old['source_profile'], old['fixed_core']
        assert not p['relationship_context']['applicable']
        catalog = refs.catalog(old['row']['base'], p['selected_components'], core, p['established_work'])
        payload = copy.deepcopy(old['payload'])
        del payload['temperament_tolkning']
        scores = next(a['value'] for a in p['selected_components'] if a['id'] == 'personality_bfas_aspects')
        payload['personlighet_aspekter'] = context(scores)
        payload['reference_catalog'] = refs.prompt_catalog(catalog)
        systems = {'notes': material.life_system('notes', references=True) + '\n\n' + LIFE_APPENDIX,
                   'actions': action.system() + '\n\n' + LIFE_APPENDIX}
        payloads = {}
        for arm in ARMS:
            payloads[arm] = copy.deepcopy(payload)
            payloads[arm]['material_contract'] = {'version': action.VERSION if arm == 'actions' else material.VERSION,
                                                'output_key': 'material' if arm == 'actions' else 'details'}
        assert {k:v for k,v in payloads['notes'].items() if k != 'material_contract'} == {
            k:v for k,v in payloads['actions'].items() if k != 'material_contract'}
        c = {'id': old['id'], 'row': old['row'], 'source_profile': p, 'fixed_core': core,
             'systems': systems, 'payloads': payloads, 'reference_catalog': catalog}
        for arm in ARMS:
            # Real dispatcher/adapter exercise, no HTTP call or credential read.
            raw = {'details': copy.deepcopy(p['life_record']['details']), 'major_attribute_additions': []}
            if arm == 'actions':
                raw = {'material': [{**{k:v for k,v in d.items() if k in {
                    'id','text','anchor_ids','origin','significance','entrypoint_candidate'}}, 'kind':'note'}
                    for d in raw['details']], 'major_attribute_additions': []}
            mock = client(); calls = []
            def fake_chat(request_messages, **settings):
                calls.append(request_messages)
                return {'text': json.dumps(raw, ensure_ascii=False), 'model': MODEL,
                        'request': {'model': MODEL, 'messages': request_messages, **settings, 'stream': False}}
            mock.chat = fake_chat
            with tempfile.TemporaryDirectory(prefix='action-material-preflight-') as folder:
                result = pipeline.StageRunner(folder, mock, recipe=LIFE_RECIPE).run(c['id'], 'life',
                    systems[arm], payloads[arm], validator(c, arm), temperature=.7, max_tokens=8192,
                    max_attempts=1, validation_policy=VERSION + '/' + arm)
                assert result == raw and calls == [messages(c, arm)]
                converted(result, c, arm)
            budget = audit_request_budget(client(), messages(c, arm), .7, 8192)
            assert budget and budget['dispatch_allowed']
            budgets.append({'id': c['id'], 'arm': arm, 'budget': budget})
        cases.append(c)
    pipeline.source_code_hashes.cache_clear()
    code = archive_source_hashes(pipeline.source_code_hashes())
    extra = {str(p.relative_to(ROOT)): sha(p) for p in (Path(__file__), PLAN)}
    sources = {n: sha(SOURCE / n) for n in ('manifest.json', 'cases.json')}
    manifest = {'version': VERSION, 'model': MODEL, 'life_recipe': LIFE_RECIPE, 'writer_recipe': WRITER_RECIPE,
                'source': str(SOURCE), 'code_sha256': code, 'extra_sha256': extra, 'source_sha256': sources,
                'cases_sha256': pipeline.digest(cases), 'max_attempts': 1, 'max_tokens': 8192,
                'temperature': .7, 'response_limit': 12, 'writer_system_sha256': pipeline.digest(guide.SYSTEM),
                'scope': 'Development comparison; complete fixed factual inputs; no accepted production recipe.'}
    pipeline.write_fixed_json(out / 'manifest.json', manifest)
    pipeline.write_fixed_json(out / 'cases.json', cases)
    pipeline.write_fixed_json(out / 'budget_preflight.json', budgets)
    freeze_hashes(ROOT, out / 'code_snapshot', {**code, **extra})
    freeze_hashes(SOURCE, out / 'source_snapshot', sources)
    for arm in ARMS:
        pipeline.write_fixed_json(out / 'arms' / arm / 'manifest.json', {**manifest, 'arm': arm})
    print(json.dumps({'prepared': len(cases), 'response_limit': 12,
        'minimum_headroom': min(b['budget']['estimated_headroom'] for b in budgets),
        'life_prompt_tokens': [{'arm':b['arm'],'id':b['id'],'tokens':b['budget']['estimated_prompt_tokens']} for b in budgets]}))


def frozen(out):
    m, cases = read(out / 'manifest.json'), read(out / 'cases.json')
    pipeline.source_code_hashes.cache_clear()
    assert m['code_sha256'] == archive_source_hashes(pipeline.source_code_hashes())
    assert m['cases_sha256'] == pipeline.digest(cases)
    for rel, expected in {**m['code_sha256'], **m['extra_sha256']}.items():
        assert sha(ROOT / rel) == expected == sha(out / 'code_snapshot' / rel), rel
    for rel, expected in m['source_sha256'].items():
        assert sha(SOURCE / rel) == expected == sha(out / 'source_snapshot' / rel), rel
    return m, cases


def one(out, arm, case, key):
    ident, p = case['id'], case['source_profile']
    run = out / 'arms' / arm; folder = run / 'stages' / ident
    done, failure = run / 'profiles' / (ident + '.json'), run / 'failures' / (ident + '.json')
    if done.exists(): return {'id': ident, 'arm': arm, 'status': 'already_complete'}
    if failure.exists(): return read(failure)
    if list(folder.glob('*.dispatch*.json')): raise RuntimeError('Existing dispatch requires investigation')
    try:
        raw = pipeline.StageRunner(run, client(key), recipe=LIFE_RECIPE).run(ident, 'life',
            case['systems'][arm], case['payloads'][arm], validator(case, arm), temperature=.7,
            max_tokens=8192, max_attempts=1, validation_policy=VERSION + '/' + arm)
        notes, receipt, life = converted(raw, case, arm)
        pipeline.write_fixed_json(folder / 'material_adapter.json', receipt)
        pipeline.write_fixed_json(folder / 'compiled_notes.json', notes)
        pipeline.write_fixed_json(folder / 'life_record.json', life)
        opening = choose_entrypoint(life, ident, 0)
        prose = pipeline.write_person_prose(case['row'], p['selected_components'], life, run, client(key),
            narrative_seed=0, writer_style='swedish-guide-v1', anchors=p['narrative_selection']['anchors'],
            established_work=p['established_work'], entrypoint=opening, precise=True,
            relationship_context=True, recipe=WRITER_RECIPE, writer_max_attempts=1)
        profile = copy.deepcopy(p)
        profile.update(prose, recipe=VERSION, life_record=life, entrypoint_plan=opening,
            life_audit=None, life_field_diagnostics=pipeline.life_field_diagnostics(life),
            family_diagnostics=pipeline.family_diagnostics(life,p['base'],p['selected_components'],require_timeline_shape=True),
            experimental_arm=arm, assessment_status='development_reading_pending', population_certified=False,
            generation_contract=None, export_scope='research_only_not_production_compatible',
            material_lineage={'source': str(SOURCE), 'new_stages':['life','prose'],
                              'adapter_sha256':pipeline.digest(receipt),'fixed_core_sha256':pipeline.digest(case['fixed_core']),
                              'old_notes_and_prose_sent':False})
        pipeline.write_fixed_json(done, profile)
        return {'id': ident, 'arm': arm, 'status': 'complete'}
    except Exception as exc:
        result = {'id': ident, 'arm': arm, 'status': 'failed', 'error': str(exc),
                  'policy': 'Preserved without retry or replacement'}
        pipeline.write_fixed_json(failure, result)
        return result


def summarize(out):
    _, cases = frozen(out)
    summary = {'arms': {}, 'attempts': [], 'unknown_dispatches': [],
               'usage': {'responses':0,'prompt_tokens':0,'completion_tokens':0,'total_tokens':0}}
    for arm in ARMS:
        run = out / 'arms' / arm; profiles, failures = [], []
        for case in cases:
            ident = case['id']; folder = run / 'stages' / ident
            path, failed = run / 'profiles' / (ident + '.json'), run / 'failures' / (ident + '.json')
            if path.exists():
                p = read(path); profiles.append(p)
                assert p['base'] == case['source_profile']['base']
                assert p['selected_components'] == case['source_profile']['selected_components']
                assert p['personality_joint_receipt'] == case['source_profile']['personality_joint_receipt']
                raw = read(folder / 'life.json')['result']; notes, receipt, life = converted(raw, case, arm)
                assert life == p['life_record'] == read(folder / 'life_record.json')
                assert receipt == read(folder / 'material_adapter.json')
                assert notes == read(folder / 'compiled_notes.json')
                assert normalize_prose(read(folder / 'prose.json')['result']) == {
                    k:p[k] for k in ('texts','skills_and_expertise_list','hobbies_and_interests_list')}
            if failed.exists(): failures.append(read(failed))
            for path in folder.glob('*.attempt*.json'):
                stage = path.name.split('.')[0]
                assert stage in ('life','prose') and path.name == stage + '.attempt1.json'
                env = read(path); pipeline.StageRunner.validate_saved_attempt(folder,ident,stage,1,env,require=True)
                rec = env['receipt']; req = rec['request']
                assert req['model'] == MODEL and req['temperature'] == .7 and req['max_tokens'] == 8192
                assert req.get('chat_template_kwargs') is None
                if stage == 'life': assert req['messages'] == messages(case, arm)
                else: assert req['messages'][0]['content'] == guide.SYSTEM
                summary['usage']['responses'] += 1
                for k in ('prompt_tokens','completion_tokens','total_tokens'): summary['usage'][k] += rec['usage'][k]
                summary['attempts'].append({'id':ident,'arm':arm,'stage':stage,'sha256':sha(path),
                    'usage':rec['usage'],'finish_reason':rec['response']['choices'][0]['finish_reason'],
                    'elapsed_seconds':rec['elapsed_seconds'],'transport_errors':rec['transport_errors']})
            for path in folder.glob('*.dispatch*.json'):
                if not path.with_name(path.name.replace('.dispatch','.attempt')).exists():
                    summary['unknown_dispatches'].append(str(path.relative_to(out)))
        (run / 'profiles.jsonl').write_text(''.join(json.dumps(p,ensure_ascii=False)+'\n' for p in profiles))
        pipeline.write_json(run / 'failures.json', failures)
        summary['arms'][arm] = {'complete':len(profiles),'failures':failures}
    assert summary['usage']['responses'] <= 12
    pipeline.write_json(out / 'summary.json', summary)
    return {k:v for k,v in summary.items() if k != 'attempts'}


def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True)
    p.add_argument('--infer',action='store_true');p.add_argument('--verify',action='store_true');p.add_argument('--key-file')
    a=p.parse_args()
    if a.verify: print(json.dumps(summarize(a.output)));return
    if not a.infer: prepare(a.output);return
    if not a.key_file:p.error('--infer requires --key-file')
    _, cases = frozen(a.output)
    with ThreadPoolExecutor(max_workers=2) as pool:
        jobs=[pool.submit(one,a.output,arm,c,a.key_file) for i,c in enumerate(cases)
              for arm in (ARMS if i % 2 == 0 else ARMS[::-1])]
        for job in as_completed(jobs):print(json.dumps(job.result()),flush=True)
    print(json.dumps(summarize(a.output)),flush=True)


if __name__ == '__main__': main()
