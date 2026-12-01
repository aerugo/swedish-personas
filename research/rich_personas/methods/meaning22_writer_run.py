"""Three fixed recipe21 lives, one experimental writer response each.

Preparation and source checks are offline. Only --infer dispatches; received
failures and uncertain dispatches are retained, never resubmitted by this run.
"""
import argparse
import copy
import hashlib
import json
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from types import SimpleNamespace
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'src'))
import rich_export as export
import rich_pipeline as pipeline
import rich_styleguide as styleguide
from inference_client import GroundedClient, NVIDIA_URL, completion_failure
from rich_request_budget import MODEL, audit_request_budget
from rich_request_representation import payload_text
from rich_run_inputs import freeze_request_inputs, request_policy
from rich_writer_interface import normalize_prose, validate_writer_output

VERSION = 'meaning22-fixed-life-writer-0.1'
SOURCE = ROOT / 'artifacts/rich/gemma_relationship21_check'
SOURCE_RECIPE = 'rich-swedish-development-0.21'
STYLE = 'experimental-meaning22-writer'
MAX_TOKENS, TEMPERATURE = 8192, 0.7
IDS = ('26632110bb019f1f78cb8f63cbd218f3', '6def08c10a9353711fd04ba74a761e5e',
       '9155bca38a801fbe2650717a65b0be49')


def require(value, message):
    if not value:
        raise ValueError(message)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path):
    return json.loads(Path(path).read_text())


def prompt_for(path):
    provenance = read(Path(path).with_suffix('.provenance.json'))
    require(provenance['baseline_prompt_sha256'] == styleguide.PROMPT_SHA256,
            'Prompt replacement does not use original v1')
    old, new = provenance['old'], provenance['new']
    require(styleguide.SYSTEM.count(old) == 1 and old != new, 'Prompt replacement is not a unique changed span')
    expected = styleguide.SYSTEM.replace(old, new)
    prompt = Path(path).read_text().strip()
    require(prompt == expected and hashlib.sha256(prompt.encode()).hexdigest() == provenance['candidate_prompt_sha256'],
            'Prompt differs from the declared two-sentence replacement in original v1')
    return prompt


def copy_fixed(source, destination):
    source, destination = Path(source), Path(destination)
    if destination.exists():
        require(destination.read_bytes() == source.read_bytes(), 'Frozen file differs: ' + str(destination))
    else:
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(source.read_bytes())


def source_cases(source):
    bundle = export.load_run(source)
    manifest, profiles = bundle['manifest'], bundle['profiles']
    require(manifest['recipe'] == SOURCE_RECIPE and pipeline.RECIPE == SOURCE_RECIPE,
            'This experiment requires the fixed recipe21 source and implementation')
    require(tuple(p['id'] for p in profiles) == IDS and manifest['n'] == 3,
            'All three predeclared source people are required in order')
    require(manifest['writer_style'] == styleguide.STYLE and manifest['model'] == MODEL,
            'Source must use the original v1 Gemma writer')
    cases = []
    for row, profile in zip(bundle['sampled'], profiles):
        folder = Path(source) / 'stages' / profile['id']
        final = read(folder / 'prose.json')
        number = final['validation_attempts'][-1]['attempt']
        receipt = read(folder / f'prose.attempt{number}.json')['receipt']
        request = receipt['request']
        expected = styleguide.build_payload(profile['base'], profile['selected_components'], profile['life_record'],
            profile['narrative_selection']['anchors'], profile['narrative_selection']['passages'],
            established_work=profile['established_work'], entrypoint=profile['entrypoint_plan'],
            precise=True, scope_clarifications=True, relationship_context=profile['relationship_context'])
        require(request == {'model': MODEL, 'messages': [
            {'role': 'system', 'content': styleguide.SYSTEM}, {'role': 'user', 'content': payload_text(expected)}],
            'temperature': TEMPERATURE, 'max_tokens': MAX_TOKENS, 'stream': False},
            'Current full projection/settings differ from source request: ' + profile['id'])
        cases.append({'id': profile['id'], 'base': copy.deepcopy(profile['base']), 'row': copy.deepcopy(row),
            'source_profile': copy.deepcopy(profile), 'source_request': copy.deepcopy(request),
            'payload': expected, 'source_prose_attempt': number,
            'source_prompt_tokens': receipt['usage']['prompt_tokens']})
    return bundle, cases


