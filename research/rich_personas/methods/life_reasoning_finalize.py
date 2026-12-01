"""Refresh inherited descriptive counters; never edit generated content."""
import copy
import json
from pathlib import Path
from life_reasoning_run import RUN, pipeline, read, sha, verify


def main():
    receipt_path = RUN / 'profile_metadata_corrections.json'
    if receipt_path.exists():
        receipt = read(receipt_path)
        for item in receipt['changes']:
            assert sha(RUN / item['path']) == item['after_sha256']
        print(json.dumps({'already_verified': len(receipt['changes'])}))
        return
    changes = []
    for path in sorted(RUN.glob('arms/*/profiles/*.json')):
        original = read(path)
        expected = pipeline.life_field_diagnostics(original['life_record'])
        assert original['family_diagnostics'] == pipeline.family_diagnostics(
            original['life_record'], original['base'], original['selected_components'],
            require_timeline_shape=True)
        if original.get('life_field_diagnostics') == expected:
            continue
        updated = copy.deepcopy(original)
        updated['life_field_diagnostics'] = expected
        assert {k: v for k, v in original.items() if k != 'life_field_diagnostics'} == {
            k: v for k, v in updated.items() if k != 'life_field_diagnostics'}
        relative = path.relative_to(RUN)
        archive = RUN / 'before_metadata_correction' / relative
        archive.parent.mkdir(parents=True, exist_ok=True)
        assert not archive.exists()
        archive.write_bytes(path.read_bytes())
        path.write_text(json.dumps(updated, ensure_ascii=False, indent=2) + '\n')
        changes.append({'path': str(relative), 'archive': str(archive.relative_to(RUN)),
                        'before_sha256': sha(archive), 'after_sha256': sha(path),
                        'before': original.get('life_field_diagnostics'), 'after': expected,
                        'only_changed_key': 'life_field_diagnostics'})
    assert len(changes) == 2
    receipt = {'reason': 'Research profile cloning retained old untagged-note counters for two direct cases. Recomputed descriptive metadata from the new saved life records. No source, note, biography, list, request or raw response changed.',
               'script_sha256': sha(Path(__file__)), 'changes': changes}
    receipt_path.write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + '\n')
    verify()
    print(json.dumps({'metadata_records_corrected': len(changes), 'text_changes': 0}))


if __name__ == '__main__': main()
