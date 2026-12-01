"""Bounded Swedish health, ordinary substance behaviour and victimization adapter.

This module never draws a crime or health problem as a required narrative topic.
It preserves existing base-health observations and records unidentified joints.
No network access or third-party dependencies.
"""
import copy
import hashlib
import json
import math
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VERSION = 'rich-health-crime-0.3'
EVIDENCE = 'research/rich_personas/health_crime/findings.json'
# CAN report 242, pp. 49 and 56, classifies nine past-year self-reported
# answers. A PGSI band is not a finding about clinical diagnosis status.
# This marker applies only to newly sampled assignments. Archived assignments
# and their rendered priority plans retain their original presentation.
PGSI_SEMANTICS_VERSION = 'pgsi-screening-scope-0.1'
PGSI_VALUE_LABELS = {
    'no_gambling': 'har inte spelat om pengar under de senaste tolv månaderna',
    'gambling_score_zero': 'har spelat om pengar under året utan poäng på PGSI-skalan',
    'pgsi_1_2': 'har spelat om pengar och svaren ger PGSI 1–2, viss risk för spelproblem enligt screeningen',
    'pgsi_3_7': 'har spelat om pengar och svaren ger PGSI 3–7, förhöjd risk för spelproblem enligt screeningen',
    'pgsi_8_plus': 'har spelat om pengar och svaren ger PGSI 8 eller mer, spelproblem enligt screeningen',
}
PGSI_DIAGNOSIS_SCOPE = (
    'PGSI anger en screeningklass utifrån självrapporterade svar under de senaste tolv månaderna. '
    'Klinisk diagnosstatus är inte tilldelad: måttet fastställer varken att personen har eller saknar en diagnos. '
    'En viss risknivå får inte bli ett påstående om att spelandet saknar problem eller ekonomiska följder. '
    'Vilka enskilda svar som gav poäng är inte valda; inga bestämda följder behöver uppfinnas.'
)
NARRATIVE_POLICY = (
    'Måttet är ett möjligt biografiskt underlag, inte ett obligatoriskt ämne. '
    'Ingen hälsobrist, diagnos, brottshistoria, tragedi eller lycklig upplösning krävs. '
    'Bevara frågans tidsperiod och betydelse; okända uppgifter är inte negativa svar.'
)
SEX_MAP = {'Kvinna':'Kvinnor', 'Kvinnor':'Kvinnor', 'female':'Kvinnor', 'woman':'Kvinnor', '2':'Kvinnor',
           'Man':'Män', 'Män':'Män', 'male':'Män', 'man':'Män', '1':'Män', 'Alla':'Alla', 'Totalt':'Alla'}