def candidate_request(case, prompt):
    request = copy.deepcopy(case['source_request'])
    request['messages'][0]['content'] = prompt
    return request


def prepare(output, prompt_file, plan_file, source=SOURCE):
    output, source, prompt_file, plan_file = map(lambda p: Path(p).resolve(),
                                               (output, source, prompt_file, plan_file))
    require(not output.exists() or not any(output.iterdir()), 'Prepare a new empty experiment directory')
    require(output != source and source not in output.parents, 'Experiment must be separate from its source')
    prompt = prompt_for(prompt_file)
    require(plan_file.is_file(), 'Freeze a predeclared plan before preparation')
    bundle, cases = source_cases(source)
    pipeline.source_code_hashes.cache_clear()
    code = pipeline.source_code_hashes()
    require(code == bundle['manifest']['source_code_hashes'], 'Current implementation differs from frozen recipe21')
    budgets = []
    client = SimpleNamespace(model=MODEL, url=NVIDIA_URL, reasoning_effort=None, enable_thinking=None)
    for case in cases:
        request = candidate_request(case, prompt)
        budget = audit_request_budget(client, request['messages'], TEMPERATURE, MAX_TOKENS)
        require(budget['dispatch_allowed'], 'Candidate exceeds the unchanged context budget: ' + case['id'])
        budgets.append({'id':case['id'], **budget})
    output.mkdir(parents=True, exist_ok=True)
    source_hashes = {}
    for name in ('manifest.json', 'sampled.json', 'registry.json', 'profiles.jsonl', 'failures.json', 'summary.json', 'protocol.json'):
        source_hashes[name] = sha(source / name)
    for folder in ('stages', 'profiles'):
        for path in sorted((source / folder).rglob('*')):
            if path.is_file():
                source_hashes[str(path.relative_to(source))] = sha(path)
    for name in source_hashes:
        copy_fixed(source / name, output / 'source_snapshot' / name)
    for name in code:
        copy_fixed(ROOT / name, output / 'code_snapshot' / name)
    for path, name in ((prompt_file, 'prompt.txt'), (plan_file, 'plan.md'), (Path(__file__), 'runner.py')):
        copy_fixed(path, output / 'experiment_inputs' / name)
    copy_fixed(prompt_file.with_suffix('.provenance.json'), output/'experiment_inputs/prompt.provenance.json')
    policy = request_policy(MODEL)
    freeze_request_inputs(output, policy)
    cfg = {**bundle['manifest']['writer_contract'], 'style':STYLE, 'version':VERSION,
           'prompt_sha256':hashlib.sha256(prompt.encode()).hexdigest()}
    manifest = {'recipe':VERSION, 'production_recipe':SOURCE_RECIPE, 'stage_scope':'writer_only',
        'cohort_role':'development', 'population_certified':False, 'export_scope':'Experimental writer-only; not a production export.',
        'model':MODEL, 'n':3, 'planned_new_responses':3, 'ids':list(IDS), 'max_workers':2,
        'max_tokens':MAX_TOKENS, 'temperature':TEMPERATURE, 'max_attempts':1,
        'writer_style':STYLE, 'writer_contract':cfg, 'source_generation_contract':bundle['manifest']['generation_contract'],
        'baseline_run':str(source), 'source_run':str(source), 'baseline_label':'Exact historical v1 outputs; no fresh control inference',
        'source_input_hashes':source_hashes, 'source_code_hashes':code, 'request_policy':policy,
        'prompt_file':str(prompt_file), 'prompt_file_sha256':sha(prompt_file),
        'prompt_provenance_sha256':sha(prompt_file.with_suffix('.provenance.json')),
        'plan_file':str(plan_file), 'plan_file_sha256':sha(plan_file), 'runner_sha256':sha(__file__),
        'cases_sha256':pipeline.digest(cases), 'context_budgets':budgets,
        'policy':'Only the declared two-sentence system-prompt span changes. All source/life/work/plans and user-message bytes remain fixed. One writer response per person; no life/classifier/work/judge/format-repair calls. Failures and unknown dispatches stay visible.',
        'limitations':['Historical baseline, not a fresh randomized control.',
                      'Three selected development cases; no population or prose-quality acceptance inferred.']}
    pipeline.write_fixed_json(output/'cases.json', cases)
    pipeline.write_fixed_json(output/'manifest.json', manifest)
    write_outputs(output, manifest, cases, {}, {})
    return manifest


