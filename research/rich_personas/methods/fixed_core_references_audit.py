"""Offline replay of reference handling; never dispatch or rewrite old runs."""

import sys
from pathlib import Path

# Explicit research entry point; archived modules are outside the current src tree.
sys.path[:0] = [str(Path(__file__).resolve().parents[3]),
                str(Path(__file__).resolve().parents[3] / "src")]
import argparse
import copy
import hashlib
import json

ROOT = Path(__file__).resolve().parents[3]
from experiments.archive import rich_life_account as material
import rich_material_references as refs
import rich_pipeline as pipeline


def read(path):
    return json.loads(path.read_text())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def fingerprints(folder):
    return {str(p.relative_to(folder)): sha(p) for p in sorted(folder.rglob('*')) if p.is_file()}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    source, out = args.source.resolve(), args.out.resolve()
    if out == source or source in out.parents:
        raise ValueError('The replay must live outside the preserved source run')
    before = fingerprints(source)
    manifest, cases = read(source / 'manifest.json'), read(source / 'cases.json')
    assert pipeline.digest(cases) == manifest['cases_sha256']
    for rel, expected in {**manifest['code_sha256'], **manifest['extra_sha256']}.items():
        assert sha(source / 'code_snapshot' / rel) == expected, rel
    for rel, expected in manifest['source_sha256'].items():
        assert sha(source / 'source_snapshot' / rel) == expected, rel
    rows = []
    for case in cases:
        ident, profile, core = case['id'], case['source_profile'], case['fixed_core']
        catalog = refs.catalog(case['row']['base'], profile['selected_components'],
                               core, profile['established_work'])
        pipeline.write_fixed_json(out / ident / 'reference_catalog.json', catalog)
        for arm in ('gemma', 'qwen'):
            folder = source / 'arms' / arm / 'stages' / ident
            path = folder / 'life.attempt1.json'
            envelope = read(path)
            pipeline.StageRunner.validate_saved_attempt(folder, ident, 'life', 1, envelope, require=True)
            raw = pipeline.parse_json(envelope['receipt']['text'])
            args_ = (case['row'], profile['selected_components'], core, 'notes', profile['established_work'])
            before_errors = material.validate_result(raw, *args_)
            normalized, changes = refs.normalize_references(raw, catalog)
            after_errors = material.validate_result(normalized, *args_, references=True)
            # Reconstruct the output exclusively from the logged anchor edits.
            replay = copy.deepcopy(raw)
            for change in changes:
                parts = change['path'].split('/')
                assert parts[1] == 'details' and parts[3] == 'anchor_ids'
                i, j = int(parts[2]), int(parts[4])
                assert replay['details'][i]['anchor_ids'][j] == change['before']
                replay['details'][i]['anchor_ids'][j] = change['after']
            assert replay == normalized
            assert refs.normalize_references(normalized, catalog) == (normalized, [])
            assert raw['major_attribute_additions'] == normalized['major_attribute_additions']
            assembled = material.assemble_life(core, normalized, 'notes')
            refs.fixed_context_ids(assembled, core)
            record = {'id': ident, 'arm': arm, 'source_attempt': str(path),
                      'source_attempt_sha256': sha(path), 'raw_sha256': refs.digest(raw),
                      'normalized_sha256': refs.digest(normalized), 'changes': changes,
                      'legacy_errors': before_errors, 'reference_contract_errors': after_errors,
                      'notes': len(raw['details']), 'catalog_sha256': catalog['catalog_sha256'],
                      'prose_ledger_core_and_personality_unchanged': True,
                      'semantic_quality_assessed_by_this_replay': False}
            pipeline.write_fixed_json(out / ident / (arm + '.normalized.json'), normalized)
            pipeline.write_fixed_json(out / ident / (arm + '.replay.json'), record)
            rows.append(record)
    assert before == fingerprints(source), 'Original run changed during replay'
    result = {'version': refs.VERSION, 'source': str(source), 'source_files_sha256': before,
              'audit_script_sha256': sha(Path(__file__)),
              'current_code_sha256': {name: sha(ROOT / name) for name in (
                  'src/rich_material_references.py', 'experiments/archive/rich_life_account.py', 'src/rich_pipeline.py')},
              'network_dispatches': 0, 'new_biographies': 0, 'drafts': len(rows),
              'notes': sum(r['notes'] for r in rows),
              'changed_reference_positions': sum(len(r['changes']) for r in rows),
              'legacy_structural_passes': sum(not r['legacy_errors'] for r in rows),
              'opt_in_structural_passes': sum(not r['reference_contract_errors'] for r in rows),
              'original_run_unchanged': True, 'rows': rows,
              'scope': 'Metadata-only offline replay. Source-meaning and literary failures remain. '
                       'No draft is promoted or passed to a writer; production defaults unchanged.'}
    pipeline.write_fixed_json(out / 'audit.json', result)
    print(json.dumps({k: result[k] for k in ('drafts', 'notes', 'changed_reference_positions',
        'legacy_structural_passes', 'opt_in_structural_passes', 'network_dispatches', 'new_biographies')}))


if __name__ == '__main__':
    main()
