import copy
import json
import unittest
from pathlib import Path

from experiments.archive.rich_writer_dossier import build, restore, statement, clean_distribution, SECTIONS
from rich_context import project_components


class DossierTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root=Path(__file__).resolve().parents[2]
        cls.cases=json.loads((root/'artifacts/rich/gemma_fiction_scope_pair3/cases.json').read_text())

    def test_every_source_row_round_trips_and_all_nonstatistical_material_stays_exact(self):
        total=0
        for c in self.cases:
            source=c['payload']; assignments=c['source_profile']['selected_components']
            before=copy.deepcopy(source)
            view,ledger=build(source,assignments)
            self.assertEqual(source,before)
            self.assertEqual(restore(json.loads(json.dumps(view)),json.loads(json.dumps(ledger)),assignments),source)
            for key in source:
                if key!='statistiska_ramar':self.assertEqual(source[key],view[key])
            for part in SECTIONS:
                original=source['statistiska_ramar'][part]
                self.assertEqual(len(view['statistiska_ramar'][part]),len(original))
                for row,text in zip(original,view['statistiska_ramar'][part]):
                    self.assertIn(row['id'],text)
                    if 'sv' in row:self.assertIn(row['sv'],text)
                    for key in ('measurement_boundary_sv','scope'):
                        if key in row:self.assertIn(row[key],text)
                    if row.get('projection')=='full_assignment_fallback':
                        projected=json.loads(text)
                        self.assertEqual(row['value'],projected['value'])
                        self.assertEqual(row['notes'],projected['notes'])
                        def strings(x):
                            if isinstance(x,dict):return [s for v in x.values() for s in strings(v)]
                            if isinstance(x,list):return [s for v in x for s in strings(v)]
                            return [x] if isinstance(x,str) and len(x)!=64 else []
                        # Retained method/transport statements, excluding cell coordinates.
                        for phrase in strings(row['distribution']):
                            if len(phrase)>15:self.assertIn(phrase,strings(projected['distribution']))
            total+=len(ledger['coverage'])
        self.assertEqual(total,366)

    def test_source_and_semantic_tampering_rejected(self):
        c=self.cases[0];assignments=c['source_profile']['selected_components']
        for edit in ('sv','reference_period','value'):
            full=copy.deepcopy(c['payload'])
            full['statistiska_ramar']['innehall'][0][edit]='changed'
            with self.subTest(edit=edit),self.assertRaisesRegex(ValueError,'meaning'):
                build(full,assignments)
        full=copy.deepcopy(c['payload'])
        full['statistiska_ramar']['shared_rules']['screen']='changed'
        with self.assertRaisesRegex(ValueError,'Shared rules'):build(full,assignments)

    def test_missing_and_duplicate_rows_rejected(self):
        c=self.cases[0]
        for duplicate in (True,False):
            full=copy.deepcopy(c['payload']);rows=full['statistiska_ramar']['innehall']
            if duplicate:rows[1]=copy.deepcopy(rows[0])
            else:rows.pop()
            with self.assertRaisesRegex(ValueError,'coverage'):
                build(full,c['source_profile']['selected_components'])

    def test_unknown_source_row_is_retained_whole(self):
        c=self.cases[0];full=copy.deepcopy(c['payload'])
        assignments=copy.deepcopy(c['source_profile']['selected_components'])
        assignments.append({'id':'new_measure','value':{'a':2},'origin':'model_prior_assignment',
                            'unit':'different unit','reference_period':'different time',
                            'additional_boundary':{'note':'Keep this exact unreviewed meaning'}})
        projected=project_components(assignments,2025,precise=True,scope_clarifications=True)
        full['statistiska_ramar']['innehall'].append(projected['items'][-1])
        view,ledger=build(full,assignments)
        self.assertEqual(json.loads(view['statistiska_ramar']['innehall'][-1]),projected['items'][-1])
        self.assertEqual(restore(view,ledger,assignments),full)

    def test_unknown_personality_fields_and_technical_strings_are_not_dropped(self):
        row=next(r for r in self.cases[0]['payload']['statistiska_ramar']['endast_kontroll']
                 if r['id']=='personality_bfas_aspects')
        row={**row,'new_boundary':'An unreviewed scope restriction'}
        text,coverage=statement(row)
        self.assertEqual(json.loads(text),row)
        self.assertEqual(coverage['mode'],'full_unknown_row')
        self.assertEqual(clean_distribution({'coefficient':'An important qualitative qualification'}),
                         {'coefficient':'An important qualitative qualification'})

    def test_changed_view_or_sidecar_rejected(self):
        c=self.cases[0];assignments=c['source_profile']['selected_components']
        view,ledger=build(c['payload'],assignments)
        changed=copy.deepcopy(view)
        changed['statistiska_ramar']['innehall'][0]+=' Changed meaning.'
        with self.assertRaisesRegex(ValueError,'changed'):restore(changed,ledger,assignments)
        changed=copy.deepcopy(ledger);changed['coverage'][0]['section']='endast_kontroll'
        with self.assertRaisesRegex(ValueError,'changed'):restore(view,changed,assignments)


if __name__=='__main__':unittest.main()
