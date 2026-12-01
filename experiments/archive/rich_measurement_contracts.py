"""Opt-in, source-scoped measurement types for life/writer inputs.

No sampling or prose editing occurs here. Existing observations and their rules
remain exact. The extra contract distinguishes what was assigned from compatible
fiction; it is not an automatic factuality judge. Unknown source/state/window
combinations are left alone and reported, never interpreted by label matching.
"""
import copy

VERSION = 'typed-measurement-contracts-0.1'
KEY = 'measurement_contract'
SOURCE_SCOPES = {
    'som_book_reading': (['som_culture_2025'], 2025),
    'ulf_E218': (['scb_economy_expanded'], 2025),
    'alcohol_use_and_screen': (['can_vok_2025'], 2025),
    'church_of_sweden_membership': (['church_members_2025'], 2025),
    'health_good_general_health': (['fhm_health_report_2024'], 2024),
    'household_person_position': (['scb_household_position'], None),
}
FREQUENCY = {
    'at_least_weekly': 'läser i en bok minst någon gång varje vecka',
    'monthly_less_than_weekly': 'läser i en bok minst någon gång varje månad men mer sällan än varje vecka',
    'quarterly_less_than_monthly': 'läser i en bok minst någon gång varje kvartal men mer sällan än varje månad',
    'yearly_less_than_quarterly': 'läser i en bok någon gång under året men mer sällan än varje kvartal',
    'none_in_year': 'har inte läst i någon bok under perioden',
}


def contract(assignment):
    """Return a reviewed semantic contract or None, without choosing a new fact."""
    from rich_context import _matches_contract
    ident = assignment.get('id')
    if ident not in SOURCE_SCOPES:
        return None
    sources, year = SOURCE_SCOPES[ident]
    if (assignment.get('source_ids') != sources or assignment.get('reference_year') != year
            or not _matches_contract(assignment)):
        return None
    v = assignment['value']
    if ident == 'som_book_reading':
        result = {
            'kind': 'activity_occurrence_frequency',
            'assigned_sv': FREQUENCY[v] + ' under de senaste tolv månaderna.',
            'unmeasured': ['books_completed', 'format', 'genre', 'reason_for_reading'],
            'fiction_scope_sv': 'Titel, lässituation och egna reaktioner får hittas på inom frekvensen. '
                'Ett antal färdiglästa böcker är ett separat fiktivt val, inte översättningen av frekvenssvaret.',
        }
    elif ident == 'ulf_E218':
        result = {
            'kind': 'specific_affordability_barrier',
            'barrier_reported': v == 'yes',
            'assigned_sv': ('Har inte råd att ersätta slitna kläder med nya.' if v == 'yes' else
                'Uppger inte kostnadshindret att ersätta slitna kläder med nya.'),
            'unmeasured': ['income', 'shopping_preferences', 'wardrobe_renewal', 'overall_financial_ease'],
            'fiction_scope_sv': 'Ett konkret plagg, en lagning eller annan förenlig vardag får utvecklas. '
                'Ett tilldelat kostnadshinder får inte bytas mot att personen hellre sparar eller avstår från lyx.',
        }
    elif ident == 'alcohol_use_and_screen':
        result = {
            'kind': 'past_year_use_and_self_report_screen',
            'past_year_use': v != 'no_use',
            'unmeasured': ['earlier_use', 'decision_to_change', 'motive', 'experienced_benefit', 'quantity'],
            'fiction_scope_sv': 'En måltid eller annan förenlig situation får utvecklas. Motiv och upplevda '
                'följder är självständiga fiktiva val. Inget bruk under året innebär inte att personen har slutat '
                'dricka eller blivit piggare. Ett negativt brukssvar kan förbli en tyst gräns.',
        }
    elif ident == 'church_of_sweden_membership':
        result = {
            'kind': 'individual_membership_state',
            'subject': 'focal_person_only',
            'member': v == 'yes',
            'unmeasured': ['family_membership', 'membership_transition', 'baptism', 'practice', 'commitment'],
            'fiction_scope_sv': 'Förenliga personliga minnen och sammanhang får utvecklas. Dop, utträde och '
                'andra familjemedlemmars tro är då nya fiktiva uppgifter, inte innebörden av medlemsvärdet. '
                'Ett medlemsvärde behöver inte berättas ut.',
        }
    elif ident == 'health_good_general_health':
        result = {
            'kind': 'self_rated_health_group',
            'assigned_answer_set': ['bra', 'mycket bra'] if v == 'meets_measure' else ['någorlunda', 'dålig', 'mycket dålig'],
            'unmeasured': ['specific_answer_within_group', 'disease_absence', 'care_quality', 'cause'],
            'fiction_scope_sv': 'Förenliga vardagliga handlingar får utvecklas. Gruppen fastställer inte '
                'att personen är frisk eller sjuk, får rätt vård eller saknar besvär. Enskilt svar inom gruppen '
                'är inte valt. Frånvaro av andra tilldelade hälsomått är inte en friskförklaring.',
        }
    else:
        result = {
            'kind': 'registered_household_position',
            'classification': copy.deepcopy(v),
            'unmeasured': ['emotional_closeness', 'relationship_motive', 'nonresident_partner_location'],
            'fiction_scope_sv': 'Behåll separat civilstånd och relationsstatus. En person i barnställning '
                'kan vara vuxen. Utveckla förenliga boende- och kontaktförhållanden som fiktion; '
                'registerpositionen förklarar inte i sig känslor, familjenärhet eller varför någon bor där.',
        }
    result['version'] = VERSION
    return result


