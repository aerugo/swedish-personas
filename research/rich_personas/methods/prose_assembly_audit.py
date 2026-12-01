"""Reconstruct unchanged-span outputs and verify every observed dispatch."""

import sys
from pathlib import Path

# Explicit research entry point; archived modules are outside the current src tree.
sys.path[:0] = [str(Path(__file__).resolve().parents[3]),
                str(Path(__file__).resolve().parents[3] / "src")]
import argparse
import json

from prose_assembly_run import (verify, read, sha, MODEL, RECIPE, WRITER,
    COMPOSER_SYSTEM, ALLOCATOR_SYSTEM, COMPOSE_TOKENS, ALLOCATE_TOKENS,
    StageRunner, payload_text, normalize_prose, allocation_payload, assemble, digest)
from experiments.archive.rich_prose_assembly import units, allocation_errors


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--run', type=Path, required=True)
    run = ap.parse_args().run
    manifest, cases = verify(run)
    checks, outputs, headroom = [], [], []
    for c in cases:
        ident = c['id']; root = run/'arms/assembled/stages'/ident
        composition = read(root/'composition.json')['result'] if (root/'composition.json').exists() else None
        allocation = read(root/'allocation.json')['result'] if (root/'allocation.json').exists() else None
        stages = [('control', 'prose', WRITER, c['payload'], COMPOSE_TOKENS, .7),
                  ('assembled', 'composition', COMPOSER_SYSTEM, c['payload'], COMPOSE_TOKENS, .7)]
        if composition:
            stages.append(('assembled', 'allocation', ALLOCATOR_SYSTEM,
                           allocation_payload(composition), ALLOCATE_TOKENS, 0))
            # Every original non-whitespace character survives slicing, even if allocation fails.
            parts = units(composition)
            for i, paragraph in enumerate(composition['stycken'], 1):
                rebuilt = ''.join(p['text'] for p in parts if p['paragraph'] == i)
                assert ''.join(paragraph.split()) == ''.join(rebuilt.split())
                for p in parts:
                    if p['paragraph'] == i: assert paragraph[p['start']:p['end']] == p['text']
        for arm, stage, system, data, limit, temperature in stages:
            folder = run/'arms'/arm/'stages'/ident
            path = folder/(stage+'.attempt1.json')
            if not path.exists():
                assert (run/'arms'/arm/'failures'/(ident+'.json')).exists()
                continue
            envelope = read(path)
            budget = StageRunner.validate_saved_attempt(folder, ident, stage, 1, envelope, require=True)
            request = envelope['receipt']['request']
            assert request['messages'] == [{'role':'system','content':system},
                {'role':'user','content':payload_text(data)}]
            assert request['max_tokens'] == limit and request['temperature'] == temperature
            assert request['model'] == MODEL
            assert not envelope.get('reused_from')
            assert not envelope['receipt'].get('transport_errors')
            assert budget['dispatch_allowed'] and not budget['messages_truncated']
            assert not budget['output_allowance_reduced']
            headroom.append(budget['estimated_headroom'])
            final = folder/(stage+'.json')
            if final.exists(): assert len(read(final)['validation_attempts']) == 1
            checks.append({'id':ident,'arm':arm,'stage':stage,
                'request_sha256':envelope['receipt']['request_sha256'], 'receipt_sha256':sha(path)})
        for arm in ('control','assembled'):
            path = run/'arms'/arm/'profiles'/(ident+'.json')
            if not path.exists():
                assert (run/'arms'/arm/'failures'/(ident+'.json')).exists()
                continue
            p = read(path)
            source = c['source_profile']
            for key in ('base', 'selected_components', 'life_record', 'personality_history_receipt'):
                assert p[key] == source[key]
            if arm == 'control':
                expected = normalize_prose(read(run/'arms/control/stages'/ident/'prose.json')['result'])
            else:
                result = assemble(composition, allocation)
                assert result == read(run/'assemblies'/(ident+'.json'))
                assert p['composition_lineage']['assembly'] == result['receipt']
                expected = result['profile_fields']
            for key, value in expected.items(): assert p[key] == value
        outputs.append({'id':ident,'composition_words':sum(len(x.split()) for x in composition['stycken']) if composition else None,
            'units':len(units(composition)) if composition else None,
            'coverage_errors':allocation_errors(composition, allocation) if allocation else None,
            'assembled_complete':(run/'arms/assembled/profiles'/(ident+'.json')).exists()})
    attempts = list(run.glob('arms/*/stages/*/*.attempt*.json'))
    assert len(checks) == len(attempts) <= 9
    assert all(p.name.endswith('.attempt1.json') for p in attempts)
    result = {'version':'prose-assembly-execution-0.1', 'checks':checks, 'outputs':outputs,
        'source_facts_material_scores_work_unchanged':True, 'quality_claim':False,
        'minimum_context_headroom':min(headroom), 'cases_sha256':manifest['cases_sha256'],
        'profile_hashes':{a:sha(run/'arms'/a/'profiles.jsonl') for a in ('control','assembled')}}
    (run/'execution_verification.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({k:v for k,v in result.items() if k!='checks'},ensure_ascii=False))


if __name__ == '__main__': main()
