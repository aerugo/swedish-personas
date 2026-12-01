"""Writer-only development comparison; no production defaults are changed."""
import argparse
import copy
import hashlib
import json
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'src'))
import rich_pipeline as pipeline
from inference_client import GroundedClient
from rich_request_budget import audit_request_budget
from rich_request_representation import payload_text
from rich_styleguide import SYSTEM
from rich_writer_interface import normalize_prose, validate_writer_output

VERSION = 'direct-foundation-portrait-0.1'
MODEL = 'nvidia/google/gemma-4-31b-it'
RECIPE = 'rich-swedish-development-0.28'
ARMS = ('notes', 'direct')
SOURCE = ROOT / 'artifacts/rich/gemma_action_material_pair3_v1'
PLAN = Path(__file__).with_name('DIRECT_PORTRAIT_PLAN_2026-11-29.md')
IDS = ('013bbc7a712af8a0b98ffdea5c02aa11', '14f7ca61cdb4beae6a3dae1903b4c1b6',
       'ef1fed232ad9ad508452b72d443a7220')


def read(path): return json.loads(Path(path).read_text())
def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def client(key=None): return GroundedClient(MODEL, key_file=key or '/Users/hugi/Desktop/inference-key.txt', timeout=240)


def project(payload):
    """Explicit experimental projection. Reject other contracts or repeat use."""
    required = {'berattelsematerial', 'prioriterade_uppgifter', 'givna_forhallanden',
                'statistiska_ramar', 'writer_interface_version', 'redaktionell_ingang'}
    if set(payload) != required or not isinstance(payload['berattelsematerial'], list) or not payload['berattelsematerial']:
        raise ValueError('Expected an unprojected full archived writer input')
    if any(p.get('detail_ids') for p in payload['prioriterade_uppgifter']):
        raise ValueError('Factual priorities must not leak draft references')
    changed = copy.deepcopy(payload)
    removed = {'berattelsematerial': changed['berattelsematerial'],
               'redaktionell_ingang': changed.pop('redaktionell_ingang')}
    changed['berattelsematerial'] = []
    receipt = {'version': VERSION, 'source_sha256': pipeline.digest(payload),
               'result_sha256': pipeline.digest(changed), 'removed': removed}
    assert restore(changed, receipt) == payload
    return changed, receipt


def restore(payload, receipt):
    if receipt['version'] != VERSION or pipeline.digest(payload) != receipt['result_sha256']:
        raise ValueError('Projection receipt does not match its payload')
    restored = copy.deepcopy(payload)
    restored.update(copy.deepcopy(receipt['removed']))
    if pipeline.digest(restored) != receipt['source_sha256']:
        raise ValueError('Projection receipt does not restore the original')
    return restored


def request(case, arm):
    return [{'role':'system', 'content':SYSTEM},
            {'role':'user', 'content':payload_text(case['payloads'][arm])}]


def freeze(out, hashes, root):
    for rel, expected in hashes.items():
        raw = (root / rel).read_bytes()
        assert hashlib.sha256(raw).hexdigest() == expected
        p = out / rel; p.parent.mkdir(parents=True, exist_ok=True)
        if p.exists(): assert p.read_bytes() == raw
        else: p.write_bytes(raw)


