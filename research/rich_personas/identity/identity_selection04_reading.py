"""Persist a full Codex reading and verify quotations/export, not an LLM judge."""
import ast
import hashlib
import json
from pathlib import Path

import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[3]
RUN = ROOT / 'artifacts/rich/identity_selection04_recovered'
EXPORT = ROOT / 'artifacts/rich/identity_selection04_recovered_export'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    p = json.loads((RUN / 'profiles.jsonl').read_text())
    evidence = []
    def quote(pointer, text, kind):
        value = p
        for key in pointer.strip('/').split('/'):
            value = value[int(key)] if isinstance(value, list) else value[key]
        assert text in value, (pointer, text)
        evidence.append({'id':p['id'], 'jsonl_line_1based':1, 'pointer':pointer, 'quote':text, 'kind':kind})

    quote('/texts/persona', 'Han bär på en osäkerhet kring sin sexuella läggning', 'sampled_response_present')
    quote('/life_record/details/20/text', 'Har en osäker självbild gällande sin sexuella läggning.', 'upstream_psychological_framing')
    quote('/texts/persona', 'Men bakom den professionella fasaden finns ett inre liv präglat av frågor som inte alltid har enkla svar.', 'writer_interpretation_not_established_history')
    quote('/texts/persona', 'en riskfylld obalans i hans tillvaro', 'risk_screen_overinterpreted')
    quote('/texts/cultural_background', 'spelandet om pengar tagit upp en oroväckande plats', 'risk_becomes_overarching_story')
    quote('/texts/professional_persona', 'använda taklyften för att tryggt förflytta någon till en rullstol', 'concrete_work_preserved')
    quote('/texts/skills_and_expertise', 'hanterar vårdens journalsystem med precision', 'competence_praise')
    quote('/texts/hobbies_and_interests', 'de veckovisa diskussionerna om samhällsfrågor med vänner och familj', 'politics_and_relationship_preserved')
    quote('/texts/career_goals_and_ambitions', 'fortsätta vara en pålitlig stöttepelare', 'generic_aspiration')
    quote('/texts/sports_persona', 'den friska luften fungerar som en motvikt till vardagens stress', 'unestablished_coping_explanation')
    quote('/texts/arts_persona', 'En gång i taget plockar han fram brädspel för en kväll med Karin eller vänner.', 'relationship_preserved_awkward_frequency')
    quote('/texts/travel_persona', 'inte varit borta på någon längre semester', 'absence_inventory')
    quote('/texts/culinary_persona', 'maten är en del av den trygghet som finns i deras hushåll', 'generic_food_and_reassurance')
    quote('/texts/healthcare_persona', 'För ett år sedan fick Claes en diagnos för depression', 'window_narrowed_without_established_date')
    quote('/texts/healthcare_persona', 'utan att det nått nivåer av ett beroende', 'negative_screen_overstated_and_narrated')
    quote('/texts/healthcare_persona', 'tron inte utövas aktivt i vardagen', 'attendance_generalized_to_practice')

    findings = [
        ('En rättad urvalsbugg, inte en ny identitetsfördelning.',
         'Svaret ”osäker” finns kvar med samma källa och värde. Urvalssannolikheten är nu 0,956 i detta fall, med samma slumpdragning 0,0646. Övriga 126 ankarkandidater är identiska. De fyra svarskategoriernas simuleringar visar både inkludering och utelämning; detta är redaktionella sannolikheter, inte befolkningsandelar.'),
        ('Återspelat underlag och en ny skrivning.',
         'Klassificering, personlighetstolkning, arbete och det första råa livssvaret återanvändes från identiska frågor. Två enkla födelseåldrar härleddes till 31 och 34 från redan angivna hushållsåldrar. Ursprungssvaret och den misslyckade körningen är oförändrade. Endast porträttskrivningen gjorde ett nytt modellanrop.'),
        ('Svaret överlever, men ges en psykologisk berättelse.',
         'Sexuell läggning lämnas öppen. Samtidigt blir osäkerheten redan i livsunderlaget en ”osäker självbild”. Skribenten tillför en professionell fasad, tystnad och ett inre liv som kontrasteras mot engagemanget. Detta är modellens tolkning, inte uppmätt identitetshistoria. Problemet är den pålagda dramatiska inramningen; den ovanliga kombinationen ska inte tas bort.'),
        ('Ett riskmått blir en huvudkonflikt.',
         'PGSI 3–7 blir ”riskfylld obalans” och en oroväckande plats i livet. Inget visst ekonomiskt eller relationsmässigt skadeförlopp är fastställt. Den valda bakgrundsingången är spelrisk, men det kräver inte att hela porträttet organiseras kring svårigheter och återhämtning.'),
        ('Vissa konkreta relationer finns kvar.',
         'Karin och de utflyttade barnen Johan och Emma identifieras. Brädspel med Karin eller vänner och politiska samtal når sluttexten. Arbetsfältet har handgrepp, taklyft och digital dokumentation. Detta ger mer substans än allmänna egenskaper, men samspelet förblir tunt jämfört med referensernas högläsning, high-five och vardagliga matlagning.'),
        ('Alla fält lästa; flera är fortfarande generiska.',
         'Kunskaper blir djup kompetens och precision, planer blir balans och pålitlighet, motion blir en motvikt till stress. Matfältet nämner ingen maträtt, tillagning eller personlig matvana. Frånvaro av semester och beroende tar plats trots den uttryckliga skrivguiden. Brädspelsmeningen ”En gång i taget” är onaturlig i sammanhanget.'),
        ('Källprecision behöver fortfarande skyddas.',
         'En självrapporterad depressionsdiagnos under de senaste tolv månaderna får det preciserade datumet ”för ett år sedan”, trots att tidslinjen inte fastställer detta. Negativ beroendescreening blir ett mer generellt beroendepåstående. Glesa gudstjänstbesök blir frånvaro av aktiv trosutövning; den bredare tolkningen finns redan i livsunderlaget.'),
        ('Mer text är inte samma sak som ett bättre porträtt.',
         '794 ord, elva fält, två listor och tio personlighetsaspekter exporteras exakt. Ingen trätäljningshobby tillkommer här, men precision och trygghet återkommer. Ett fall kan inte mäta motivens befolkningsfrekvens. Jämförelsen mot de föredragna Stig/Julia-texterna och Fredrik stöder ingen litterär uppgradering.'),
        ('Fortsatt arbete har en konkret förlust att följa.',
         'Skilj mellan att ett viktigt eller ovanligt faktum ska finnas med och att det ska bli berättelsens huvudförklaring. Undersök hur urval, livsanteckningar och bakgrundsingång förstärker varandra. Behåll källsvaret och den uppskattade skrivguiden; starkare personlighetskopplingar eller obligatorisk motgång skulle inte lösa skrivproblemet.'),
    ]
    reading = {
        'profiles_jsonl_sha256':sha(RUN/'profiles.jsonl'),
        'summary':'Urvalskorrigeringen och den begränsade åldershärledningen fungerar genom generation och export. Det nya porträttet bevarar mer innehåll men överdriver psykologiska konflikter och uppfyller inte skrivmålet.',
        'scope':'Codex har läst alla elva fält och båda listorna mot källvärden, livsunderlag, arbete och Stig/Julia- samt Fredrikreferenserna. Det är en redaktionell modellbedömning, inte oberoende mänsklig granskning eller ett automatiskt kvalitetspoäng. Ett riktat utvecklingsfall; inga texter har ändrats efter läsningen.',
        'findings':[{'title':title,'description':description} for title,description in findings],
        'quoted_evidence':evidence,
        'reference_files':{name:sha(ROOT/name) for name in (
            'artifacts/rich/gemma_styleguide_v1_8k/profiles.jsonl',
            'research/rich_personas/methods/user_style_target_fredrik.json',
            'artifacts/rich/religious_practice30_pilot/profiles.jsonl')},
        'disposition':{'integration_verified':True,'literary_advancement_established':False,'population_certified':False},
    }
    (RUN/'editorial_reading.json').write_text(json.dumps(reading,ensure_ascii=False,indent=2)+'\n')

    rows=pq.read_table(EXPORT).to_pylist()
    sidepath=Path(str(EXPORT)+'_rich_profiles.jsonl')
    sidecars=list(map(json.loads,sidepath.read_text().splitlines()))
    assert len(rows)==len(sidecars)==1 and rows[0]['uuid']==p['id']
    assert sidecars[0]['profile']==p
    for field,text in p['texts'].items(): assert rows[0][field]==text
    for field in ('skills_and_expertise_list','hobbies_and_interests_list'):
        assert ast.literal_eval(rows[0][field])==p[field]
    archived=json.loads((ROOT/'artifacts/rich/identity_selection04_checks/archived_v03_before.json').read_text())['hashes']
    for path,expected in archived.items(): assert sha(ROOT/path)==expected,path
    failed=json.loads((ROOT/'artifacts/rich/identity_selection04_checks/failed_before_recovery.json').read_text())
    for path,expected in failed.items(): assert sha(ROOT/'artifacts/rich/identity_selection04_pilot'/path)==expected,path
    verification={'rows':1,'text_fields_exact':11,'lists_exact':2,'complete_sidecars_exact':1,
        'parquet_sha256':sha(EXPORT),'sidecar_sha256':sha(sidepath),'quote_checks':len(evidence),
        'archived_files_unchanged':len(archived),'failed_run_files_unchanged':len(failed),'status':'development_unaccepted'}
    (RUN/'export_verification.json').write_text(json.dumps(verification,indent=2)+'\n')
    print(json.dumps(verification))


if __name__=='__main__':
    main()
