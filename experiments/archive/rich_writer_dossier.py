"""Research writer view: readable observations checked against source assignments.

Only the statistical frame changes. Fixed life, draft material, selections and
the preferred writing system stay exact. The full original frame is retained
in the audit ledger; an unknown schema is shown whole, never guessed away.
"""
import copy
import hashlib
import json

from rich_context import project_components, VERSION_SCOPE, PERIOD_SV

VERSION = 'readable-statistical-dossier-0.1'
SECTIONS = ('innehall', 'endast_kontroll')
KNOWN = {'id','value','origin','unit','reference_period','reference_year',
         'source_reference_periods','event_age_window','sv','rule_ids',
         'measurement_boundary_sv','measurement_semantics_version','scope','history_scope'}
LABELS = {'unit':'Enhet', 'origin':'Ursprung', 'reference_period':'Måttets tidsfönster',
          'reference_year':'Källår', 'source_reference_periods':'Källornas perioder',
          'event_age_window':'Åldersintervall', 'history_scope':'Observerad historik',
          'measurement_semantics_version':'Måttdefinitionens version'}
TECHNICAL = {'population_model_sha256','target_weights_sha256','coefficient_sha256',
             'mapping_sha256','occupation_model_sha256','fixed_record_sha256',
             'coefficient','strength','parameter_seed','target_probability','alpha','beta',
             'z_mean_in_group','z_variance_in_group','expected_probability',
             'probability_at_accepted_domains','proposals','cell_and_group','conditioning_cell'}
PERSONALITY = {'personality_big_five','personality_bfas_aspects'}
PERSONALITY_KEYS = {'id','label_sv','value','value_sv','origin','unit','reference_period',
                    'source_ids','reference_year','editable','distribution','notes','projection'}


def compact(value):
    return json.dumps(value,ensure_ascii=False,separators=(',',':'),allow_nan=False)


def digest(value):
    return hashlib.sha256(compact(value).encode()).hexdigest()


def clean_distribution(value, path='', removed=None):
    """Remove only enumerated numerical/hash receipts; keep every assumption."""
    if removed is None:removed=[]
    if isinstance(value, dict):
        out={}
        for key,item in value.items():
            where=path+'/'+key
            # Numeric receipts/cell coordinates only. Unexpected textual meaning
            # in a familiar key is kept, not silently treated as a coefficient.
            removable=(key.endswith('_sha256') and key in TECHNICAL and
                       isinstance(item,str) and len(item)==64) or (
                       key in TECHNICAL and (item is None or type(item) in (int,float))) or (
                       key in ('cell_and_group','conditioning_cell') and
                       isinstance(item,list) and len(item)==2 and all(isinstance(x,str) for x in item))
            if removable:
                removed.append({'path':where,'value':copy.deepcopy(item)})
            else:
                out[key]=clean_distribution(item,where,removed)
        return out
    if isinstance(value,list):
        return [clean_distribution(x,path+'/'+str(i),removed) for i,x in enumerate(value)]
    return copy.deepcopy(value)


def statement(row):
    ident=row['id']
    if row.get('projection')=='full_assignment_fallback':
        if (ident in PERSONALITY and set(row)<=PERSONALITY_KEYS and
                isinstance(row.get('distribution'),dict) and
                set(row['distribution'])=={'kind','conditioning'}):
            removed=[]
            result=copy.deepcopy(row)
            result['distribution']=clean_distribution(row['distribution'],removed=removed)
            return compact(result), {'mode':'personality_receipts_separated','removed':removed}
        return compact(row), {'mode':'full_unknown_row','removed':[]}
    if not set(row)<=KNOWN or not isinstance(row.get('sv'),str):
        return compact(row), {'mode':'full_unknown_row','removed':[]}
    lines=['['+ident+'] '+row['sv']]
    # These defaults are explicitly stated once in the frame, never inferred
    # from name, value, age or another row.
    for key,default in (('unit','person'),('origin','empirical_assignment')):
        if row[key]!=default:lines.append(LABELS[key]+': '+str(row[key]))
    period=PERIOD_SV.get(row['reference_period'])
    redundant_period=bool(period and period.lower() in row['sv'].lower())
    if not redundant_period:lines.append(LABELS['reference_period']+': '+row['reference_period'])
    for key in ('reference_year','source_reference_periods','event_age_window',
                'history_scope','measurement_semantics_version'):
        if key in row:lines.append(LABELS[key]+': '+compact(row[key]))
    for key in ('measurement_boundary_sv','scope'):
        if key in row:lines.append(row[key])
    lines.append('Definitioner: '+', '.join(row['rule_ids']))
    return '\n'.join(lines), {'mode':'reviewed_statement','value_rendered_by':'rich_context',
                              'period_already_in_statement':redundant_period,'removed':[]}


def build(full, assignments):
    frame=full['statistiska_ramar']
    if frame.get('version')!=VERSION_SCOPE:
        raise ValueError('Readable dossier requires the reviewed scoped context version')
    expected=project_components(assignments,frame.get('persona_reference_year'),
                                precise=True,scope_clarifications=True)
    by_id={r['id']:r for r in expected.pop('items')}
    actual=[r for part in SECTIONS for r in frame[part]]
    if len(actual)!=len(by_id) or {r['id'] for r in actual}!=set(by_id):
        raise ValueError('Statistical row coverage differs from source assignments')
    if any(row!=by_id[row['id']] for row in actual):
        raise ValueError('Statistical meaning differs from reviewed source projection')
    if {k:v for k,v in frame.items() if k not in SECTIONS}!=expected:
        raise ValueError('Shared rules or scope differ from source projection')
    view={k:copy.deepcopy(v) for k,v in frame.items() if k not in SECTIONS}
    view['lasnyckel']=('Varje uppgift gäller personen (person) och har ursprung '
        'empirical_assignment om en annan enhet eller ett annat ursprung inte anges på raden. '
        'Texten efter hakparentesen anger det tilldelade värdet. Definitioner hänvisar till '
        'shared_rules. Källår är källmetadata, inte händelseår i livet. endast_kontroll är '
        'tysta begränsningar; gör inte frånvaro till meningar i porträttet.')
    coverage=[]
    for part in SECTIONS:
        view[part]=[]
        for row in frame[part]:
            text,record=statement(row)
            view[part].append(text)
            coverage.append({'id':row['id'],'section':part,'source_sha256':digest(row),
                             'rendered_sha256':digest(text),**record})
    result=copy.deepcopy(full)
    result['statistiska_ramar']=view
    ledger={'version':VERSION,'source_payload_sha256':digest(full),
            'source_assignments_sha256':digest(assignments),'dossier_sha256':digest(result),
            'original_frame':copy.deepcopy(frame),'coverage':coverage}
    return result,ledger


def restore(dossier, ledger, assignments):
    if ledger.get('version')!=VERSION or digest(assignments)!=ledger['source_assignments_sha256']:
        raise ValueError('Dossier source/version differs')
    original=copy.deepcopy(dossier)
    original['statistiska_ramar']=copy.deepcopy(ledger['original_frame'])
    rebuilt,expected=build(original,assignments)
    if rebuilt!=dossier or expected!=ledger:
        raise ValueError('Dossier or semantic coverage ledger changed')
    return original
