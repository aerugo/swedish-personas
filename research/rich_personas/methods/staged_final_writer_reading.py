"""Complete Codex reading with checked quotes, source paths and cost evidence."""
import json
from pathlib import Path
from staged_final_writer_run import ROOT, ARMS, frozen, read, sha

RUN = ROOT / 'artifacts/rich/gemma_staged_final_pair3'


def main():
    _, cases = frozen(RUN)
    profiles = {arm: {p['id']: p for p in map(json.loads, (RUN / 'arms' / arm / 'profiles.jsonl').read_text().splitlines())} for arm in ARMS}
    names = {c['source_profile']['base']['name']: c['id'] for c in cases}
    findings = []
    def add(title, description, quotes=()):
        refs = []
        for name, arm, field, quote in quotes:
            ident = names[name]
            assert quote in profiles[arm][ident]['texts'][field], (name, arm, field, quote)
            refs.append({'id': ident, 'arm': arm, 'field': field, 'quote': quote})
        findings.append({'title': title, 'description': description, 'references': refs})

    add('Alla sex porträtt är färdiga; inga liv eller valda fakta har ändrats.',
        'Samma 69 livsanteckningar, 64 prioriterade ankare och tio aspekter når båda villkoren. Kandidatens andra anrop får dessutom de fyra färdigskrivna fälten och listorna exakt. Sammansättningen ändrar inga ord. Det visar att försöket genomfördes, inte att texten blev bättre.')
    add('Claes: längre, mer upprepning och starkare psykologisk inramning.',
        'Arbetets handgrepp återkommer i kunskaper, arbetsliv och porträtt. Den osäkra orienteringen finns kvar, men blir en förklaring till ett djup av sårbarhet. De prioriterade brädspelen med Karin eller vänner försvinner helt. Kontrollen är också överdrivet tolkande, men kandidaten ger ingen tydlig helhetsvinst.', [
        ('Claes Gillberg', 'staged', 'skills_and_expertise', 'med vana hantera taklyften'),
        ('Claes Gillberg', 'staged', 'professional_persona', 'med precision styr taklyften'),
        ('Claes Gillberg', 'staged', 'persona', 'ett djup av sårbarhet'),
        ('Claes Gillberg', 'control', 'hobbies_and_interests', 'brädspel med Karin eller bekanta')])
    add('Claes: ett screeningutfall blir ett bredare hälsolöfte.',
        'Mindre än två självrapporterade DSM-5-kriterier säger inte att alkohol saknar negativ effekt på funktion eller hälsa. Det är kandidatens nya utvidgning. Den äldre livsanteckningen har redan en för stark formulering om beroendekriterier; den måste skiljas från det ursprungliga statistiska måttet.', [
        ('Claes Gillberg', 'staged', 'healthcare_persona', 'inte påverkar hans funktion eller hälsa negativt')])
    add('Johan: inget tydligare vardagsliv; båda versionerna räknar fel på giftermålet.',
        'Kandidaten skriver femton år sedan. Kontrollen placerar giftermålet tio år efter arbetsstarten. Den fasta tidslinjen anger arbetsstart vid 24 och giftermål vid 30; Johan är nu 40. Båda avviker från denna fiktiva men etablerade historia. Kandidaten tappar dessutom utbildningen och gör den rapporterade utsattheten till en påfrestning som präglat året.', [
        ('Johan Andersson', 'staged', 'cultural_background', 'för femton år sedan'),
        ('Johan Andersson', 'control', 'cultural_background', 'Tio år efter att han började på massabruket'),
        ('Johan Andersson', 'staged', 'healthcare_persona', 'präglats av en påfrestning'),
        ('Johan Andersson', 'staged', 'persona', 'finner trygghet i det förutsägbara och det noggranna')])
    add('Martin: några intressen blir synligare, men helheten blir inte mer personlig.',
        'Politiska samtal och det ideella integrationsengagemanget når texten, och barnen beskrivs som Saras barn. Samtidigt försvinner eftergymnasiala studier, återhämtning förklarar ännu fler aktiviteter och hälsotexten lägger till generella försäkringar. Utbildning var inte ett valt ankare för Johan eller Martin: förlusten är här en jämförelse av rikedom, inte ett krav att varje vanlig uppgift alltid ska nämnas.', [
        ('Martin Eriksson', 'staged', 'cultural_background', 'hennes två barn, Leo och Maya'),
        ('Martin Eriksson', 'staged', 'arts_persona', 'aktuella samhällsfrågor'),
        ('Martin Eriksson', 'staged', 'career_goals_and_ambitions', 'frågor om integration i regionen'),
        ('Martin Eriksson', 'staged', 'healthcare_persona', 'Det finns inga stora medicinska besvär'),
        ('Martin Eriksson', 'control', 'cultural_background', 'Han har läst efter gymnasiet')])
    add('Matfälten förblir allmänna i alla sex skrivningarna.',
        'Skrivsteg två utvecklar varken en särskild måltid eller hur någon lagar eller äter den. Mat blir samvaro, stabil ekonomi, högtider eller alkohol. Skillnaden mot Julias pannkakssmet och Fredriks fisk är konkret, men ingen person behöver en obligatorisk maträtt. Fler ord skapar inte automatiskt mer innehåll.', [
        ('Claes Gillberg', 'staged', 'culinary_persona', 'måltiderna är en naturlig samlingspunkt'),
        ('Johan Andersson', 'staged', 'culinary_persona', 'dekorera hemmet och fira tillsammans'),
        ('Martin Eriksson', 'staged', 'culinary_persona', 'en liten ritual som markerar övergången')])
    add('Språkfel och rutinmässigt beröm kvarstår.',
        'Kandidaten har de tydliga felskrivningarna ”hart” och ”gert”. Viktigare för helheten är den återkommande berättaren som förklarar trygghet, balans och djup i stället för att utveckla handlingar mellan personer. Värme eller en enstaka metafor är inte i sig ett underkännande.', [
        ('Claes Gillberg', 'staged', 'cultural_background', 'inte hart hittat sina svar'),
        ('Johan Andersson', 'staged', 'travel_persona', 'som gert honom möjlighet')])
    add('Källproblem uppstår både före och under skrivningen.',
        'Martins livsanteckning kopplar politiska samtal till veckovisa möten, medan statistikens kategori är minst månadsvis men inte varje vecka. Det återkommer i kandidaten. Kontrollen hittar också på ett giftermål för tio år sedan för Martin, trots att tidslinjens åldrar ger tretton. Skrivstegen reparerar inte tidigare källdrift och kan skapa nya avvikelser.', [
        ('Martin Eriksson', 'staged', 'arts_persona', 'när han ses med sina vänner varje vecka'),
        ('Martin Eriksson', 'control', 'cultural_background', 'för tio år sedan gifte sig med Saras')])
    add('Beslut: inför inte en andra slutskrivning på detta underlag.',
        'Ingen av de tre kandidaterna visar en tydlig förbättring av hela porträttet. Merkostnaden är nära en fördubbling av tokenanvändningen. Behåll den föredragna guiden och kravet på elva fält; lägg inte till detta skrivsteg, en efterföljande kritiker eller en automatisk omskrivning som räddning.')

    source_checks = []
    for c in cases:
        ident, source = c['id'], c['source_profile']
        for arm in ARMS:
            p = profiles[arm][ident]
            assert len(p['texts']) == 11 and all(p['texts'].values())
            for k in ('base', 'initial_components', 'selected_components', 'life_record', 'narrative_selection', 'established_work'):
                assert p[k] == source[k]
        if source['base']['name'] == 'Claes Gillberg':
            ids = [p['id'] for p in c['payload']['prioriterade_uppgifter']]
            assert 'som_board_games' in ids
            full = ' '.join(profiles['staged'][ident]['texts'].values()) + str(profiles['staged'][ident]['hobbies_and_interests_list'])
            assert 'brädspel' not in full.casefold()
            idx = next(i for i, a in enumerate(source['selected_components']) if a['id'] == 'alcohol_use_and_screen')
            assert source['selected_components'][idx]['value'] == 'weekly_below_screen'
            source_checks.append({'id': ident, 'path': f'source_profile.selected_components[{idx}]',
                'finding': 'weekly_below_screen is not evidence of no negative health/function effects'})
        else:
            assert 'base:education_level' not in [p['id'] for p in c['payload']['prioriterade_uppgifter']]
            assert 'utbild' not in ' '.join(profiles['staged'][ident]['texts'].values()).casefold()
            source_checks.append({'id': ident, 'path': 'source_profile.base.education_level',
                'finding': 'Present in source/control, absent in staged text; not a selected-anchor omission'})
        if source['base']['name'] == 'Johan Andersson':
            assert source['base']['age'] == 40
            assert [e['age'] for e in source['life_record']['timeline']] == [19, 24, 30]
            source_checks.append({'id': ident, 'path': 'source_profile.life_record.timeline',
                'finding': 'Marriage at30, work start24, current age40; both new writings conflict'})
        if source['base']['name'] == 'Martin Eriksson':
            assert source['base']['age'] == 53 and source['life_record']['timeline'][1]['age'] == 40
            item = next(a for a in source['selected_components'] if a['id'] == 'som_political_discussion')
            assert item['value'] == 'monthly_less_than_weekly'
            source_checks.append({'id': ident, 'path': 'source_profile.life_record.details and selected_components.som_political_discussion',
                'finding': 'Weekly political-talk implication originates in life notes; assigned category is monthly but less than weekly'})
    summary = read(RUN / 'summary.json')
    totals = {a: sum(summary['arms'][a]['words'].values()) for a in ARMS}
    reading = {'profile_hashes': {a: sha(RUN / 'arms' / a / 'profiles.jsonl') for a in ARMS},
        'summary': 'Alla sex porträtt är färdiga. Två skrivsteg kostar nästan dubbelt så många token och ger längre texter, men ingen tydlig helhetsförbättring. Varianten införs inte.',
        'scope': 'Codex har läst alla 66 fält och tolv listor, de oförändrade underlagen samt de föredragna Stig/Julia- och Fredrikreferenserna. Detta är en redaktionell modellbedömning av kända utvecklingsfall, inte en blind jämförelse, oberoende mänsklig granskning eller ett kvalitetspoäng. Ingen biografi är ändrad efter läsningen.',
        'findings': findings, 'source_checks': source_checks,
        'decision': {'clear_pair_improvements': 0, 'required': 2, 'advanced': False, 'production_defaults_changed': False},
        'cost': {'total_tokens_ratio_staged_over_control': summary['arms']['staged']['usage']['total_tokens'] / summary['arms']['control']['usage']['total_tokens'],
            'total_words_by_arm': totals, 'word_ratio_staged_over_control': totals['staged'] / totals['control']},
        'reference_hashes': {p: sha(ROOT / p) for p in
            ('artifacts/rich/gemma_styleguide_v1_8k/profiles.jsonl', 'research/rich_personas/methods/user_style_target_fredrik.json')}}
    (RUN / 'editorial_reading.json').write_text(json.dumps(reading, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps({'read_fields': 66, 'read_lists': 12, 'checked_quotes': sum(len(f['references']) for f in findings),
        'source_checks': len(source_checks), 'decision': reading['decision'], 'cost': reading['cost']}))


if __name__ == '__main__':
    main()