def frozen_inputs(output):
    output = Path(output).resolve()
    manifest, cases = read(output/'manifest.json'), read(output/'cases.json')
    require(manifest['recipe'] == VERSION and manifest['production_recipe'] == pipeline.RECIPE == SOURCE_RECIPE,
            'Experiment or production recipe changed')
    require(manifest['n'] == 3 and manifest['ids'] == list(IDS) and tuple(c['id'] for c in cases) == IDS
            and manifest['planned_new_responses'] == 3 and manifest['max_attempts'] == 1
            and manifest['max_tokens'] == MAX_TOKENS and manifest['temperature'] == TEMPERATURE,
            'Declared cohort or settings changed')
    require(sha(__file__) == manifest['runner_sha256'] == sha(output/'experiment_inputs/runner.py'), 'Runner changed')
    for key, filename in (('prompt_file','prompt.txt'),('plan_file','plan.md')):
        require(sha(manifest[key]) == manifest[key+'_sha256'] == sha(output/'experiment_inputs'/filename),
                'Frozen prompt/plan changed')
    require(sha(Path(manifest['prompt_file']).with_suffix('.provenance.json')) == manifest['prompt_provenance_sha256']
            == sha(output/'experiment_inputs/prompt.provenance.json'), 'Prompt provenance changed')
    prompt = prompt_for(output/'experiment_inputs/prompt.txt')
    require(hashlib.sha256(prompt.encode()).hexdigest() == manifest['writer_contract']['prompt_sha256'], 'Prompt contract changed')
    require(pipeline.digest(cases) == manifest['cases_sha256'], 'Frozen cases changed')
    for name, expected in manifest['source_input_hashes'].items():
        require(sha(Path(manifest['baseline_run'])/name) == expected == sha(output/'source_snapshot'/name),
                'Frozen source changed: '+name)
    for name, expected in manifest['source_code_hashes'].items():
        require(sha(ROOT/name) == expected == sha(output/'code_snapshot'/name), 'Frozen implementation changed: '+name)
    # Reuse the configured estimator's existing asset identity, not a new gate.
    require(manifest['request_policy'] == request_policy(MODEL), 'Context estimator changed')
    for name, expected in manifest['request_policy']['context_gate']['source_hashes'].items():
        require(sha(ROOT/name) == expected == sha(output/'request_budget_inputs'/name), 'Frozen tokenizer asset changed')
    _, actual_cases = source_cases(Path(manifest['baseline_run']))
    require(pipeline.digest(cases) == pipeline.digest(actual_cases), 'Source projection or fixed cases changed')
    return manifest, cases, prompt


def verify_receipt(output, case, manifest, prompt):
    folder = Path(output)/'stages'/case['id']
    envelope, final = read(folder/'prose.attempt1.json'), read(folder/'prose.json')
    receipt = envelope['receipt']
    require('reused_from' not in envelope and receipt['request'] == candidate_request(case,prompt), 'Writer request differs or was reused')
    require(not completion_failure(receipt) and receipt['response']['choices'][0]['finish_reason'] == 'stop', 'Incomplete writer response')
    pipeline.StageRunner.validate_saved_attempt(folder, case['id'], 'prose', 1, envelope, require=True)
    signature = {'recipe':SOURCE_RECIPE, 'model':MODEL, 'system':prompt, 'payload':case['payload'],
                 'temperature':TEMPERATURE, 'max_tokens':MAX_TOKENS, 'max_attempts':1,
                 'request_representation':manifest['request_policy']['json_representation'],
                 'code_sha256':pipeline.digest(manifest['source_code_hashes'])}
    raw = pipeline.parse_json(receipt['text'])
    require(not validate_writer_output(raw) and final['result'] == raw
            and final['validation_attempts'] == [{'attempt':1,'errors':[]}]
            and final['input_sha256'] == envelope['input_sha256'] == pipeline.digest(signature), 'Writer result/signature mismatch')
    return raw


