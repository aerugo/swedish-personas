"""Bounded pre-cohort identity inventory. Reads existing files; never samples people."""
from __future__ import annotations
import ast
import hashlib
import json
import re
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / 'research/rich_personas/methods/broad48_prior_inventory.json'
HEX = re.compile(r'^[0-9a-f]{32}$')
SCOPES = ('artifacts', 'reports', 'research/rich_personas', 'tests')
SKIP_PARTS = {'code_snapshot', 'frozen_code', '__pycache__', 'visual_qa', 'node_modules'}


def build():
    occurrences = []
    failures = []
    seen_files = 0
    skipped = Counter()
    for scope in SCOPES:
        for path in sorted((ROOT / scope).rglob('*')):
            if not path.is_file() or path == OUT:
                continue
            rel = path.relative_to(ROOT)
            if set(rel.parts) & SKIP_PARTS:
                skipped['code_or_visual_snapshot'] += 1
                continue
            if path.suffix not in ('.json', '.jsonl', '.py') or (path.suffix == '.py' and scope != 'tests'):
                continue
            seen_files += 1
            hits = defaultdict(set)
            def add(value, kind):
                if isinstance(value, str) and value.strip() and len(value) <= 160:
                    hits[value].add(kind)
            # A persona-named stage or request is exposure even when generation failed.
            for index, part in enumerate(rel.parts[:-1]):
                if part in ('stages', 'profiles', 'requests'):
                    tail = rel.parts[index+1:]
                    if tail and HEX.fullmatch(tail[0]):
                        add(tail[0], f'{part}_path')
                    if HEX.fullmatch(path.stem):
                        add(path.stem, f'{part}_filename')
            def walk(obj, key='', depth=0):
                if depth > 70:
                    return
                if isinstance(obj, dict):
                    base = obj.get('base')
                    if isinstance(base, dict) and isinstance(base.get('uuid'), str):
                        add(base['uuid'], 'persona_base_uuid')
                        if obj.get('id') == base['uuid']:
                            add(obj['id'], 'record_id_matches_base')
                    if isinstance(obj.get('uuid'), str) and 'name' in obj and 'age' in obj:
                        add(obj['uuid'], 'demographic_person_uuid')
                    if isinstance(obj.get('id'), str):
                        person_schema = ('texts' in obj or 'life_record' in obj or
                            ('identity' in obj and 'name' in obj) or
                            isinstance(obj.get('source_profile'), dict) or
                            (isinstance(obj.get('row'), dict) and 'base' in obj['row']))
                        if person_schema:
                            add(obj['id'], 'persona_or_reference_schema')
                        # Explicit authored prose/routing fixtures have names unlike population UUIDs.
                        if ('expected_revision' in obj and 'description' in obj) or ('original' in obj and 'proposed' in obj and 'expected' in obj):
                            add(obj['id'], 'authored_persona_fixture')
                        if path.name == 'user_style_target_fredrik.json' and 'text' in obj:
                            add(obj['id'], 'user_supplied_style_reference')
                    if isinstance(obj.get('person_id'), str) and ('stage' in obj or 'input_sha256' in obj or 'result' in obj):
                        add(obj['person_id'], 'persona_stage_metadata')
                    for k, v in obj.items():
                        # Component/registry data cannot contain persona identities; avoid walking duplicated large tables.
                        if k in ('components', 'assignments', 'selected_components', 'sources', 'registry', 'input_hashes', 'value_labels', 'distribution', 'facts', 'major_attributes'):
                            continue
                        if k in ('content', 'user_message', 'user') and isinstance(v, str) and v.lstrip().startswith(('{', '[')):
                            try: walk(json.loads(v), k, depth+1)
                            except (ValueError, RecursionError): pass
                        elif isinstance(v, (dict, list)):
                            walk(v, k, depth+1)
                elif isinstance(obj, list):
                    for value in obj:
                        walk(value, key, depth+1)
            try:
                raw = path.read_bytes()
                if path.suffix == '.py':
                    # Evaluate literal dictionary fixtures only, never execute tests or regex arbitrary hash strings.
                    tree = ast.parse(raw.decode('utf-8'), str(rel))
                    for node in ast.walk(tree):
                        if isinstance(node, ast.Dict):
                            try: walk(ast.literal_eval(node))
                            except (ValueError, TypeError, SyntaxError): pass
                elif path.suffix == '.jsonl':
                    for line in raw.splitlines():
                        if line.strip(): walk(json.loads(line))
                else:
                    walk(json.loads(raw))
            except (ValueError, UnicodeError, OSError, RecursionError) as exc:
                failures.append({'path':str(rel),'error':type(exc).__name__})
            if hits:
                occurrences.append({'path':str(rel),'sha256':hashlib.sha256(raw).hexdigest(),
                    'identities':[{'id':pid,'kinds':sorted(kinds)} for pid,kinds in sorted(hits.items())]})
    ids = sorted({i['id'] for f in occurrences for i in f['identities']})
    canonical = [i for i in ids if HEX.fullmatch(i)]
    noncanonical = [i for i in ids if not HEX.fullmatch(i)]
    return {'purpose':'Pre-fresh48 inventory of existing persona identities and authored fixtures; no future cohort or seed has been sampled by this inventory.',
        'created_utc':datetime.now(timezone.utc).isoformat(),'scope':list(SCOPES),'method':str(Path(__file__).relative_to(ROOT)),
        'method_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'extraction_rules':['Persona base.uuid and schema-backed record/fixture identities, not arbitrary hashes.','Existing persona-named stages and requests count even without a completed profile.','JSON strings inside request user/content fields are parsed, and nested source snapshots/arms are included.','Python tests are parsed for literal persona dictionaries only and never executed.'],
        'exclusions':['Statistics/component/task/model-response IDs and untyped hash strings are not persona IDs.','Copied code snapshots, visual QA, non-JSON prose/HTML and unexecuted dynamic Python fixture expressions are outside this bounded scan.','Names alone are not identifiers. Noncanonical fixture IDs are retained separately and cannot prove new demographic records.'],
        'freshness_limits':['ID noncollision is necessary but does not establish an independent life/request lineage. Fresh cohort must forbid reuse-run and separately verify source/core/request provenance.','This is a frozen inventory of accessible workspace artifacts, not a claim about any external or deleted personas.'],
        'counts':{'files_inspected':seen_files,'files_with_identities':len(occurrences),'distinct_ids':len(ids),'canonical_population_or_fixture_ids':len(canonical),'noncanonical_fixture_or_reference_ids':len(noncanonical),'file_identity_occurrences':sum(len(f['identities']) for f in occurrences),'parse_failures':len(failures),'skipped':dict(skipped)},
        'canonical_ids':canonical,'noncanonical_ids':noncanonical,'files':occurrences,'parse_failures':failures}

if __name__ == '__main__':
    result=build();OUT.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({'path':str(OUT.relative_to(ROOT)),'sha256':hashlib.sha256(OUT.read_bytes()).hexdigest(),'counts':result['counts'],'noncanonical_ids':result['noncanonical_ids'],'parse_failures':result['parse_failures']},ensure_ascii=False))
