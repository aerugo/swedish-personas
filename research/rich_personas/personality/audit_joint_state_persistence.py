"""Replay exact recorded requests through the real CLI and export; no network."""
import argparse
import copy
import hashlib
import json
import sys
import time
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'src'))
import rich_generate
import rich_export
from rich_personality_state_integration import KEY
from rich_pipeline import write_json


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def audit(source, output):
    source, output = source.resolve(), output.resolve()
    if output.exists() or output == source or source in output.parents:
        raise ValueError('Use a new output directory outside the source run')
    original = rich_export.load_run(source)
    m = original['manifest']
    frozen = {str(p.relative_to(source)): sha(p) for p in source.rglob('*') if p.is_file()}
    receipts = {}
    endpoints = set()
    for path in sorted((source / 'stages').rglob('*.attempt*.json')):
        receipt = json.loads(path.read_text()).get('receipt')
        if receipt and 'request' in receipt:
            endpoints.add(receipt['endpoint'])
            key = json.dumps(receipt['request'], sort_keys=True, ensure_ascii=False)
            # Distinct attempts with identical requests can have different outputs.
            # Preserve their recorded order per exact request.
            receipts.setdefault(key, []).append((path, receipt))
    calls, mismatches = [], []
    if len(endpoints) != 1:
        raise ValueError('Replay requires one recorded endpoint')

    class RecordedClient:
        def __init__(self, model, **_):
            self.model = model
            self.url = next(iter(endpoints))

        def chat(self, messages, *, temperature, max_tokens):
            request = {'model': self.model, 'messages': messages, 'temperature': temperature,
                       'max_tokens': max_tokens, 'stream': False}
            key = json.dumps(request, sort_keys=True, ensure_ascii=False)
            candidates = receipts.get(key)
            if not candidates:
                mismatches.append({'request_sha256': hashlib.sha256(key.encode()).hexdigest(),
                                   'model': self.model, 'max_tokens': max_tokens})
                raise ValueError('No exact recorded request; replay stopped without inference')
            path, receipt = candidates.pop(0)
            calls.append({'source': str(path.relative_to(source)), 'sha256': sha(path)})
            return copy.deepcopy(receipt)

    selection = m.get('development_selection', {})
    args = ['rich_generate', '--output', str(output), '--size', str(selection.get('source_pool_size', m['n'])),
            '--seed', str(m['seed']), '--narrative-seed', str(m['narrative_seed']),
            '--workers', '1', '--model', m['model'], '--writer-style', m['writer_style'],
            '--life-material', m['life_material_mode'], '--editor', m['editor'],
            '--persist-joint-state', '--religious-practice' if m['recipe'].endswith('0.30') else '--personality-history']
    if selection:
        args += ['--development-indices', ','.join(map(str, selection['indices']))]
    for field, flag in (('work', '--work-before-life'), ('birth_chronology', '--birth-chronology'),
                        ('relationship_context', '--relationship-context'), ('everyday_practices', '--everyday-practices')):
        if field in m['generation_contract']:
            args.append(flag)

    def save(path, value):
        if Path(path).name == 'manifest.json':
            value.update(fresh_inference=False, reuse_run=str(source),
                         replay_policy='exact recorded request/response; zero new inference')
        return write_json(path, value)

    started = time.monotonic()
    result = {'source_run': str(source), 'source_manifest_sha256': sha(source / 'manifest.json'),
              'inference_calls': 0, 'production_active': False, 'fresh_evaluation': False,
              'scope': 'Exact-response integration replay; no new prose or literary acceptance',
              'command': args, 'script_sha256': sha(Path(__file__))}
    try:
        with patch.object(sys, 'argv', args), patch.object(rich_generate, 'GroundedClient', RecordedClient), \
             patch.object(rich_generate, 'write_json', save):
            rich_generate.main()
        bundle = rich_export.load_run(output)
        profiles = bundle['profiles']
        before = {p['id']: p for p in original['profiles']}
        assert len(profiles) == len(before)
        for p in profiles:
            old = before[p['id']]
            assert p['texts'] == old['texts']
            assert all(p[k] == old[k] for k in rich_export.LISTS)
            assert p['base'] == old['base']
            assert p['selected_components'] == old['selected_components']
            assert KEY in p
        export = output / 'export' / 'personas.parquet'
        exported = rich_export.export_run(output, export, allow_development=True)
        ledger = [json.loads(line) for line in export.with_name('personas_rich_profiles.jsonl').read_text().splitlines()]
        for entry, profile in zip(ledger, profiles):
            assert entry['profile'][KEY] == profile[KEY] == entry['sample'][KEY]
        # Validate the delivered archive itself, not only the source directory.
        delivered = rich_export.load_run(export.with_name('personas_rich_run'))
        assert delivered['profiles'] == profiles
        result.update(status='passed', profiles=len(profiles), unchanged_text_fields=11*len(profiles),
                      unchanged_lists=2*len(profiles),
                      persisted=sum(p[KEY]['status'] == 'persisted' for p in profiles),
                      explicit_fallbacks=sum(p[KEY]['status'] == 'outside_scope' for p in profiles),
                      export_rows=exported['rows'], delivered_archive_revalidated=True)
    except (Exception, SystemExit) as error:
        result.update(status='failed', error=type(error).__name__ + ': ' + str(error))
    finally:
        after = {str(p.relative_to(source)): sha(p) for p in source.rglob('*') if p.is_file()}
        result.update(original_run_unchanged=after == frozen, replayed_requests=calls,
                      request_mismatches=mismatches, elapsed_seconds=time.monotonic()-started)
        if after != frozen:
            result.update(status='failed', error='Source run changed')
        output.mkdir(parents=True, exist_ok=True)
        write_json(output / 'persistence_audit.json', result)
        (output / 'audit_script.py').write_bytes(Path(__file__).read_bytes())
        print(json.dumps({k:v for k,v in result.items() if k not in ('command','replayed_requests')},ensure_ascii=False))
    return result['status'] == 'passed'


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--source', type=Path, required=True)
    ap.add_argument('--output', type=Path, required=True)
    args = ap.parse_args()
    sys.exit(0 if audit(args.source,args.output) else 1)