def prepare(out):
    if out.exists() and any(out.iterdir()): raise ValueError('Use an empty new run folder')
    cases, budgets, sources, probes = [], [], {}, []
    for ident in IDS:
        pp = 'arms/notes/profiles/' + ident + '.json'
        ep = 'arms/notes/stages/' + ident + '/prose.attempt1.json'
        rp = 'arms/notes/stages/' + ident + '/prose.json'
        for rel in (pp, ep, rp): sources[rel] = sha(SOURCE / rel)
        p, e, accepted = read(SOURCE / pp), read(SOURCE / ep), read(SOURCE / rp)
        pipeline.StageRunner.validate_saved_attempt(SOURCE / Path(ep).parent, ident, 'prose', 1, e, require=True)
        req = e['receipt']['request']; assert req['model'] == MODEL
        assert req['messages'][0]['content'] == SYSTEM
        assert normalize_prose(accepted['result']) == {k:p[k] for k in (
            'texts', 'skills_and_expertise_list', 'hobbies_and_interests_list')}
        payload = json.loads(req['messages'][1]['content']); before = copy.deepcopy(payload)
        changed, receipt = project(payload)
        assert payload == before and restore(changed, receipt) == payload
        for invalid in (changed, {**payload, 'unexpected':'field'},
                        {**payload, 'prioriterade_uppgifter':[{'detail_ids':['d01']}]}):
            try: project(invalid)
            except ValueError: pass
            else: raise AssertionError('Invalid projection accepted')
        try: restore({**changed, 'givna_forhallanden':{}}, receipt)
        except ValueError: pass
        else: raise AssertionError('Tampered projection accepted')
        case = {'id':ident, 'source_profile':p, 'source_receipt_sha256':sha(SOURCE / ep),
                'payloads':{'notes':payload, 'direct':changed}, 'projection':receipt}
        for arm in ARMS:
            mock = client(); calls = []
            def fake_chat(messages, **settings):
                calls.append(messages)
                return {'text':json.dumps(accepted['result'], ensure_ascii=False), 'model':MODEL,
                        'request':{'model':MODEL, 'messages':messages, **settings, 'stream':False}}
            mock.chat = fake_chat
            with tempfile.TemporaryDirectory(prefix='direct-portrait-preflight-') as folder:
                raw = pipeline.StageRunner(folder, mock, recipe=RECIPE).run(ident, 'prose', SYSTEM,
                    case['payloads'][arm], validate_writer_output, temperature=.7, max_tokens=8192, max_attempts=1)
                assert raw == accepted['result'] and calls == [request(case, arm)]
            budget = audit_request_budget(client(), request(case, arm), .7, 8192)
            assert budget and budget['dispatch_allowed']
            budgets.append({'id':ident, 'arm':arm, 'budget':budget})
            probes.append({'id':ident, 'arm':arm, 'offline_stage':'passed'})
        cases.append(case)
    pipeline.source_code_hashes.cache_clear(); code = pipeline.source_code_hashes()
    extra = {str(p.relative_to(ROOT)):sha(p) for p in (Path(__file__), PLAN)}
    manifest = {'version':VERSION, 'model':MODEL, 'writer_recipe':RECIPE, 'source':str(SOURCE),
        'code_sha256':code, 'extra_sha256':extra, 'source_sha256':sources, 'cases_sha256':pipeline.digest(cases),
        'max_attempts':1, 'max_tokens':8192, 'temperature':.7, 'response_limit':6,
        'writer_system_sha256':hashlib.sha256(SYSTEM.encode()).hexdigest(),
        'scope':'Familiar development cases; research-only format; no life inference or production promotion.'}
    for name, value in [('manifest.json',manifest), ('cases.json',cases),
                        ('budget_preflight.json',budgets), ('offline_probes.json',probes)]:
        pipeline.write_fixed_json(out / name, value)
    freeze(out / 'code_snapshot', {**code, **extra}, ROOT)
    freeze(out / 'source_snapshot', sources, SOURCE)
    for arm in ARMS: pipeline.write_fixed_json(out / 'arms' / arm / 'manifest.json', {**manifest, 'arm':arm})
    print(json.dumps({'prepared':len(cases), 'responses':6, 'offline_stage_probes':len(probes),
        'minimum_headroom':min(b['budget']['estimated_headroom'] for b in budgets)}))


def frozen(out):
    m, cases = read(out / 'manifest.json'), read(out / 'cases.json')
    pipeline.source_code_hashes.cache_clear()
    assert m['code_sha256'] == pipeline.source_code_hashes() and m['cases_sha256'] == pipeline.digest(cases)
    for rel, h in {**m['code_sha256'], **m['extra_sha256']}.items():
        assert sha(ROOT / rel) == h == sha(out / 'code_snapshot' / rel), rel
    for rel, h in m['source_sha256'].items():
        assert sha(SOURCE / rel) == h == sha(out / 'source_snapshot' / rel), rel
    for c in cases:
        projected, receipt = project(c['payloads']['notes'])
        assert projected == c['payloads']['direct'] and receipt == c['projection']
    return m, cases


