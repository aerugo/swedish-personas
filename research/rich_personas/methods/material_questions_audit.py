"""Reconstruct every changed material/writer input and verify saved dispatches."""
import argparse
import copy
import json
from pathlib import Path

from material_questions_run import (verify, read, sha, enrich, MODEL, RECIPE,
    WRITER, SYSTEM, MAX_TOKENS, ARMS, GroundedClient, StageRunner, payload_text,
    normalize_prose, validate_answers, digest)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--run', type=Path, required=True)
    run = ap.parse_args().run
    manifest, cases = verify(run)
    checks, attempts, headroom = [], 0, []
    for c in cases:
        ident = c['id']
        path = run / 'material' / 'stages' / ident / 'material_questions.json'
        raw = read(path)['result']
        assert not validate_answers(raw, c['material_plan'])
        edits = {x['id']: {'text': x['text'], 'reason': 'Gemma fictional answer to a seeded everyday question; semantic compatibility is assessed separately.'} for x in raw['svar']}
        profile, payload, changes = enrich(c['source_profile'], c['writer_payload'], edits)
        assert read(run / 'material' / 'compiled' / (ident + '.json')) == {
            'profile': profile, 'payload': payload, 'changes': changes}
        inverse = copy.deepcopy(payload)
        for d in inverse['berattelsematerial']:
            if d['id'] in edits:
                d['text'] = next(x['old_text'] for x in changes if x['id'] == d['id'])
        assert inverse == c['writer_payload']
        assert profile['base'] == c['source_profile']['base']
        assert profile['selected_components'] == c['source_profile']['selected_components']
        assert {k: v for k, v in profile['life_record'].items() if k != 'details'} == {
            k: v for k, v in c['source_profile']['life_record'].items() if k != 'details'}
        stages = [(run / 'material', 'material_questions', SYSTEM, c['material_payload'], MAX_TOKENS)]
        for arm in ARMS:
            q = c['writer_payload'] if arm == 'control' else payload
            p = read(run / 'arms' / arm / 'profiles' / (ident + '.json'))
            assert p['selected_components'] == c['source_profile']['selected_components']
            assert p['personality_history_receipt'] == c['source_profile']['personality_history_receipt']
            stage = read(run / 'arms' / arm / 'stages' / ident / 'prose.json')
            for k, v in normalize_prose(stage['result']).items(): assert p[k] == v
            assert read(run / 'arms' / arm / 'inputs' / (ident + '.json')) == q
            stages.append((run / 'arms' / arm, 'prose', WRITER, q, 8192))
        for root, name, system, data, tokens in stages:
            folder = root / 'stages' / ident
            final = read(folder / (name + '.json'))
            assert len(final['validation_attempts']) == 1
            envelope = read(folder / (name + '.attempt1.json'))
            runner = StageRunner(root, GroundedClient(MODEL, key_file='/Users/hugi/Desktop/inference-key.txt'), recipe=RECIPE)
            runner.validate_saved_attempt(folder, ident, name, 1, envelope)
            request = envelope['receipt']['request']
            assert request['messages'] == [{'role': 'system', 'content': system},
                {'role': 'user', 'content': payload_text(data)}]
            assert request['max_tokens'] == tokens and request['temperature'] == .7
            assert not envelope.get('reused_from')
            assert not envelope['receipt'].get('transport_errors')
            budget = read(folder / (name + '.budget1.json'))['budget']
            assert budget['dispatch_allowed'] and not budget['messages_truncated']
            assert not budget['output_allowance_reduced']
            headroom.append(budget['estimated_headroom'])
            checks.append({'id': ident, 'stage': name, 'arm': str(root.relative_to(run)),
                           'request_sha256': envelope['receipt']['request_sha256'],
                           'budget_receipt_sha256': sha(folder / (name + '.budget1.json'))})
            attempts += 1
    assert attempts == 9
    result = {'version': 'material-questions-execution-0.1', 'attempts': attempts,
        'facts_scores_core_work_and_source_constraints_unchanged': True,
        'selected_fictional_text_changes': sum(len(c['material_plan']['questions']) for c in cases),
        'writer_guide_unchanged': True, 'quality_claim': False, 'minimum_context_headroom': min(headroom),
        'checks': checks, 'cases_sha256': manifest['cases_sha256'],
        'profile_hashes': {arm: sha(run / 'arms' / arm / 'profiles.jsonl') for arm in ARMS}}
    (run / 'execution_verification.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps({k: v for k, v in result.items() if k != 'checks'}))


if __name__ == '__main__': main()
