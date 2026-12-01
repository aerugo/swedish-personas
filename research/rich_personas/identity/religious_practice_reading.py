"""Persist the Codex-authored full-portrait reading, with exact quote checks.

This is a reproducible evidence attachment, not an automatic literary assessor.
"""
import ast
import hashlib
import json
from pathlib import Path
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[3]
RUN = ROOT / 'artifacts/rich/religious_practice30_pilot'
EXPORT = ROOT / 'artifacts/rich/religious_practice30_pilot_export'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n')


def main():
    profiles = [json.loads(line) for line in (RUN / 'profiles.jsonl').read_text().splitlines()]
    by_name = {p['base']['name']: p for p in profiles}
    evidence = []

    def quote(name, pointer, text, kind):
        p = by_name[name]
        value = p
        for key in pointer.strip('/').split('/'):
            value = value[int(key)] if isinstance(value, list) else value[key]
        assert text in value, (name, pointer, text)
        evidence.append({'id': p['id'], 'jsonl_line_1based': profiles.index(p) + 1,
                         'pointer': pointer, 'quote': text, 'kind': kind})

    quote('Claes Gillberg', '/texts/persona', 'taklyften ska manövreras', 'concrete_work')
    quote('Claes Gillberg', '/texts/cultural_background', 'en tungstämplad erfarenhet', 'awkward_swedish')
    quote('Claes Gillberg', '/texts/cultural_background', 'Men det finns en motståndskraft i honom', 'reassuring_interpretation')
    quote('Claes Gillberg', '/texts/healthcare_persona', 'upplever inte av svåra sömnbesvär', 'clear_language_error')
    quote('Claes Gillberg', '/texts/healthcare_persona', 'besöken i kyrkan är sällsynta och sker mer sällan än en gång i månaden', 'frequency_preserved_window_omitted')
    quote('Claes Gillberg', '/life_record/details/7/text', 'Claes och hustrun Karin brukar ta fram ett brädspel någon gång i månaden', 'relationship_detail_lost')
    quote('Claes Gillberg', '/life_record/details/14/text', 'Claes läser ibland högt för sina barnbarn', 'relationship_action_preserved_in_prose')
    quote('Claes Gillberg', '/texts/skills_and_expertise', 'läser högt för sina barnbarn', 'relationship_action_retained_but_praised')
    quote('Claes Gillberg', '/texts/culinary_persona', 'ett glas vin till middagen tillsammans med Karin', 'relationship_detail_retained')
    quote('Jonas Said', '/life_record/details/5/text', 'även om han sällan går på formella gudstjänster', 'frequency_precision_lost_in_life_stage')
    quote('Jonas Said', '/texts/persona', 'även om den sällan tar sig uttryck i formella kyrkobesök', 'frequency_precision_lost_in_prose')
    quote('Jonas Said', '/texts/cultural_background', 'både hans egen dotter och sambons två barn', 'family_distinction_retained')
    quote('Jonas Said', '/texts/professional_persona', 'kofot och slägga', 'concrete_work')
    quote('Jonas Said', '/texts/career_goals_and_ambitions', 'upprätthålla den balans han funnit', 'generic_goal')
    quote('Jonas Said', '/texts/culinary_persona', 'en familjär atmosfär', 'generic_food_field')
    quote('Jonas Said', '/texts/healthcare_persona', 'Han lever ett hälsosamt liv utan tobak', 'absence_becomes_global_health_praise')
    quote('Jonas Said', '/texts/sports_persona', 'medan andra prioriteringar tagit över', 'unestablished_reason_for_nonuse')

    claes = by_name['Claes Gillberg']
    orientation = next(a for a in claes['selected_components'] if a['id'] == 'sexual_orientation_self_description')
    priority = next(a for a in claes['narrative_selection']['anchors']['candidates'] if a['id'] == orientation['id'])
    assert orientation['value'] == 'uncertain' and priority['inclusion_probability'] == 0
    assert priority['narrative_exclusion_reason'] == 'missing_state_is_constraint_only'
    assert all('brädspel' not in text.lower() for text in claes['texts'].values())

    readings = {
        'profiles_jsonl_sha256': sha(RUN / 'profiles.jsonl'),
        'summary': 'Den nya frekvensfördelningen fungerar i sampling och export. Två fullständiga porträtt har genererats, men försöket visar inte bättre prosa. Källprecision, konkreta relationer och naturlig svenska behöver fortfarande förbättras.',
        'scope': 'Codex har läst samtliga 22 textfält och fyra listor mot livsunderlag, komponenter och stilreferenser. Detta är en modellbaserad redaktionell bedömning, inte en oberoende mänsklig granskning eller ett statistiskt kvalitetstest. Inga texter har skrivits om efter läsningen.',
        'findings': [
            {'title': 'Två fall, inte ett representativt urval.', 'description': 'Den fasta poolen innehöll ingen person 18–65 år med minst månatligt deltagande. Claes och Jonas är de första kvalificerade fallen i de två andra grupperna. Inget nytt urval gjordes för att fylla den saknade gruppen.'},
            {'title': 'Statistiken har tydligare innebörd.', 'description': 'Ett enda frekvensutfall ger även det förenliga månadsutfallet. Källa, tolv månaders referensperiod och skillnaden mot tidigare källa följer med till export. Ingen ny koppling till personlighet eller samfund har antagits.'},
            {'title': 'Claes: frekvensen finns kvar.', 'description': 'Texten behåller mer sällan än månatliga besök, men tappar referensåret. Hans tro och kyrkomedlemskap får stå kvar trots att han inte identifierar sig med någon religion; ingen automatisk ändring av de ovanliga uppgifterna gjordes.'},
            {'title': 'Jonas: precision försvinner före skrivningen.', 'description': 'Inga besök under det senaste året blir redan i livsunderlaget ”sällan”, vilket återkommer i porträttet. Detta är förlust av det uppmätta tidsfönstret, inte bevis för att en person aldrig kan ha gått i kyrkan tidigare. Uteblivna besök behöver normalt inte nämnas alls.'},
            {'title': 'Familjeuppgifter kan bevaras.', 'description': 'Jonas har ett eget registrerat barn och minst tre hemmaboende barn. Den fiktiva familjen konkretiseras till hans dotter och sambons två barn, och den skillnaden överlever skrivningen. Släktskapens detaljer och åldrar är fiktion; statistiken belägger inte just denna styvfamilj.'},
            {'title': 'Men en vardagsrelation försvinner.', 'description': 'Claes månatliga brädspel med Karin finns i livsunderlaget men försvinner ur alla elva fält. Högläsning för barnbarnen och middagen med Karin finns kvar. Alla detaljer behöver inte tas med, men bortfallet jämfört med det generiska berömmet är ett redaktionellt problem.'},
            {'title': 'Svenskan och den positiva inramningen räcker inte.', 'description': '”En tungstämplad erfarenhet” är svårbegripligt, och ”upplever inte av” är fel svenska. Motståndskraft, balans, stabilitet och sociala ventiler återkommer som berättarens förklaringar. Det är inte ett krav att ta bort all värme, men den föredragna referensens konkreta handlingar är starkare.'},
            {'title': 'Arbetsdetaljer ger viss stadga.', 'description': 'Taklyft, vätskelistor, lister, köksmoduler och timrapportering är konkreta. Jonas snickeri är hans samplade yrke, inte i sig ett exempel på modellens standardhobby. Claes får däremot åter trätäljning som utveckling av det breda hantverksmåttet; två fall kan inte mäta hur överrepresenterat det är.'},
            {'title': 'Mat och framtid förblir generiska.', 'description': 'Jonas matfält beskriver en familjär atmosfär utan en viss maträtt eller handling. Bådas framtidsfält kretsar kring att upprätthålla balans. Jämförelsen med Fredriks fisk i ugn och Julias pannkakor visar den kvarstående skillnaden i konkret personteckning; dessa detaljer ska inte kopieras till andra personer.'},
            {'title': 'Frånvarosvar tar fortfarande plats.', 'description': 'Jonas rökfrihet och nykterhet blir ett allmänt påstående om ett hälsosamt liv. Båtarnas uteblivna användning får förklaringen att andra prioriteringar tagit över. Det senare kan vara tillåten fiktion, men det följer inte av måttet och behöver inte förklara frånvaron.'},
            {'title': 'En separat, konkret urvalsbugg hittades.', 'description': 'Claes svar ”osäker” om sexuell läggning finns kvar i komponenterna men klassas som saknad uppgift av prioriteringen. FHM tabell 3 redovisar det som en svarskategori. Korrigering ska skilja självbeskriven osäkerhet från databortfall, med varierad inkludering och utan påtvingad identitetsberättelse. Pilotens frysta urval har inte ändrats.'},
            {'title': 'Ingen kvalitetsacceptans.', 'description': 'Alla elva fält, listor, tio personlighetsaspekter och arbetsprofiler finns i exporten. Det tekniska resultatet gör inte dessa porträtt till en accepterad ny stil. Ingen automatisk litterär omskrivning eller ändrad kopplingsstyrka har lagts till.'},
        ],
        'quoted_evidence': evidence,
        'selection_semantics_issue': {
            'id': claes['id'], 'component_id': orientation['id'], 'sampled_value': orientation['value'],
            'raw_percent': orientation['distribution']['raw_percent']['uncertain'],
            'priority_receipt': priority,
            'source': 'https://www.folkhalsomyndigheten.se/publikationer-och-material/publikationsarkiv/s/sexuell-och-reproduktiv-halsa-och-rattigheter-srhr-i-sverige-2024/?pub=158186',
            'source_locator': 'Table 3; men 1.8%, CI 1.4–2.3; not an age-specific estimate',
            'status': 'Verified source/selection distinction; correction pending a versioned policy and replay tests',
        },
        'reference_files': {
            name: sha(ROOT / name) for name in (
                'research/rich_personas/methods/user_style_target_fredrik.json',
                'artifacts/rich/gemma_styleguide_v1_8k/profiles.jsonl')
        },
        'disposition': {'integration_verified': True, 'literary_advancement_established': False,
                        'population_certified': False, 'source_monthly_discrepancy_resolved': False},
    }
    write(RUN / 'editorial_reading.json', readings)

    exported = {row['uuid']: row for row in pq.read_table(EXPORT).to_pylist()}
    sidecar_path = Path(str(EXPORT) + '_rich_profiles.jsonl')
    sidecars = {row['uuid']: row for row in map(json.loads, sidecar_path.read_text().splitlines())}
    assert set(exported) == set(sidecars) == {p['id'] for p in profiles}
    for p in profiles:
        row = exported[p['id']]
        assert sidecars[p['id']]['profile'] == p
        for field, text in p['texts'].items():
            assert row[field] == text
        for field in ('skills_and_expertise_list', 'hobbies_and_interests_list'):
            # Legacy wide exports store list repr strings; rich sidecars retain arrays.
            assert ast.literal_eval(row[field]) == p[field]
    write(RUN / 'export_verification.json', {
        'rows': len(exported), 'text_fields_exact': sum(len(p['texts']) for p in profiles),
        'lists_exact': 2 * len(profiles), 'complete_sidecars_exact': len(sidecars),
        'parquet_sha256': sha(EXPORT), 'sidecar_sha256': sha(sidecar_path),
        'profiles_sha256': sha(RUN / 'profiles.jsonl'), 'quote_checks': len(evidence),
        'status': 'development_unaccepted',
    })
    print(json.dumps({'quote_checks': len(evidence), 'exported_rows': len(exported), 'status': 'verified'}))


if __name__ == '__main__':
    main()