def one(out, arm, case, key):
    run = out / 'arms' / arm; failed = run / 'failures' / (case['id'] + '.json')
    if failed.exists(): return read(failed)
    try:
        raw = pipeline.StageRunner(run, client(key), recipe=RECIPE).run(case['id'], 'prose', SYSTEM,
            case['payloads'][arm], validate_writer_output, temperature=.7, max_tokens=8192, max_attempts=1)
        old = case['source_profile']
        p = {k:copy.deepcopy(old[k]) for k in ('id','base','initial_components','selected_components',
             'personality_joint_receipt','established_work','relationship_context')}
        p['life_record'] = copy.deepcopy(old['life_record']) if arm == 'notes' else {
            **copy.deepcopy(case['payloads'][arm]['givna_forhallanden']['liv']), 'details':[]}
        p.update(normalize_prose(raw), recipe=VERSION, experiment_arm=arm, writer_style='swedish-guide-v1',
            narrative_selection={'anchors':copy.deepcopy(old['narrative_selection']['anchors']),
                'draft_passages_applied':arm == 'notes', 'draft_entrypoint_applied':arm == 'notes'},
            assessment_status='unreviewed', population_certified=False,
            export_scope='research_only_not_production_compatible',
            material_lineage={'source_profile_sha256':pipeline.digest(old), 'source_run':str(SOURCE),
                'fresh_life_inference':False, 'direct_projection':case['projection'] if arm == 'direct' else None})
        pipeline.write_fixed_json(run / 'profiles' / (case['id'] + '.json'), p)
        return {'id':case['id'], 'arm':arm, 'status':'complete'}
    except Exception as e:
        result = {'id':case['id'], 'arm':arm, 'status':'terminal_failure', 'type':type(e).__name__, 'error':str(e)}
        pipeline.write_fixed_json(failed, result); return result


def summarize(out):
    _, cases = frozen(out)
    summary = {'arms':{}, 'attempts':[], 'unknown_dispatches':[],
               'usage':{'responses':0,'prompt_tokens':0,'completion_tokens':0,'total_tokens':0}}
    for arm in ARMS:
        run = out / 'arms' / arm; profiles, failures = [], []
        for c in cases:
            ident = c['id']; folder = run / 'stages' / ident
            pp = run / 'profiles' / (ident + '.json'); fp = run / 'failures' / (ident + '.json')
            if pp.exists():
                p = read(pp); profiles.append(p)
                for k in ('base','initial_components','selected_components','personality_joint_receipt','established_work'):
                    assert p[k] == c['source_profile'][k], k
                core = {k:v for k,v in p['life_record'].items() if k != 'details'}
                assert core == c['payloads'][arm]['givna_forhallanden']['liv']
                assert p['life_record']['details'] == (c['source_profile']['life_record']['details'] if arm == 'notes' else [])
                assert normalize_prose(read(folder / 'prose.json')['result']) == {k:p[k] for k in (
                    'texts','skills_and_expertise_list','hobbies_and_interests_list')}
            if fp.exists(): failures.append(read(fp))
            for path in folder.glob('*.attempt*.json'):
                assert path.name == 'prose.attempt1.json'
                e = read(path); pipeline.StageRunner.validate_saved_attempt(folder,ident,'prose',1,e,require=True)
                rec = e['receipt']; req = rec['request']; assert not e.get('reused_from')
                assert req['model'] == MODEL and req['messages'] == request(c, arm)
                assert req['temperature'] == .7 and req['max_tokens'] == 8192 and not req.get('chat_template_kwargs')
                summary['usage']['responses'] += 1
                for k in ('prompt_tokens','completion_tokens','total_tokens'): summary['usage'][k] += rec['usage'][k]
                summary['attempts'].append({'id':ident,'arm':arm,'sha256':sha(path),'usage':rec['usage'],
                    'finish_reason':rec['response']['choices'][0]['finish_reason'],
                    'elapsed_seconds':rec['elapsed_seconds'],'transport_errors':rec['transport_errors']})
            for path in folder.glob('*.dispatch*.json'):
                if not path.with_name(path.name.replace('.dispatch','.attempt')).exists():
                    summary['unknown_dispatches'].append(str(path.relative_to(out)))
        (run / 'profiles.jsonl').write_text(''.join(json.dumps(p,ensure_ascii=False)+'\n' for p in profiles))
        pipeline.write_json(run / 'failures.json', failures)
        summary['arms'][arm] = {'complete':len(profiles),'failures':failures,
            'words':{p['id']:sum(len(t.split()) for t in p['texts'].values()) for p in profiles}}
    assert summary['usage']['responses'] <= 6
    pipeline.write_json(out / 'summary.json', summary)
    return {k:v for k,v in summary.items() if k != 'attempts'}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--output',type=Path,required=True)
    ap.add_argument('--infer',action='store_true'); ap.add_argument('--verify',action='store_true')
    ap.add_argument('--key-file',type=Path); a = ap.parse_args()
    if a.verify: print(json.dumps(summarize(a.output))); return
    if not a.infer: prepare(a.output); return
    if not a.key_file: ap.error('--infer requires --key-file')
    _, cases = frozen(a.output)
    with ThreadPoolExecutor(max_workers=2) as pool:
        jobs = [pool.submit(one,a.output,arm,c,a.key_file) for c in cases for arm in ARMS]
        for job in as_completed(jobs): print(json.dumps(job.result()),flush=True)
    print(json.dumps(summarize(a.output)),flush=True)


if __name__ == '__main__': main()