def profile_for(case, raw, output, manifest):
    profile = {**copy.deepcopy(case['source_profile']), **normalize_prose(raw),
        'recipe':VERSION, 'writer_style':STYLE, 'writer_contract':copy.deepcopy(manifest['writer_contract']),
        'generation_contract':{**copy.deepcopy(manifest['source_generation_contract']), 'writer_style':STYLE,
                              'writer_contract':copy.deepcopy(manifest['writer_contract']), 'experimental_writer_only':True},
        'stage_scope':'writer_only', 'assessment_status':'unreviewed', 'population_certified':False,
        'export_scope':manifest['export_scope'], 'stage_lineage':{'upstream':manifest['baseline_run'],
            'source_profile_sha256':pipeline.digest(case['source_profile']), 'writer':str(Path(output).resolve())}}
    return profile


def write_outputs(output, manifest, cases, completed, failures):
    output = Path(output)
    ordered = [completed[c['id']] for c in cases if c['id'] in completed]
    (output/'profiles.jsonl').write_text(''.join(json.dumps(p,ensure_ascii=False)+'\n' for p in ordered))
    pipeline.write_json(output/'failures.json', [failures[c['id']] for c in cases if c['id'] in failures])
    usage = {'responses':0,'prompt_tokens':0,'completion_tokens':0,'total_tokens':0}
    for path in (output/'stages').glob('*/prose.attempt*.json'):
        receipt = read(path)['receipt']
        usage['responses'] += 1
        for key in ('prompt_tokens','completion_tokens','total_tokens'):
            usage[key] += receipt.get('usage',{}).get(key,0)
    pipeline.write_json(output/'summary.json', {'recipe':VERSION,'expected_n':3,'completed_n':len(ordered),
        'failed_n':len(failures),'pending_ids':[c['id'] for c in cases if c['id'] not in completed and c['id'] not in failures],
        'ids':[p['id'] for p in ordered], 'new_writer_usage':usage,
        'historical_baseline_usage_included':False, 'population_certified':False})


def infer(output, key_file=None, workers=2):
    require(type(workers) is int and 1 <= workers <= 2, 'Use one or two workers')
    output = Path(output).resolve()
    manifest, cases, prompt = frozen_inputs(output)
    completed, failures = {}, {f['id']:f for f in read(output/'failures.json')}
    for case in cases:
        path = output/'profiles'/(case['id']+'.json')
        if path.exists():
            profile = profile_for(case,verify_receipt(output,case,manifest,prompt),output,manifest)
            require(read(path) == profile, 'Existing profile differs from exact receipt')
            completed[case['id']] = profile
    pending = [c for c in cases if c['id'] not in completed and c['id'] not in failures]
    if pending:
        client = GroundedClient(MODEL,key_file=key_file,timeout=240)
        def one(case):
            raw = pipeline.StageRunner(output,client,reuse_run=None).run(case['id'],'prose',prompt,case['payload'],
                validate_writer_output,temperature=TEMPERATURE,max_tokens=MAX_TOKENS,max_attempts=1)
            require(raw == verify_receipt(output,case,manifest,prompt), 'Raw/stored result mismatch')
            profile = profile_for(case,raw,output,manifest)
            pipeline.write_fixed_json(output/'profiles'/(case['id']+'.json'),profile)
            return profile
        with ThreadPoolExecutor(max_workers=workers) as pool:
            tasks = {pool.submit(one,c):c for c in pending}
            for future in as_completed(tasks):
                case = tasks[future]
                try:
                    completed[case['id']] = future.result()
                except Exception as error:
                    failures[case['id']] = {'id':case['id'],'name':case['base']['name'],
                        'error':str(error),'terminal_for_this_experiment':True}
                write_outputs(output,manifest,cases,completed,failures)
    write_outputs(output,manifest,cases,completed,failures)
    return read(output/'summary.json')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',required=True,type=Path)
    parser.add_argument('--source',default=SOURCE,type=Path)
    parser.add_argument('--prompt',type=Path)
    parser.add_argument('--plan',type=Path)
    parser.add_argument('--infer',action='store_true')
    parser.add_argument('--key-file')
    parser.add_argument('--workers',type=int,default=2)
    args = parser.parse_args()
    if args.infer:
        result = infer(args.output,args.key_file,args.workers)
    else:
        require(args.prompt is not None and args.plan is not None,'Preparation requires --prompt and --plan')
        manifest = prepare(args.output,args.prompt,args.plan,args.source)
        result = {'prepared':manifest['n'],'planned_new_responses':3,'inference_calls':0}
    print(json.dumps(result,ensure_ascii=False))
