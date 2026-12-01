"""Prepare condition-masked, unedited portraits for development reading.

No inference or quality scoring. The separate key permits later source auditing.
Masking the condition is an aid to the Codex reading, not independent human review.
"""
import argparse
import copy
import hashlib
import json
import random
from pathlib import Path

from portrait_composition_run import (ARMS, frozen_inputs, profile_for,
                                     verify_receipt, write_fixed_json)


def digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True,
                                    separators=(',', ':')).encode()).hexdigest()


def prepare(run):
    run = Path(run).resolve()
    manifest, cases, contracts = frozen_inputs(run)
    keys = {}
    packets = {}
    for case in cases:
        order = list(ARMS)
        random.Random('portrait-composition-reading-1:' + case['id']).shuffle(order)
        labels = dict(zip('ABCD', order))
        variants = []
        for label, arm in labels.items():
            folder = run / 'arms' / arm
            raw, _ = verify_receipt(case, folder, contracts[arm])
            profile = profile_for(case, raw, folder, contracts[arm])
            actual = json.loads((folder / 'profiles' / (case['id'] + '.json')).read_text())
            if actual != profile:
                raise ValueError('Profile and received answer differ')
            content = {key: copy.deepcopy(profile[key]) for key in
                       ('texts', 'skills_and_expertise_list', 'hobbies_and_interests_list')}
            variants.append({'label': label, **content, 'content_sha256': digest(content)})
        common = {key: copy.deepcopy(case['source_profile'].get(key)) for key in
                  ('base', 'selected_components', 'life_record', 'narrative_selection',
                   'work_record', 'established_work', 'entrypoint_plan')}
        packet = {
            'purpose': 'Read all four complete portraits before inspecting the separate condition key. '
                       'Labels conceal prompt condition; all fields use the common public order. '
                       'No text, list item or source fact is edited. This is a Codex development reading, '
                       'not independent human review or a production judge stage.',
            'id': case['id'], 'name': case['base']['name'],
            'common_source': common, 'variants': variants,
            'reading_questions': [
                'Which portraits give the clearest sense of this particular person, and through what actions or relationships?',
                'Read all eleven fields and both lists. Note useful elaboration, meaningful losses, repetition, generic praise and natural Swedish.',
                'Separate source-meaning errors and consequential inventions from compatible ordinary fiction and editorial preferences.',
                'Comfort and warmth are welcome. Do not require a scene, friction, trauma or every supplied detail.',
                'Record exact fields/quotes for strengths and problems; say when versions are tied or inconclusive.'
            ],
            'source_case_sha256': digest(case),
        }
        path = run / 'masked_reading' / (case['id'] + '.json')
        write_fixed_json(path, packet)
        packets[case['id']] = {'path': str(path), 'sha256': hashlib.sha256(path.read_bytes()).hexdigest()}
        keys[case['id']] = {'label_to_arm': labels,
                           'content_hashes': {v['label']: v['content_sha256'] for v in variants}}
    write_fixed_json(run / 'composition_condition_key.json', {
        'scope': 'Condition mapping for subsequent audit; keep separate during initial editorial reading.',
        'recipe': manifest['recipe'], 'people': keys, 'packets': packets,
        'preparer_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
    })
    return packets


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', type=Path, required=True)
    args = parser.parse_args()
    result = prepare(args.run)
    print(json.dumps({'prepared_packets': len(result), 'portraits': len(result) * len(ARMS), 'inference_calls': 0}))
