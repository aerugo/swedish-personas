"""Source-bound offline trace; annotations are editorial judgments, not scores."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / 'artifacts/rich/life_material_trace_v1'
READABLE = ROOT / 'artifacts/rich/gemma_readable_dossier_pair3'
AUTHORED = ROOT / 'artifacts/rich/gemma_enriched_material_pair3'
EDITS = Path(__file__).with_name('material_enrichment_edits.json')


def read(p): return json.loads(p.read_text())
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    cases = read(READABLE / 'cases.json')
    bindings = {str(p.relative_to(ROOT)): sha(p) for p in
                (READABLE / 'cases.json', AUTHORED / 'cases.json', EDITS)}
    rows = []
    for c in cases:
        path = ROOT / c['source_run'] / 'stages' / c['id'] / 'life.attempt1.json'
        saved = read(path)
        life_path = path.with_name('life.json')
        assert read(life_path)['result']['details'] == c['source_profile']['life_record']['details']
        bindings[str(life_path.relative_to(ROOT))] = sha(life_path)
        bindings[str(path.relative_to(ROOT))] = sha(path)
        request = saved['receipt']['request']
        source_rows = {r['id']: r for part in ('innehall', 'endast_kontroll')
                       for r in c['payload']['statistiska_ramar'][part]}
        details = []
        for i, d in enumerate(c['source_profile']['life_record']['details']):
            details.append({'life_path': str(life_path.relative_to(ROOT)),
                            'path': '/result/details/' + str(i), 'detail': d,
                            'word_count': len(d['text'].split()),
                            'component_rows': [source_rows[x] for x in d['anchor_ids']
                                               if x in source_rows]})
        rows.append({'id': c['id'], 'source_receipt': str(path.relative_to(ROOT)),
                     'detail_words': sum(d['word_count'] for d in details),
                     'details': details, 'usage': saved['receipt']['usage'],
                     'explicit_thinking': request.get('chat_template_kwargs'),
                     'note_count_guidance_present': '20–35' in request['messages'][0]['content'],
                     'material_word_guidance_present': '600–1000' in request['messages'][0]['content']})
    annotations = [
        (0, 'd21', 'interpretation', 'osäker självbild',
         'The orientation response is uncertain. A troubled self-image is a fictional interpretation already added before final writing.'),
        (0, 'd12', 'measurement_scope', 'kriterierna för ett beroende',
         'Fewer than two self-reported criteria is generalized into a dependency verdict; the source boundary remains in the input.'),
        (0, 'd15', 'measurement_scope', 'egen bil',
         'The source measures car access, not ownership. The life note has already narrowed it to an own car.'),
        (0, 'd07', 'invented_motive', 'för att koppla av',
         'Relaxation is an ordinary allowed fictional motive, but supplies little concrete craft material; it is not measured by the activity source.'),
        (1, 'd12', 'frequency_conflict', 'veckovisa promenader i naturen',
         'Weekly photography is combined with monthly-but-less-than-weekly outdoor activity. The weekly nature frequency predates the final writer. Corrects the earlier dossier attribution.'),
        (2, 'd11', 'ambiguous_frequency_join', 'när de ses varje vecka',
         'Weekly meetings and less-than-weekly political discussion become one ambiguous habit. It need not logically mean politics at every meeting, but the writer later makes that stronger claim.'),
        (2, 'd20', 'fictional_recurrence', 'minst en vecka per år',
         'A completed holiday within a twelve-month window becomes a recurring annual habit. That recurrence is fictional, not established by the source.'),
        (2, 'd08', 'fictional_specialization', 'träslöjd i garaget',
         'Broad craft activity becomes woodworking in a garage. Compatible fiction may specialize an activity; this single case does not prove population overrepresentation or a personality-to-hobby rule.'),
    ]
    findings = []
    for ci, ident, kind, quote, judgment in annotations:
        note = next(d for d in rows[ci]['details'] if d['detail']['id'] == ident)
        assert quote in note['detail']['text']
        findings.append({'id': rows[ci]['id'], 'kind': kind, 'quote': quote,
                         'judgment': judgment, 'source_receipt': rows[ci]['source_receipt'],
                         **note})
    comparisons = []
    edits = read(EDITS)
    for c in read(AUTHORED / 'cases.json'):
        originals = {d['id']: d for d in c['source_profile']['life_record']['details']}
        for ident, change in edits['people'][c['id']].items():
            comparisons.append({'id': c['id'], 'detail_id': ident,
                                'original': originals[ident], 'authored': change,
                                'original_words': len(originals[ident]['text'].split()),
                                'authored_words': len(change['text'].split())})
    assert len(comparisons) == 15 and sum(len(r['details']) for r in rows) == 69
    result = {'version': 'source-to-life-material-trace-0.1', 'source_sha256': bindings,
              'scope': 'Three familiar adults and fifteen earlier authored edits. Descriptive inventory and nonblind Codex judgments; no automatic quality score or population inference.',
              'people': rows, 'findings': findings, 'authored_comparisons': comparisons,
              'summary': {'notes': 69, 'material_words': [r['detail_words'] for r in rows],
                          'findings': len(findings), 'authored_edits': 15,
                          'original_edit_words': sum(r['original_words'] for r in comparisons),
                          'authored_edit_words': sum(r['authored_words'] for r in comparisons)}}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'audit.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps(result['summary']))


if __name__ == '__main__': main()