def annotate(projection, assignments):
    """Annotate the existing life projection or partitioned writer frame.

    IDs, values, order, periods, source rules, fallback rows and narrative
    partitions are retained. No common/silent observation is promoted to prose.
    Returns (new_projection, receipt). Reapplication is rejected to avoid silently
    changing archived inputs. Removing our keys reconstructs the original.
    """
    if 'measurement_contract_version' in projection:
        raise ValueError('Measurement contracts already applied')
    partitions = ['items'] if 'items' in projection else ['innehall', 'endast_kontroll']
    if any(not isinstance(projection.get(k), list) for k in partitions):
        raise ValueError('Unsupported measurement projection')
    source = {}
    for a in assignments:
        if not isinstance(a.get('id'), str) or not a['id'] or a['id'] in source:
            raise ValueError('Assignment IDs must be nonempty and unique')
        source[a['id']] = a
    rows = [r for k in partitions for r in projection[k]]
    if len(rows) != len(source) or {r.get('id') for r in rows} != set(source):
        raise ValueError('Projection must contain every assignment exactly once')
    result = copy.deepcopy(projection)
    receipt = {'version':VERSION, 'applied':[], 'not_reviewed':[], 'source_or_projection_mismatch':[]}
    for part in partitions:
        for row in result[part]:
            ident = row['id']
            if KEY in row:
                raise ValueError('Input already contains a measurement contract')
            a = source[ident]
            # Do not enrich a stale or tampered projection of a real assignment.
            for key in ['value','origin','unit','reference_period']:
                if type(row.get(key)) is not type(a.get(key)) or row.get(key) != a.get(key):
                    raise ValueError('Projection disagrees with assignment: ' + ident + '.' + key)
            if ident not in SOURCE_SCOPES:
                receipt['not_reviewed'].append(ident)
                continue
            meaning = contract(a)
            if meaning is None or row.get('projection') == 'full_assignment_fallback':
                receipt['source_or_projection_mismatch'].append(ident)
                continue
            row[KEY] = meaning
            receipt['applied'].append(ident)
    result['measurement_contract_version'] = VERSION
    return result, receipt


def remove(projection):
    """Recover the exact pre-annotation frame (not authenticate its contents)."""
    if projection.get('measurement_contract_version') != VERSION:
        raise ValueError('Unknown measurement contract version')
    result = copy.deepcopy(projection)
    del result['measurement_contract_version']
    partitions = ['items'] if 'items' in result else ['innehall', 'endast_kontroll']
    for part in partitions:
        for row in result[part]:
            row.pop(KEY, None)
    return result
