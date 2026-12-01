"""Two fixed-life writer probes with Gemma's documented thinking prefix.

No sampling or source changes. Preserve the historical v1 requests exactly,
apart from the prefix. No format retries, rewrites or quality-judge calls.
"""
import argparse
import copy
import hashlib
import json
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'src'))
from inference_client import GroundedClient
from rich_pipeline import StageRunner, digest, source_code_hashes, write_fixed_json, write_json
from rich_writer_interface import normalize_prose, validate_writer_output
from writer_demonstration_run import source_cases
from writer_brief_run import copy_fixed, read_json, require, sha

IDS = ('6ae817a8c3c32d8710723db306e19254', 'efb5ebbcacb7983850909e61fd81a7e4')
BASELINE = ROOT / 'artifacts/rich/gemma_notes_work_v1_replay8'
RECIPE = 'gemma-thinking-writer-diagnostic-0.1'
PREFIX = '<|think|>\n'


def prepare(output):
    previous, registry, all_cases, checks, hashes = source_cases(BASELINE)
    cases = [c for c in all_cases if c['id'] in IDS]
    require(tuple(c['id'] for c in cases) == IDS, 'Probe cohort changed')
    from rich_styleguide import SYSTEM
    prompt = PREFIX + SYSTEM
    manifest = {'recipe': RECIPE, 'stage_scope': 'writer_only', 'n': 2,
        'ids': list(IDS), 'model': previous['model'], 'temperature': 0.7, 'max_tokens': 8192,
        'baseline_run': str(BASELINE), 'cases_sha256': digest(cases),
        'prompt_sha256': hashlib.sha256(prompt.encode()).hexdigest(),
        'source_code_hashes': source_code_hashes(), 'runner_sha256': sha(Path(__file__)),
        'helper_sha256': sha(Path(__file__).with_name('writer_demonstration_run.py')),
        'changed_request': 'Only prefix <|think|> followed by newline in the v1 system message; historical model, user bytes, temperature and 8192 allowance retained.',
        'policy': 'Two predeclared development cases, one response each, no format retries. Thinking activation must be checked from response metadata; do not print or render reasoning content.',
        'scope': 'Diagnostic, not a new production mode, accepted export, holdout or population test.',
        'sources': ['https://github.com/google-gemma/docs/blob/main/docs/get-started/best-practices.md',
                    'https://catalog.ngc.nvidia.com/orgs/nim/google/models/gemma-4-31b-it/-']}
    output.mkdir(parents=True, exist_ok=True)
    for name, value in [('manifest.json', manifest), ('cases.json', cases),
                        ('prompts.json', {'writer': prompt}), ('registry.json', registry)]:
        write_fixed_json(output / name, value)
    for relative, expected in manifest['source_code_hashes'].items():
        copy_fixed(ROOT / relative, output / 'code_snapshot' / relative, expected)
    for filename in ('gemma_thinking_diagnostic.py', 'writer_demonstration_run.py', 'writer_brief_run.py'):
        path = Path(__file__).with_name(filename)
        copy_fixed(path, output / 'code_snapshot' / path.relative_to(ROOT), sha(path))
    for c in cases:
        for relative in ('profiles/' + c['id'] + '.json', 'stages/' + c['id'] + '/prose.attempt1.json'):
            copy_fixed(BASELINE / relative, output / 'source_snapshot' / relative, hashes[relative])
    print(json.dumps({'prepared': len(cases), 'inference_calls': 0, 'max_tokens': 8192}))


def infer(output, key_file):
    manifest = read_json(output / 'manifest.json')
    cases = read_json(output / 'cases.json')
    prompt = read_json(output / 'prompts.json')['writer']
    require(manifest['runner_sha256'] == sha(Path(__file__)), 'Runner changed')
    require(manifest['source_code_hashes'] == source_code_hashes(), 'Source changed')
    require(manifest['helper_sha256'] == sha(Path(__file__).with_name('writer_demonstration_run.py')), 'Helper changed')
    require(manifest['cases_sha256'] == digest(cases), 'Cases changed')
    require(manifest['prompt_sha256'] == hashlib.sha256(prompt.encode()).hexdigest(), 'Prompt changed')
    client = GroundedClient(manifest['model'], key_file=key_file, timeout=300)
    profiles, failures, checks = {}, {}, {}

    def one(case):
        ident = case['id']
        old = read_json(output / 'source_snapshot/stages' / ident / 'prose.attempt1.json')['receipt']
        expected = copy.deepcopy(old['request'])
        require(json.dumps(case['payload'], ensure_ascii=False) == expected['messages'][1]['content'], 'User input changed')
        require(prompt == PREFIX + expected['messages'][0]['content'], 'Unexpected prompt change')
        expected['messages'][0]['content'] = prompt
        raw = StageRunner(output, client).run(ident, 'prose', prompt, case['payload'], validate_writer_output,
            temperature=0.7, max_tokens=8192, max_attempts=1)
        receipt_path = output / 'stages' / ident / 'prose.attempt1.json'
        receipt = read_json(receipt_path)['receipt']
        require(receipt['request'] == expected, 'Request differs beyond thinking prefix')
        profile = copy.deepcopy(case['source_profile'])
        profile.update(recipe=RECIPE, stage_scope='writer_only', writer_style='diagnostic-thinking-v1',
            population_certified=False, assessment_status='unreviewed', **normalize_prose(raw))
        profile['writer_contract'] = {**profile['writer_contract'], 'style': 'diagnostic-thinking-v1',
            'prompt_sha256': manifest['prompt_sha256'], 'version': RECIPE}
        profile['stage_lineage'] = {'upstream': str(BASELINE), 'writer': str(output)}
        write_fixed_json(output / 'profiles' / (ident + '.json'), profile)
        choice = receipt['response']['choices'][0]
        check = {'id': ident, 'receipt_sha256': sha(receipt_path), 'exact_request_change_verified': True,
            'usage': receipt.get('usage'), 'finish_reason': choice.get('finish_reason'),
            'reasoning_tokens': receipt.get('usage', {}).get('completion_tokens_details', {}).get('reasoning_tokens'),
            'separate_reasoning_content_present': bool(choice.get('message', {}).get('reasoning_content')),
            'reasoning_text_rendered': False}
        return profile, check

    def save():
        ordered = [profiles[i] for i in IDS if i in profiles]
        (output / 'profiles.jsonl').write_text(''.join(json.dumps(p, ensure_ascii=False) + '\n' for p in ordered))
        write_json(output / 'failures.json', list(failures.values()))
        write_json(output / 'request_checks.json', [checks[i] for i in IDS if i in checks])

    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = {pool.submit(one, c): c for c in cases}
        for future in as_completed(futures):
            case = futures[future]
            try:
                p, check = future.result(); profiles[p['id']] = p; checks[p['id']] = check
                print(json.dumps({'name': p['base']['name'], 'completed': True, 'usage': check['usage'],
                                  'separate_reasoning_content_present': check['separate_reasoning_content_present']}), flush=True)
            except Exception as error:
                failures[case['id']] = {'id': case['id'], 'error': str(error)}
                print(json.dumps({'id': case['id'], 'completed': False, 'error': str(error)}), flush=True)
            save()
    if failures:
        raise SystemExit(1)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--infer', action='store_true')
    parser.add_argument('--key-file')
    args = parser.parse_args()
    infer(args.output.resolve(), args.key_file) if args.infer else prepare(args.output.resolve())