SPECS = (
    ('health_sleep_severity', 'Sömn enligt självrapport', 'health_mental_symptoms', 16, None, 'current self-report', 'sleep'),
    ('health_anxiety_severity', 'Ängslan, oro eller ångest enligt självrapport', 'health_mental_symptoms', 16, None, 'current self-report', 'anxiety'),
    ('health_stress_severity', 'Stress enligt självrapport', 'health_mental_symptoms', 16, None, 'current self-report', 'stress'),
    ('health_depression_doctor_history', 'Uppgiven depressionsdiagnos av läkare senaste året', 'health_depression_doctor_history', 16, None, 'past 12 months', 'depression'),
    ('health_good_mental_wellbeing', 'Självskattat psykiskt välbefinnande', 'health_good_mental_wellbeing', 16, None, 'past two weeks', 'wellbeing'),
    ('health_good_general_health', 'Självskattat allmänt hälsotillstånd', 'health_good_general_health', 16, None, 'current self-report', 'general'),
    ('health_disability_status', 'Självupplevd funktionsnedsättning och arbetsförmåga', 'health_selfreported_disability', 16, 65, 'current self-report', 'disability'),
    ('alcohol_use_and_screen', 'Alkoholvanor och självrapporterade kriterier', 'alcohol_frequency', 18, 84, 'past 12 months', 'alcohol'),
    ('drug_use_and_screen', 'Narkotikaklassade preparat och självrapporterade kriterier', 'drug_use_pattern', 18, 84, 'past 12 months', 'drugs'),
    ('smoking_current', 'Nuvarande rökvanor', 'smoking_history', 18, 84, 'current self-report', 'smoking'),
    ('snus_current', 'Nuvarande snusvanor', 'snus_history', 18, 84, 'current self-report', 'snus'),
    ('vaping_current', 'Nuvarande vejpvanor', 'vaping_history', 18, 84, 'current self-report', 'vaping'),
    ('gambling_participation_and_risk', 'Spel om pengar och PGSI-svar', 'gambling_participation_and_risk', 18, 84, 'past 12 months', 'gambling'),
    ('crime_person_victimization', 'Självrapporterad utsatthet för personbrott', 'crime_person_victimization', 16, 84, 'calendar year 2025', 'victimization'),
)
BASE_OVERLAP = {
    'sleep': {'Sömnbesvär', 'Svåra sömnbesvär', 'Lätta sömnbesvär'},
    'anxiety': {'Ängslan, oro eller ångest', 'Svår ängslan, oro eller ångest', 'Lätt ängslan, oro eller ångest'},
    'stress': {'Stressad', 'Mycket stressad'},
    'depression': {'Diagnosen depression av läkare'},
    'wellbeing': {'Gott psykiskt välbefinnande'},
}


