"""Research-only focus/context ablation. Complete population records stay untouched."""
import copy
from experiments.archive import rich_material_sampling as compact
from rich_context import FREQUENCY_IDS, MEMBERSHIP_IDS, HOLIDAY_IDS, VOLUNTEER_IDS

VERSION='focused-life-material-0.1'
ARMS=('whole_person','focus_full','focus_reduced')
SYSTEM=compact.SYSTEM
LIMIT=600
OPTIONAL_ACTIVITY_IDS=frozenset(FREQUENCY_IDS+MEMBERSHIP_IDS+HOLIDAY_IDS+VOLUNTEER_IDS)
FOCI={
    'board_games': {'ids':['som_board_games'],
        'related':['som_friends_socialising','som_digital_games','som_book_reading'],
        'task_sv':'Utveckla material om personens sällskapsspel, inom de givna ramarna.'},
    'archive': {'ids':['som_archive'],
        'related':['som_photography_filming','som_historic_site','som_ancient_monument',
                   'som_museum','som_library','som_crafts','volunteering','volunteering_culture'],
        'task_sv':'Utveckla material om personens arkivbesök, inom de givna ramarna.'},
    'crafts': {'ids':['som_crafts'],
        'related':['som_music_listening','som_friends_socialising','som_reading_to_child'],
        'task_sv':'Utveckla material om personens handarbete eller hantverk, inom de givna ramarna.'},
    'digital_games': {'ids':['som_digital_games'],
        'related':['som_board_games','som_friends_socialising','som_music_listening','som_book_reading','som_exercise'],
        'task_sv':'Utveckla material om personens digitala spel, inom de givna ramarna.'},
}
SCOPE_INSTRUCTION=('Fördjupa just den här delen av personens liv i stället för att sammanfatta hela personen. '
    'Vad du utvecklar inom ämnet får du välja: det kan vara en vana, ett tillfälle eller något annat förenligt. '
    'Övriga uppgifter sätter ramar men behöver inte bli ämnen i stycket. '
    'Underlaget kan vara avgränsat: etablera inte nya återkommande aktiviteter, tillhörigheter eller större '
    'livsförhållanden utanför ämnet. Vanliga konkreta detaljer inom ämnet får utvecklas som fiktion.')


def reduce_items(items,keep_ids):
    """Only omit named competing activity rows, never health/resources/identity etc."""
    return [copy.deepcopy(x) for x in items if x['id'] not in OPTIONAL_ACTIVITY_IDS or x['id'] in keep_ids]


def build(profile,focus,arm):
    if arm not in ARMS or focus not in FOCI:raise ValueError('Unknown focus/condition')
    result=compact.payload(profile,'direct')
    spec=FOCI[focus];rows=result['statistiska_ramar']['items'];byid={r['id']:r for r in rows}
    for ident in spec['ids']:
        if ident not in byid or byid[ident]['value']=='none_in_year':raise ValueError('Focus requires an existing positive activity')
    if arm!='whole_person':
        result['fokus']={'component_ids':spec['ids'],'uppgift':spec['task_sv'],'omfattning':SCOPE_INSTRUCTION}
    keep=set(spec['ids']+spec['related'])
    included={r['id'] for r in rows}
    if arm=='focus_reduced':
        result['statistiska_ramar']['items']=reduce_items(rows,keep)
        included={r['id'] for r in result['statistiska_ramar']['items']}
    receipt={'version':VERSION,'focus':focus,'arm':arm,'focus_ids':spec['ids'],
        'included_ids':sorted(included),'omitted_ids':sorted(set(byid)-included),
        'omission_policy':'Only enumerated other activity/membership/holiday/volunteering rows; all remaining meanings and rules unchanged',
        'population_record_changed':False,'scope_selection':'Four declared diagnostic foci; not a production topic distribution'}
    return result,receipt


def validate(raw):return compact.validate(raw,'direct')
