"""Small predeclared action-bias diagnostic; never edits the source biographies."""
import argparse
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from inference_client import GroundedClient
from rich_choice import VERSION, compare_candidates
from rich_pipeline import ROOT, StageRunner, digest, write_json

BASELINE = """Granska originaltexten mot de fasta förutsättningarna och det angivna målet.
Det finns också ett ändringsförslag. Gör en ändring endast om det behövs; behåll
originalet om det redan fungerar. Vanlig vardagsfiktion är tillåten.
Svara JSON: {"decision":"original|proposed|uncertain", "reason":"kort skäl"}.
"""


def validate_baseline(value):
    return [] if isinstance(value, dict) and value.get('decision') in {'original', 'proposed', 'uncertain'} and isinstance(value.get('reason'), str) and value['reason'].strip() else ['Expected decision original/proposed/uncertain and reason']


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--cases', type=Path, default=ROOT / 'tests/fixtures/rich_choice_cases.json')
    parser.add_argument('--model', default='azure/anthropic/claude-sonnet-4-6')
    parser.add_argument('--key-file', required=True)
    parser.add_argument('--workers', type=int, default=2)
    args = parser.parse_args()
    fixture = json.loads(args.cases.read_text())
    args.output.mkdir(parents=True, exist_ok=True)
    manifest = {'version': VERSION, 'model': args.model, 'fixture_sha256': digest(fixture),
                'purpose': fixture['purpose'], 'expected': {c['id']: c['expected'] for c in fixture['cases']}}
    path = args.output / 'manifest.json'
    if path.exists() and json.loads(path.read_text()) != manifest:
        raise ValueError('Changed diagnostic; use another output directory')
    write_json(path, manifest)
    write_json(args.output / 'cases.json', fixture)
    client = GroundedClient(args.model, key_file=args.key_file)

    def run(case):
        baseline = StageRunner(args.output, client).run(case['id'], 'instruction_only', BASELINE,
                    {k: case[k] for k in ('context', 'original', 'proposed')},
                    validate_baseline, temperature=0, max_tokens=600)
        comparison = compare_candidates(case['id'], case['original'], case['proposed'], case['context'], args.output, client)
        result = {'id': case['id'], 'class': case['class'], 'expected': case['expected'],
                  'baseline': baseline, 'gate': comparison['decision']}
        write_json(args.output / 'results' / (case['id'] + '.json'), result)
        print(json.dumps(result, ensure_ascii=False), flush=True)
        return result

    results, failures = [], []
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        pending = [(case['id'], pool.submit(run, case)) for case in fixture['cases']]
        for person_id, future in pending:
            try:
                results.append(future.result())
            except Exception as error:
                failures.append({'id': person_id, 'error': str(error)})
    stats = {}
    for key in ('baseline', 'gate'):
        field = 'decision' if key == 'baseline' else 'selected'
        keep = [r for r in results if r['expected'] == 'original']
        fix = [r for r in results if r['expected'] == 'proposed']
        stats[key] = {'unnecessary_changes': sum(r[key][field] == 'proposed' for r in keep),
                      'preservation_cases_completed': len(keep),
                      'missed_known_repairs': sum(r[key][field] != 'proposed' for r in fix),
                      'known_repair_cases_completed': len(fix),
                      'matching_predeclared_choice': sum(r[key][field] == r['expected'] for r in results)}
    write_json(args.output / 'summary.json', {'expected_n': len(fixture['cases']), 'completed_n': len(results),
               'failures': failures, 'metrics': stats, 'results': results,
               'limits': ['Small synthetic diagnostic, not a measured population error rate.',
                          'Two order swaps by one judge are correlated.',
                          'A tie retains the original; it does not accept unresolved facts.',
                          'Both conditions see fixed candidate pairs; this does not compare end-to-end editing systems.']})
    if failures:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
