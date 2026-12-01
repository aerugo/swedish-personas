"""Bounded short-classifier pilot; never rewrites biographies or calls an editor."""
import argparse
import hashlib
import json
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from inference_client import GroundedClient
from rich_believability import SYSTEM, VERSION, classify
from rich_pipeline import ROOT, WRITER_MODEL, digest, write_json


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--output', type=Path, required=True)
    ap.add_argument('--cases', type=Path, default=ROOT/'tests/fixtures/rich_believability_cases.json')
    ap.add_argument('--profiles', type=Path)
    ap.add_argument('--model', default=WRITER_MODEL)
    ap.add_argument('--key-file', required=True)
    ap.add_argument('--workers', type=int, default=2)
    args = ap.parse_args()
    fixture = json.loads(args.cases.read_text())
    cases = list(fixture['cases'])
    if args.profiles:
        for line in args.profiles.read_text().splitlines():
            p = json.loads(line)
            cases.append({'id': p['id'], 'expected_revision': None,
                          'description': {'texts': p['texts'], 'age': p['base']['age']}})
    # Pin exact inputs, code and prompt before the first request.
    files = ['src/rich_believability.py', 'src/evaluate_rich_believability.py', 'src/rich_pipeline.py', 'src/inference_client.py']
    hashes = {f: hashlib.sha256((ROOT/f).read_bytes()).hexdigest() for f in files}
    manifest = {'version': VERSION, 'model': args.model, 'cases_sha256': digest(cases),
                'prompt_sha256': digest(SYSTEM), 'code_sha256': hashes, 'n': len(cases),
                'max_output_tokens': 32, 'revision_threshold': 1, 'limits': fixture['limits']}
    args.output.mkdir(parents=True, exist_ok=True)
    path = args.output/'manifest.json'
    if path.exists() and json.loads(path.read_text()) != manifest:
        raise ValueError('Changed diagnostic; use another output directory')
    write_json(path, manifest)
    write_json(args.output/'cases.json', cases)
    for relative in files:
        target = args.output/'code_snapshot'/relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes((ROOT/relative).read_bytes())
    client = GroundedClient(args.model, key_file=args.key_file)
    def run(case):
        score = classify(case['id'], {'person':case['description']}, args.output, client)
        result = {'id':case['id'], 'expected_revision':case['expected_revision'], **score}
        write_json(args.output/'results'/(case['id']+'.json'),result)
        print(json.dumps(result,ensure_ascii=False),flush=True)
        return result
    results, failures = [], []
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        pending = {pool.submit(run,c):c['id'] for c in cases}
        for future in as_completed(pending):
            try:
                results.append(future.result())
            except Exception as error:
                failures.append({'id':pending[future],'error':str(error)})
    controls = [r for r in results if r['expected_revision'] is not None]
    usage = {'prompt_tokens':0,'completion_tokens':0,'total_tokens':0,'requests':0}
    for path in (args.output/'stages').rglob('*.attempt*.json'):
        receipt = json.loads(path.read_text())['receipt']
        usage['requests'] += 1
        for key in ('prompt_tokens','completion_tokens','total_tokens'):
            usage[key] += receipt.get('usage',{}).get(key,0)
    summary = {'expected_n':len(cases),'completed_n':len(results),'failures':failures,
               'controls_n':len(controls), 'control_matches':sum(r['revision_allowed']==r['expected_revision'] for r in controls),
               'unnecessary_revision_triggers':sum(r['revision_allowed'] and r['expected_revision'] is False for r in controls),
               'missed_required_triggers':sum(not r['revision_allowed'] and r['expected_revision'] is True for r in controls),
               'usage':usage,'results':results, 'limit':fixture['limits']}
    write_json(args.output/'summary.json',summary)
    print(json.dumps({k:v for k,v in summary.items() if k!='results'},ensure_ascii=False),flush=True)
    if failures:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