def percent(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or not 0 <= value <= 100:
        raise ValueError('missing, suppressed or invalid percentage; not zero-imputed')
    return float(value)


def bounds(label):
    match = re.search(r'(\d+)\s*[-–]\s*(\d*)', str(label))
    if not match:
        raise ValueError('unrecognized age band: ' + str(label))
    return int(match[1]), int(match[2]) if match[2] else None


def within(age, label):
    try:
        lo, hi = bounds(label)
        return lo <= age and (hi is None or age <= hi)
    except ValueError:
        return False


def probabilities(weights):
    checked = {k: percent(v) for k, v in weights.items()}
    total = sum(checked.values())
    if not total or abs(total - 100) > .11:
        raise ValueError('categorical percentages do not sum to 100 within rounding tolerance')
    return {k: v / total for k, v in checked.items()}


def select_cell(records, age, sex, condition=None, age_optional=False):
    candidates = [r for r in records if SEX_MAP.get(r.get('sex')) == sex
                  and (condition is None or r.get('condition') == condition)
                  and (within(age, r.get('age_band')) or (age_optional and 'age_band' not in r))]
    if not candidates:
        raise ValueError('no measured age/sex cell; extrapolation disabled')
    candidates.sort(key=lambda r: (bounds(r['age_band'])[1] or 125) - bounds(r['age_band'])[0] if 'age_band' in r else 999)
    return copy.deepcopy(candidates[0])


def base_health_context(base):
    """Clarify immutable base observations without inventing missing conditions."""
    result=[]
    for source in base.get('grounded_dossier',{}).get('assignments',[]):
        if source.get('attribute')!='health_self_report':continue
        a=copy.deepcopy(source)
        a['origin']='empirical_assignment_reused_from_base'
        a['measurement_note']='Only this self-reported endpoint is observed. A negative outcome does not establish general good health or absence of related symptoms.'
        if a.get('indicator')=='Diagnosen depression av läkare':
            a['reference_period']='past 12 months'
            a['measurement_note']='Reported doctor diagnosis of depression during the past 12 months; not lifetime diagnosis, not necessarily first diagnosis, and not a current clinical reassessment.'
        elif a.get('indicator') in ('Svåra sömnbesvär','Svår ängslan, oro eller ångest'):
            a['reference_period']='current self-report'
            a['measurement_note']='Severe symptom threshold only; a negative outcome can include light symptoms. This is not a diagnosis or a duration estimate.'
        result.append(a)
    return result


class HealthCrimeSampler:
    def __init__(self, root=ROOT, findings=None):
        self.root = Path(root)
        path = self.root / EVIDENCE
        if findings is None:
            content = path.read_bytes()
            self.findings = json.loads(content)
        else:
            self.findings = copy.deepcopy(findings)
            content = json.dumps(findings, ensure_ascii=False, sort_keys=True).encode()
        self.input_hashes = {EVIDENCE: hashlib.sha256(content).hexdigest(),
                             'src/rich_health_crime.py': hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
        self.sources = {s['id']: copy.deepcopy(s) for s in self.findings['sources']}
        self.evidence = {c['id']: c for c in self.findings['components']}
        self.can = {str(t['table']): t for c in self.findings['components'] for t in c.get('evidence_tables', []) if 'table' in t}
        self.components = []
        for cid, label, family, lo, hi, period, kind in SPECS:
            row = self.evidence[family]
            families = [family]
            if kind == 'disability': families.append('health_disability_work_capacity')
            if kind == 'alcohol': families.append('alcohol_disorder_screen')
            if kind == 'drugs': families.append('drug_disorder_screen')
            self.components.append({'id': cid, 'label_sv': label, 'adapter': VERSION, 'enabled': True,
                'domain': 'victimization' if kind == 'victimization' else 'health_behaviour',
                'source_ids': list(dict.fromkeys(s for f in families for s in self.evidence[f]['source_ids'])),
                'research_families': families, 'eligible_population': {'minimum_age':lo, 'maximum_age':hi},
                'reference_period': period, 'unit':'person', 'kind':kind,
                'narrative_policy':NARRATIVE_POLICY,
                'notes':list(dict.fromkeys(n for f in families for n in self.evidence[f].get('hazards', [])))})

    def registry_metadata(self):
        """External-module metadata; do not feed these specs to sample_components."""
        return {'version':VERSION, 'components':copy.deepcopy(self.components),
                'source_ids':list(self.sources), 'base_health_policy':'reuse_without_redraw'}

    def _can_cell(self, table, age, sex):
        rows = self.can[str(table)]['cells']
        selected = [r for r in rows if str(r.get('subgroup','')).strip() == sex and within(age, r.get('group'))]
        if len(selected) != 1:
            raise ValueError('no unique CAN age/self-described-sex cell in table ' + str(table))
        cell = copy.deepcopy(selected[0])
        if cell.get('quarantine') or cell.get('unit') != 'percent':
            raise ValueError('quarantined or non-percentage CAN cell')
        percent(cell.get('value'))
        cell['table'] = str(table)
        return cell

    def _records(self, family, age, sex, condition=None, age_optional=False):
        return select_cell(self.evidence[family]['records'], age, sex, condition, age_optional)

    def distribution(self, component, age, sex):
        """Return explicit states and provenance; failures remain unavailable."""
        kind = component['kind']
        cells, notes = [], []
        basis = 'direct_published_percentage'
        family = component['research_families'][0]
        if kind in ('sleep','anxiety','stress'):
            definitions = {
                'sleep':('Sömnbesvär','Lätta sömnbesvär','Svåra sömnbesvär'),
                'anxiety':('Ängslan, oro eller ångest','Lätt ängslan, oro eller ångest','Svår ängslan, oro eller ångest'),
                'stress':('Stressad',None,'Mycket stressad')}
            total, light, severe = definitions[kind]
            ctotal = self._records(family,age,sex,total); csevere = self._records(family,age,sex,severe)
            cells = [ctotal,csevere]
            positive, high = percent(ctotal['percent']), percent(csevere['percent'])
            if light:
                clight = self._records(family,age,sex,light); cells.append(clight)
                mid = percent(clight['percent'])
                if abs(mid + high - positive) > .11: raise ValueError('severity rows do not reconcile')
            else:
                mid = percent(positive-high)
            weights = {'below_threshold':100-positive,'lower_severity':mid,'higher_severity':high}
            labels = {'below_threshold':'uppger inte dessa besvär' if kind != 'stress' else 'uppger inte ganska eller mycket stress',
                      'lower_severity':light or 'uppger ganska mycket stress', 'higher_severity':severe}
            basis = 'derived_exclusive_severity_partition'
        elif kind in ('depression','wellbeing','general'):
            cell = self._records(family,age,sex,age_optional=kind=='general'); cells=[cell]
            p=percent(cell['percent']); weights={'meets_measure':p,'does_not_meet_measure':100-p}
            positive = {'depression':'uppger att en läkare diagnosticerat depression under de senaste tolv månaderna',
                        'wellbeing':'självskattningen når gränsen för gott psykiskt välbefinnande de senaste två veckorna',
                        'general':'bedömer sitt allmänna hälsotillstånd som bra eller mycket bra'}
            negative = {'depression':'uppger ingen sådan depressionsdiagnos under de senaste tolv månaderna; tidigare historia är okänd',
                        'wellbeing':'självskattningen når inte denna gräns; det är inte en psykiatrisk diagnos',
                        'general':'väljer inte bra eller mycket bra; kan även ha svarat någorlunda'}
            labels={'meets_measure':positive[kind],'does_not_meet_measure':negative[kind]}
            if kind=='general': notes.append('Sex-only marginal transported across adult ages; not an age-specific general-health estimate.')
        elif kind=='disability':
            disabled = self._records(family,age,sex)
            reduced = self._records('health_disability_work_capacity',age,sex)
            d=percent(disabled['percent']); r=percent(reduced['population_percent_disabled_and_reduced'])
            cells=[disabled,reduced]
            weights={'no_self_reported_disability':100-d,'disability_not_classified_reduced':percent(d-r),'disability_reduced_capacity':r}
            labels={'no_self_reported_disability':'uppger ingen funktionsnedsättning enligt denna fråga',
                    'disability_not_classified_reduced':'uppger funktionsnedsättning men klassificeras inte med nedsatt arbetsförmåga',
                    'disability_reduced_capacity':'uppger funktionsnedsättning och nedsatt arbetsförmåga, utan fastställd grad'}
            basis='derived_joint_partition_from_published_joint_and_total'
        elif kind=='alcohol':
            use, weekly, screen = [self._can_cell(t,age,sex) for t in (3,4,11)]
            u,w,s=[percent(r['value']) for r in (use,weekly,screen)]; cells=[use,weekly,screen]
            if not 0 <= w <= u or s>u or not u: raise ValueError('inconsistent alcohol nested marginals')
            q=s/u
            weights={'no_use':100-u,'less_weekly_below_screen':(u-w)*(1-q),
                     'less_weekly_screen_positive':(u-w)*q,'weekly_below_screen':w*(1-q),'weekly_screen_positive':w*q}
            labels={'no_use':'har inte druckit alkohol under de senaste tolv månaderna; tidigare bruk är okänt',
                    'less_weekly_below_screen':'har druckit alkohol men mer sällan än varje vecka; når inte två självrapporterade DSM-5-kriterier',
                    'less_weekly_screen_positive':'har druckit alkohol mer sällan än varje vecka och uppger minst två DSM-5-kriterier under året; ingen klinisk diagnos fastställs',
                    'weekly_below_screen':'har druckit alkohol minst varje vecka; når inte två självrapporterade DSM-5-kriterier',
                    'weekly_screen_positive':'har druckit alkohol minst varje vecka och uppger minst två DSM-5-kriterier under året; ingen klinisk diagnos fastställs'}
            basis='derived_nested_use_with_unmeasured_frequency_screen_joint'
            notes.append('Model assumption: among past-year drinkers, screen positivity is independent of weekly versus less-weekly use. Marginals preserved; this joint is not empirically identified.')
        elif kind=='drugs':
            use,screen=[self._can_cell(t,age,sex) for t in (14,29)]
            u,s=[percent(r['value']) for r in (use,screen)];cells=[use,screen]
            weights={'no_reported_use':100-u,'use_below_screen':percent(u-s),'use_screen_positive':s}
            labels={'no_reported_use':'uppger inget bruk av de undersökta narkotikaklassade preparaten enligt frågan under året',
                    'use_below_screen':'uppger bruk under året men når inte två självrapporterade DSM-5-kriterier; preparat och frekvens är inte valda',
                    'use_screen_positive':'uppger bruk och minst två DSM-5-kriterier under året; varken klinisk diagnos eller brottsdom fastställs'}
            basis='derived_nested_use_screen_partition'
            notes.append('The use composite excludes medicines used as prescribed; includes non-prescribed or excessive use. No specific substance, conviction or lasting addiction inferred.')
        elif kind in ('smoking','snus','vaping'):
            tables={'smoking':(35,36),'snus':(44,45),'vaping':(58,59)}
            daily,occasionally=[self._can_cell(t,age,sex) for t in tables[kind]]
            d,o=[percent(r['value']) for r in (daily,occasionally)];cells=[daily,occasionally]
            weights={'daily':d,'occasional':o,'not_current':percent(100-d-o)}
            verb={'smoking':'röker','snus':'snusar','vaping':'vejpar'}[kind]
            labels={'daily':verb+' dagligen','occasional':verb+' ibland','not_current':verb+' inte nu; tidigare bruk är inte fastställt'}
            basis='derived_exclusive_current_use_partition'
            notes.append('Former versus never use is deliberately left unknown; no age-specific history is imputed from the national sex-only table.')
        elif kind=='gambling':
            participation=self._can_cell(61,age,sex);cells=[participation]
            table=self.can['64' if sex=='Män' else '65']
            selected=[r for r in table['cells'] if within(age,r['subgroup'])]
            if len(selected)!=4:raise ValueError('missing PGSI age cell')
            values={}
            for r in selected:
                if r.get('quarantine') or r.get('unit')!='percent': raise ValueError('invalid PGSI cell')
                values[re.search(r'\(([^)]+)\)',r['group'])[1]]=percent(r['value'])
                cells.append(dict(r,table=table['table']))
            if abs(sum(values.values())-100)>.11:raise ValueError('PGSI rows do not reconcile')
            play=percent(participation['value']); risk=values['1-2']+values['3-7']+values['8+']
            weights={'no_gambling':100-play,'gambling_score_zero':percent(play-risk),
                     'pgsi_1_2':values['1-2'],'pgsi_3_7':values['3-7'],'pgsi_8_plus':values['8+']}
            labels=copy.deepcopy(PGSI_VALUE_LABELS)
            basis='derived_nested_participation_pgsi_partition'
            notes.append('Combines participation and PGSI tables; small denominator/rounding differences retained in raw cells. Score zero in source includes nonplayers.')
            notes.append(PGSI_DIAGNOSIS_SCOPE)
        elif kind=='victimization':
            table=next(t for t in self.evidence[family]['evidence_tables'] if t['sheet']=='3B.1')
            rows=[r for r in table['records'] if r['group'].startswith(sex+' - ') and within(age,r['group'])]
            if not rows:raise ValueError('no NTU age/sex cell')
            rows.sort(key=lambda r: bounds(r['group'])[1]-bounds(r['group'])[0])
            cell=copy.deepcopy(rows[0]);cell['sheet']=table['sheet'];cells=[cell]
            p=percent(cell['percent']);weights={'reported_victimization':p,'no_reported_victimization':100-p}
            labels={'reported_victimization':'uppger utsatthet för minst en av de åtta undersökta typerna av personbrott under 2025; typ och följder är inte valda',
                    'no_reported_victimization':'uppger ingen sådan utsatthet under 2025; annan eller tidigare utsatthet är okänd'}
            notes.append('Composite: assault, threats, sexual offences, robbery, pickpocketing, sales fraud, card/credit fraud and online violation; excludes harassment. Do not infer a trauma diagnosis, court finding or lifelong history.')
        else:
            raise ValueError('unsupported health/crime component')
        return {'raw_percent':weights, 'probabilities':probabilities(weights), 'states':list(weights),
                'value_labels':labels, 'source_cells':cells, 'probability_basis':basis, 'notes':notes}

    def sample(self, base, rng, existing_assignments=()):
        age=base.get('age')
        if type(age) is not int or not 0<=age<=125:raise ValueError('age must be an integer in 0..125')
        observations=base_health_context(base)
        observed_names={a.get('indicator') for a in observations}
        known={a.get('id'):a for a in existing_assignments}
        registered=SEX_MAP.get(base.get('sex',base.get('registered_sex')))
        gender=known.get('gender_identity_self_description',{}).get('value')
        source_sex=SEX_MAP.get(gender) if gender is not None else registered
        result={'assignments':[], 'unavailable':[], 'assumptions':[
            'Distinct health/behaviour families are independent proposal draws unless their within-family bundle states otherwise; not a measured joint population.',
            'Existing base health observations remain authoritative and are not independently redrawn. Unobserved conditions remain unknown.'],
            'reused_base_health_observations':observations}
        for c in self.components:
            cid,kind=c['id'],c['kind']
            lo,hi=c['eligible_population']['minimum_age'],c['eligible_population']['maximum_age']
            reason=None
            if cid in known:reason='already assigned; no duplicate draw'
            elif age<lo or (hi is not None and age>hi):reason='outside measured age universe'
            elif observed_names & BASE_OVERLAP.get(kind,set()):reason='overlapping immutable base-health observation; no independent redraw or severity inference'
            is_can='can_vok_2025' in c['source_ids']
            sex=source_sex if is_can else registered
            if sex not in ('Män','Kvinnor') and reason is None:reason='no applicable published sex/gender cell; no imputation from identity or name'
            if reason:
                result['unavailable'].append({'id':cid,'reason':reason,'source_ids':c['source_ids']});continue
            try:
                distribution=self.distribution(c,age,sex)
                mapping_note=('CAN self-described gender category used.' if gender is not None else
                              'Explicit approximation: CAN self-described woman/man categories are mapped from registered sex; these measures are not verified equivalent.') if is_can else 'Published women/men category mapped from registered sex; gender identity remains separate.'
                distribution['conditioning']={'age':age,'source_sex_category':sex,'mapping':mapping_note}
                draw=rng.random();cumulative=0;value=None
                for state,p in distribution['probabilities'].items():
                    cumulative+=p
                    if draw<cumulative:value=state;break
                if value is None:value=next(reversed(distribution['probabilities']))
                notes=list(c['notes'])+distribution.pop('notes')+[mapping_note,NARRATIVE_POLICY]
                for sid in c['source_ids']:notes.extend(self.sources[sid].get('limitations',[]))
                labels=distribution.pop('value_labels')
                a={k:copy.deepcopy(c[k]) for k in ('id','label_sv','domain','source_ids','eligible_population','unit','reference_period','narrative_policy')}
                a.update(value=value,value_sv=labels[value],value_labels=labels,origin='empirical_assignment',
                         probability_basis=distribution['probability_basis'],distribution=distribution,draw=draw,
                         reference_year=self.sources[c['source_ids'][0]]['reference_year'],notes=list(dict.fromkeys(notes)))
                if kind == 'gambling':
                    a['measurement_semantics_version'] = PGSI_SEMANTICS_VERSION
                result['assignments'].append(a)
                result['assumptions'].extend(cid+': '+n for n in notes if n.startswith(('Model assumption:','Explicit approximation:','Sex-only marginal')))
            except (ValueError,KeyError,TypeError) as error:
                result['unavailable'].append({'id':cid,'reason':str(error),'source_ids':c['source_ids']})
        return result

    def enrich(self, components, base, rng, *, copy_components=True):
        """Non-mutating extension of an existing components result."""
        result=copy.deepcopy(components) if copy_components else components
        extra=self.sample(base,rng,result.get('assignments',[]))
        for key in ('assignments','unavailable','assumptions'):
            result.setdefault(key,[]).extend(extra[key])
        result['reused_base_health_observations']=extra['reused_base_health_observations']
        return result
