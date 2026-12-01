"""Explicit, offline measurement semantics for generation prompts.

This is a projection, not a sampler, editor, evidence replacement or LLM summary.
Every active assignment is retained. Reviewed IDs use handwritten semantic rules;
unfamiliar inputs keep the entire assignment, including nested semantic fields.
Reviewed inputs omit sampling cells, weights, source URLs and hashes from prompts;
the original, unmodified sidecars retain them. A fallback may retain that overhead.

API: project_components(assignments, reference_year=None, *, precise=False,
                        scope_clarifications=False).
The opt-in projection and base_measurement_notes make a few observed ambiguity
boundaries explicit. The default projection remains compatible with old receipts.
Inspect fixed-cohort size changes with: python3 src/rich_context.py --run RUN_DIR
Counts are serialized Unicode characters and whitespace words, never tokens.
"""
import argparse
import copy
import json
import re
from pathlib import Path

from rich_health_crime import PGSI_DIAGNOSIS_SCOPE, PGSI_SEMANTICS_VERSION, PGSI_VALUE_LABELS
from rich_housing import MEASUREMENT_SEMANTICS_VERSION as HOUSING_SEMANTICS_VERSION
from rich_child_health import (COMPONENT_ID as CHILD_HEALTH_ID, SOURCE_ID as CHILD_HEALTH_SOURCE,
    MEASUREMENT_SEMANTICS_VERSION as CHILD_HEALTH_SEMANTICS, STATES as CHILD_HEALTH_STATES,
    VALUE_LABELS as CHILD_HEALTH_LABELS, SOURCE_YEAR as CHILD_HEALTH_YEAR)
from rich_child_family import (COMPONENT_ID as CHILD_FAMILY_ID, SOURCE_ID as CHILD_FAMILY_SOURCE,
    MEASUREMENT_SEMANTICS_VERSION as CHILD_FAMILY_SEMANTICS, STATES as CHILD_FAMILY_STATES,
    VALUE_LABELS as CHILD_FAMILY_LABELS, NARRATIVE_POLICY as CHILD_FAMILY_POLICY,
    SOURCE_YEAR as CHILD_FAMILY_YEAR, PERIOD as CHILD_FAMILY_PERIOD)

VERSION = "rich-generation-context-0.2"
VERSION_PRECISE = "rich-generation-context-0.3"
VERSION_SCOPE = "rich-generation-context-0.4"
PRESERVED = ("id", "value", "origin", "unit", "reference_period")
GLOBAL_RULES = (
    "Alla rader gäller samma fiktiva person. Behåll värde, personkrets och tidsperiod; "
    "ingen rad måste nämnas i porträttet. Okänt eller ej observerat betyder inte nej.",
    "empirical_assignment är en statistiskt förankrad tilldelning, derived en härledning, "
    "model_prior_assignment ett redovisat modellantagande och model_plausibility_edit en modelländring. "
    "Ingen av dem är observation av en verklig individ eller bevis för ett uppmätt gemensamt befolkningsmönster.",
    "reference_period anger måttets tidsfönster; reference_year och source_reference_periods anger källans år/period. "
    "Källår får inte bli ett påhittat händelseår i personens liv. Nya betydande livsuppgifter redovisas "
    "separat som modellantaganden; vardagsdetaljer kan utvecklas som fiktion.",
)

# Rules are explicitly assigned by ID below, never inferred from note keywords.
RULES = {
    "attendance_frequency": "Besök av gudstjänst eller religiöst möte har tre samplade frekvenser under senaste tolv månaderna: minst månadsvis, någon gång men mer sällan än månadsvis, eller ingen gång. Ingen gång gäller bara denna period. Måttet anger inte samfund, gudstro, bön, motiv eller veckovis praktik. Den månatliga tröskeln är härledd ur samma uppgift, inte ett andra drag. Förenliga personliga omständigheter får utvecklas som fiktion; gör inte en negativ årsfrekvens till en obligatorisk biomening.",
    "personality": "Fem breda vuxendimensioner är samplade gemensamt från en viktad svensk enkätmodell. "
        "Talen är relativa, modellerade tendenser hos en fiktiv person och får ge variation i reaktioner och vanor. "
        "De är inte fem rubriker, en klinisk diagnos eller bevis för en viss handling. "
        "Låt andra tilldelade fakta och livets händelser väga tyngre. Volatilitet är inte separat uppmätt.",
    "personality_aspects": "Tio BFAS-aspekter är modellerade villkorat på fem svenska PIAAC-domäner. "
        "Aspekternas samvariation kommer från en schweizisk studie och kopplingen mellan formulären är ett uttalat antagande. "
        "Poängen är latenta möjligheter, inte uppmätta svenska normer eller en checklista. "
        "Skilj exempelvis flit från ordningsbehov, oro från irritation och sällskapsglädje från bestämdhet. "
        "En profil avgör inte en enskild handling, diagnos, hobby, tro eller ett yrke.",
    "child_registered_family": CHILD_FAMILY_POLICY + " Kopplingen till redan tilldelad hushållstyp "
        "är ett redovisat modellantagande; källan mäter inte denna gemensamma fördelning.",
    "child_selfrated_health": "Barnets egen bedömning av allmän hälsa gäller gruppen bra/mycket bra eller ganska dålig/dålig. "
        "Inget enskilt svar inom gruppen är valt. Barnfrågan har inget svar någorlunda. "
        "Detta är inte en diagnos eller besked om frånvaro av sjukdom, funktionsnedsättning, symtom eller vårdbehov. "
        "Orsak och påverkan på vardagen är inte fastställda. Båda grupperna kan lämnas utanför texten; "
        "måttet kräver varken sjukdomsberättelse eller försäkran om att barnet är friskt. "
        "Underlaget är svenska skolelevers svar 2021/22 vid 11, 13 eller 15 år. "
        "Överföring till personans nutid, till registerbefolkningen och från registerkön till enkätens flicka/pojke är modellantaganden. "
        "Källåret är inte ett händelseår i barnets liv. Vardagliga förenliga handlingar får utvecklas som fiktion.",
    "activity": "Aktivitet är inte ägande, expertis, favorit, personlighet eller ett varaktigt intresse. "
        "Olika aktiviteter har egna frekvenser; mycket naturvistelse ökar inte automatiskt besök i naturreservat. "
        "Ingen aktivitet under perioden betyder inte aldrig i livet.",
    "frequency": "Frekvensklasserna är ömsesidigt uteslutande. Bevara både nedre och övre gräns; "
        "en klass under varje kvartal får inte bli månadsvis eller veckovis. Det är rapporterad frekvens, inte ett exakt schema.",
    "membership": "Medlemskap säger inget om aktivitet, ledarskap, exakt organisation/parti eller röstning. "
        "Personens medlemskap gäller inte automatiskt familjen.",
    "household_membership": "Båtklubbsmåttet gäller om någon i det båtägande hushållet är medlem. "
        "Vilken hushållsmedlem det är är inte känt; tillskriv inte automatiskt den fokala personen medlemskap. "
        "Det fastställer inte aktivitet, ledarskap eller medlemskap i alla slags båtföreningar.",
    "political_interest": "Intresse för politik fastställer inte åsikt, partitillhörighet, röstning eller aktivism.",
    "holiday_custom": "Högtidsdeltagande under perioden fastställer inte religion, politisk övertygelse eller familjens traditioner.",
    "volunteer": "Ideellt arbete omfattar enstaka och återkommande insatser, obetalda eller symboliskt betalda. "
        "Det är inte samma sak som medlemskap, anställning eller altruistisk personlighet. Flera organisationstyper kan överlappa.",
    "orientation": "Självbeskriven läggning fastställer inte partnerns kön, aktuell relation eller sexuell historia. "
        "Namn, äktenskap och registrerat kön får inte bestämma läggningen.",
    "gender": "Könsidentitet, registrerat juridiskt kön, kön tilldelat vid födseln och pronomen är skilda uppgifter. "
        "Identitet som skiljer sig från registerkön är inte samma mått som transerfarenhet.",
    "trans": "Självrapporterad transerfarenhet är inte diagnos, medicinsk behandling eller juridiskt könsbyte. "
        "Den kan samexistera med ickebinär identitet. Ett uteblivet positivt svar fastställer inte en annan identitet.",
    "intersex": "Självrapporterad intersexvariation är skild från identitet och läggning; ingen viss diagnos eller kroppsdetalj följer. "
        "Ett uteblivet positivt svar är inte en klinisk bedömning.",
    "disclosure": "Öppenhet gäller personens egen önskan. Övriga/ej specificerade svar ger ingen bestämd grad av öppenhet.",
    "relationship": "Relation är inte sammanboende eller äktenskap. Parallella relationer innebär inte automatiskt otrohet "
        "eller överenskommen polyamori. Partnerns kön är inte angivet av detta mått.",
    "parent_education": "Föräldrars utbildning bestämmer inte personlighet, hemmets värderingar eller barnets utbildning. "
        "Föräldrakombinationen är modellerad, inte en uppmätt gemensam familjetabell.",
    "religion_axes": "Egen tillhörighet, medlemskap, tro, betydelse, bön och gudstjänstbesök är skilda mått. "
        "Ingen tillhörighet betyder inte ateism; ingen gudstro betyder inte avsaknad av andlighet. "
        "Religion får inte härledas från namn, ursprung eller bostadsområde.",
    "religion_membership": "Svenska kyrkans medlemskap gäller personen, även när personen är barn; "
        "det fastställer inte föräldrarnas medlemskap/tro, egen praktik eller exklusiv tillhörighet.",
    "prayer": "Tröskeln är bön till Gud minst varje vecka. Ett icke-positivt svar betyder inte att personen aldrig ber; samfund är okänt.",
    "attendance": "Tröskeln är gudstjänst eller religiöst möte minst varje månad, oavsett religion. "
        "Ett icke-positivt svar betyder inte aldrig och fastställer inte veckovis praktik eller ett visst samfund.",
    "religion_prior": "Tillhörighet/betydelse bygger här på ett svenskspråkigt vuxenunderlag och modellantaganden; "
        "minoriteters villkor och relationen till övriga trosmått är inte fullt uppmätta. Ovanliga kombinationer kan vara rimliga.",
    "resource": "Detta är ett bestämt ekonomiskt hinder eller svar, inte ett inkomstbelopp eller hela hushållets liv. "
        "Subjektivt lätt ekonomi kan samexistera med en viss begränsning. Råd att göra något är skilt från att faktiskt göra det. "
        "En latent resursklass är inte personens inkomst.",
    "food": "Matmåttet omfattar kött, kyckling, fisk ELLER ett vegetariskt alternativ varannan dag. "
        "Vegetarisk kost i sig uppfyller inte bristmåttet; viss diet eller hunger är inte fastställd.",
    "holiday_afford": "Semesterhindret gäller en vecka borta per år och omfattar även att bo hos vänner eller släktingar. "
        "Ett kostnadsfritt boende räcker därför inte som automatisk förklaring till en genomförd semester. "
        "Måttet är betalningsförmåga, inte en observerad resa.",
    "holiday_actual": "Resemåttet gäller minst en veckas semester borta, i Sverige eller utomlands, under de senaste tolv månaderna. "
        "Ett nej till detta innebär inte inga kortresor, dagsutflykter eller tidigare resor. Källan är historisk (2022), inte aktuell reseprevalens för senare år.",
    "cash_margin": "Kontantmarginal gäller att inom en månad klara en oväntad utgift på 14 000 kronor utan lån eller hjälp. "
        "Ingen uppgift om exakt saldo, skuld eller permanent insolvens följer.",
    "paid_leisure": "Regelbunden fritidsaktivitet utanför hemmet som kostar pengar. Tre skilda svar: deltar, "
        "avstår på grund av kostnad, eller annan orsak/övrigt svar. Det sista säger inte vilken orsak.",
    "debt": "Aktuell registrerad skuld hos Kronofogden är inte vanlig bolåneskuld, brott, insolvens eller hela skuldhistoriken. "
        "Ett nej fastställer inte skuldfrihet i andra avseenden.",
    "tobacco": "Nuvarande dagligt/ibland/inget bruk skiljs från livshistoria. Inte nu betyder inte aldrig prövat, "
        "aldrig använt eller säkert före detta bruk. Tobak/nikotinprodukter har separata mått.",
    "screen": "Självrapporterade screeningkriterier är inte kliniskt fastställda diagnoser. "
        "Under gränsen bevisar inte frånvaro av problem eller påverkan. Inga uppgifter om behandling, varaktigt beroende "
        "eller brottslig identitet följer. Åldersskillnader är inte personens utveckling över tid.",
    "alcohol": "Alkoholmåttet gäller senaste tolv månaderna: inget bruk eller bruk mer sällan än/minst varje vecka, "
        "samt under/minst två självrapporterade DSM-5-kriterier. Inget bruk under året är inte livslång nykterhet. "
        "Mängd, intensivkonsumtion och beroendets svårighetsgrad är inte valda.",
    "drugs": "Bruksmåttet utesluter läkemedel använda enligt ordination; icke ordinerat eller överdrivet bruk ingår. "
        "Preparat och frekvens är inte valda. Screening avser minst två självrapporterade DSM-5-kriterier. "
        "Inget rapporterat bruk under året är inte en full livshistoria eller ett rättsligt avgörande.",
    "gambling": "Spel avser pengar senaste året. PGSI 1–2 är viss risk, 3–7 förhöjd risk och 8+ problemnivå enligt screening, "
        "inte beroendediagnoser. Inget spel och spel med poäng noll är separata svar; förlustbelopp är okänt.",
    "symptoms": "Självrapporterad symtomnivå fastställer inte diagnos, långvarighet, orsak, behandling eller vardagspåverkan. "
        "En låg/negativ nivå är inte bevis för allmän sjukdomsfrihet.",
    "depression": "Respondenten uppger en läkares depressionsdiagnos under senaste tolv månaderna. "
        "Det är inte nödvändigtvis första diagnosen, livstidshistoria eller en aktuell klinisk symtombedömning. "
        "Ett negativt årsutfall lämnar tidigare historia öppen.",
    "general_health": "Bra/mycket bra självskattad hälsa kan samexistera med sjukdom. Komplementet omfattar även någorlunda hälsa, "
        "inte bara dålig hälsa. Åldersspecifik allmänhälsa är inte uppmätt i denna tillämpade marginal.",
    "wellbeing": "Gott psykiskt välbefinnande avser självskattning senaste två veckorna, inte frånvaro av all sjukdom. "
        "Ett negativt svar är ingen psykiatrisk diagnos; ett positivt svar kräver inte glad eller moraliskt uppbygglig prosa.",
    "disability": "Självupplevd funktionsnedsättning anger inte typ, diagnos eller hjälpmedel. Ej klassificerad med nedsatt "
        "arbetsförmåga betyder inte bevisat utan begränsning. Nedsatt arbetsförmåga anger ingen viss grad eller sysselsättningsstatus.",
    "victimization": "Självrapporterad utsatthet för minst en av åtta typer: misshandel, hot, sexualbrott, personrån, "
        "fickstöld, försäljningsbedrägeri, kort-/kreditbedrägeri och nätkränkning. Trakasserier ingår inte. "
        "Typ/följder är inte valda; ingen polisanmälan, dom eller trauma följer. Negativt utfall lämnar annan/tidigare utsatthet öppen.",
    "legal_history": "Lagföring avser registrerade beslut för unika personer inom angivet ålders-/kalenderintervall: "
        "domstolsdom, godkänt strafföreläggande eller åtalsunderlåtelse; inte automatiskt fängelse eller en dom i domstol. "
        "Ordningsbot ingår inte. Negativt registerutfall betyder inte aldrig begått brott. Senare åldrar och faktisk oupptäckt brottslighet är okända.",
    "fraud": "Bedrägeri/bidragsbrott är en undergrupp av lagföringen: BrB9 §§1,2,3,3a,3b samt bidragsbrottslagen. "
        "Det täcker inte all ekonomisk brottslighet, exempelvis bokföring, skatt eller korruption. Exakt händelse, antal och påföljd är inte valda.",
    "household": "Hushållstyp och personens position är skilda från juridiskt civilstånd; gifta kan bo isär. "
        "Barnställning kan avse hemmaboende vuxna utan egen partner/eget barn i hushållet. "
        "Övrigt hushåll betyder inte automatiskt orelaterade inneboende. Registermetoden kan missa ogifta samkönade par utan gemensamma barn. "
        "Hushållets ålderskategori ersätter aldrig personens exakta ålder.",
    "resident_children": "Barnantalet avser personer i barnställning i hushållet och inkluderar den fokala personen om denne är barn. "
        "Det kan inkludera vuxna barn och är inte egna barn totalt eller enbart minderåriga. 3+ är öppet, inte exakt tre.",
    "own_children": "Egna registrerade barn hittills är inte boende barn, alla nu levande barn eller slutligt livstidsantal. "
        "Styvbarn/socialt föräldraskap får inte tyst räknas som registrerade egna födslar; adoptionsomfattningen är ofullständigt klarlagd. "
        "Fyra eller fler är öppet. Exakta antal, barnåldrar, kontakt och bostad kräver egna förenliga modelluppgifter.",
    "childless": "Inga registrerade barn innebär inte frivillig barnlöshet eller infertilitet; hushållet kan ändå innehålla andra barn.",
    "birthplace": "Födelseland är inte medborgarskap, etnicitet, religion, modersmål eller fullständig uppväxthistoria.",
    "migration": "Tid i Sverige är sammanlagd folkbokförd tid över alla vistelser, inte tid sedan första ankomst. "
        "Ålder minus detta intervall ger inte ett säkert ankomstår. Grunden gäller SENASTE registrerade bosättningsgrund, "
        "inte hela migrationshistorien. Saknas/ej tillämplig bevisar inte avsaknad av flyktingerfarenhet. "
        "Ingen bosättningsgrund fastställer trauma.",
    "parent_loss": "Föräldraförlust gäller endast event_age_window, inte årlig risk. Ingen förlust under barndomsintervallet "
        "betyder inte att båda föräldrarna lever nu. Orsak, exakt händelsedatum och aktuell sorg/trauma är inte givna.",
    "pet": "Husdjur gäller hushållet, inte ensamt personligt ägande eller ansvar. Hund, katt och smådjur kan överlappa. "
        "Ras/art och ansvarsrutiner kan vara förenlig fiktion; hushållsprojektionen är modellerad.",
    "count_open": "En öppen antalgrupp som tre/fyra eller fler är inte ett exakt antal; mer precisa antal kräver ett redovisat val.",
    "boat": "Ägande gäller hushållets hela/delade ägande, även båtpool, kanoter och brädor. "
        "Det fastställer inte personens användning, seglingskunskap eller ensamägande.",
    "boat_inventory": "Beståndet är modellerade objekt, inte en uppmätt hushållstypfördelning. Fyra-plus representeras tekniskt av fyra "
        "objekt men verkligt antal är öppet. Bred kategori SUP/surf/kite/foil väljer ingen exakt sport. Reparations-/skrotobjekt är inte automatiskt brukbara.",
    "boat_use": "Personens vistelse i fritidsbåt i Sverige är skild från hushållets ägande. Användning kan gälla hyrd eller väns båt; "
        "vilket arrangemang är fiktion. Ingen användning under året bevisar inte avsaknad av tillgång eller tidigare erfarenhet.",
    "registered_housing": "Boendeformen bygger på folkbokföring och fastighetens ägarform, inte personens eget ägande "
        "eller ett första- eller andrahandskontrakt. Registrerat boende kan skilja sig från faktiskt boende. Småhus kan vara "
        "villa, parhus eller radhus; exakt typ är inte vald. Övrigt boende (OB) är en sammanslagen kategori för ägarlägenheter, "
        "bostäder i byggnader som främst används till annat och fall där upplåtelseformen saknas; ingen delgrupp är utpekad. "
        "Uppgift saknas (ÖVRIGT) är okänd boendeform, inte hemlöshet eller ett berättelseämne. Specialbostad (SPBO) "
        "fastställer inte studentstatus, pension, funktionsnedsättning eller diagnos. Antal rum, hyra, bolån och flyttdatum "
        "är inte tilldelade. Ingen boendeform måste nämnas; förenliga vardagsdetaljer får utvecklas som fiktion.",
}

FREQUENCY_IDS = tuple("som_" + s for s in (
    "library", "museum", "art_exhibition", "restaurant_bar_pub", "sports_event", "ancient_monument",
    "historic_site", "nature_reserve", "archive", "theatre", "dance_performance", "pop_rock_concert",
    "cinema", "classical_opera", "book_reading", "audiobook", "reading_to_child", "film", "documentary",
    "tv_series", "music_listening", "streamed_concert", "crafts", "drawing_painting", "diary_poetry",
    "photography_filming", "dancing", "instrument", "choir", "theatre_larp", "study_circle", "digital_games",
    "board_games", "friends_socialising", "political_discussion", "outdoors", "exercise", "swedish_film"))
MEMBERSHIP_IDS = tuple("som_" + s for s in ("sports_outdoors_membership", "environment_membership",
    "culture_membership", "union_membership", "political_party_member"))
HOLIDAY_IDS = tuple("som_holiday_" + s for s in ("midsummer", "eurovision", "valentines", "school_ending",
    "national_day", "halloween", "advent_church", "may_day", "ramadan_end"))
VOLUNTEER_IDS = ("volunteering",) + tuple("volunteering_" + s for s in ("sport", "housing", "leisure",
    "interest_union", "movement_political", "culture", "social", "religious", "cooperative"))
RESOURCE_DEFINITIONS = {
    "ulf_E212": "Har på grund av ekonomiska svårigheter kommit efter med betalningar för bostad, nyttigheter eller andra återbetalningar",
    "ulf_E213": "Har inte råd att hålla bostaden tillräckligt varm",
    "ulf_E214": "Saknar internet i bostaden på grund av kostnaden",
    "ulf_E215": "Saknar dator på grund av kostnaden",
    "ulf_E216": "Har inte råd med kött, kyckling, fisk eller vegetariskt alternativ varannan dag",
    "ulf_E217": "Saknar två par skor, inklusive vinterskor, på grund av kostnaden",
    "ulf_E218": "Har inte råd att ersätta slitna kläder med nya",
    "ulf_E219": "Har inte råd att ersätta utslitna möbler",
    "ulf_E220": "Har inte råd att träffa vänner eller släkt för fika eller middag minst en gång i månaden",
    "ulf_E222": "Har inte råd att varje vecka spendera en mindre summa på sig själv",
    "ulf_E223": "Har inte råd med en veckas semester borta per år, även hos vänner eller släktingar",
    "ulf_E224": "Saknar bil på grund av kostnaden",
    "ulf_E640": "Kan inte inom en månad klara en oväntad utgift på 14 000 kronor utan lån eller hjälp",
}
COMPONENT_RULES = {
    "religious_service_attendance_frequency": ("religion_axes", "attendance_frequency"),
    "personality_big_five": ("personality",),
    "personality_bfas_aspects": ("personality_aspects",),
    CHILD_FAMILY_ID: ("child_registered_family",),
    CHILD_HEALTH_ID: ("child_selfrated_health",),
    **{i: ("activity", "frequency") for i in FREQUENCY_IDS},
    **{i: ("membership",) for i in MEMBERSHIP_IDS},
    **{i: ("activity", "holiday_custom") for i in HOLIDAY_IDS},
    **{i: ("volunteer",) for i in VOLUNTEER_IDS},
    **{i: ("resource",) for i in RESOURCE_DEFINITIONS},
    "som_political_interest": ("political_interest",), "som_demonstration": ("activity", "political_interest"),
    "sexual_orientation_self_description": ("orientation",), "gender_identity_self_description": ("gender",),
    "trans_experience_self_report": ("gender", "trans"), "intersex_variation_self_report": ("intersex",),
    "orientation_disclosure": ("orientation", "disclosure"), "young_adult_relationship_status": ("relationship",),
    "parental_education_background": ("parent_education",), "belief_in_god": ("religion_axes",),
    "weekly_prayer": ("religion_axes", "prayer"), "monthly_religious_attendance": ("religion_axes", "attendance"),
    "church_of_sweden_membership": ("religion_axes", "religion_membership"),
    "personal_religious_affiliation": ("religion_axes", "religion_prior"),
    "religion_personal_importance": ("religion_axes", "religion_prior"),
    "ulf_economic_ease": ("resource",), "ulf_paid_leisure": ("resource", "paid_leisure"),
    "ulf_F556": ("holiday_actual",), "enforcement_debt": ("debt",),
    "smoking_current": ("tobacco",), "snus_current": ("tobacco",), "vaping_current": ("tobacco",),
    "alcohol_use_and_screen": ("screen", "alcohol"), "drug_use_and_screen": ("screen", "drugs"),
    "gambling_participation_and_risk": ("screen", "gambling"),
    "health_sleep_severity": ("symptoms",), "health_anxiety_severity": ("symptoms",),
    "health_stress_severity": ("symptoms",), "health_depression_doctor_history": ("depression",),
    "health_good_general_health": ("general_health",), "health_good_mental_wellbeing": ("wellbeing",),
    "health_disability_status": ("disability",), "crime_person_victimization": ("victimization",),
    "crime_recorded_lagforing_history": ("legal_history",), "crime_recorded_fraud_history": ("legal_history", "fraud"),
    "household_person_position": ("household",), "household_resident_child_count_group": ("resident_children",),
    "person_registered_housing_form": ("registered_housing",),
    "registered_own_child_count_group": ("own_children",), "childlessness_by_age": ("own_children", "childless"),
    "foreign_birth_country": ("birthplace",), "migration_residence_history": ("birthplace", "migration"),
    "parental_loss_by_current_age": ("parent_loss",), "parental_loss_by_age18": ("parent_loss",),
    "household_pet_any": ("pet",), "household_pet_dog": ("pet",), "household_pet_cat": ("pet",),
    "household_pet_small": ("pet",), "household_dog_count_group": ("pet", "count_open"),
    "household_cat_count_group": ("pet", "count_open"), "household_boat": ("boat",),
    "household_boat_count_group": ("boat", "count_open"), "household_boat_inventory": ("boat", "boat_inventory"),
    "household_sailboat": ("boat", "boat_inventory"), "boat_club_household": ("boat", "household_membership"),
    "boating_participation": ("boat_use",), "boat_ownership_use_relationship": ("boat", "boat_use"),
}
COMPONENT_RULES["ulf_E216"] += ("food",)
COMPONENT_RULES["ulf_E223"] += ("holiday_afford",)
COMPONENT_RULES["ulf_E640"] += ("cash_margin",)

FREQUENCIES = {
    "at_least_weekly": "minst varje vecka",
    "monthly_less_than_weekly": "minst varje månad men mer sällan än varje vecka",
    "quarterly_less_than_monthly": "minst varje kvartal men mer sällan än varje månad",
    "yearly_less_than_quarterly": "minst en gång men mer sällan än varje kvartal",
    "none_in_year": "ingen gång",
}
PERIOD_SV = {"past 12 months": "under de senaste tolv månaderna", "current": "nu",
             "current self-report": "enligt nuvarande självrapport", "current belief": "nu",
             "past two weeks": "under de senaste två veckorna"}
BOAT_RELATION_SV = {
    "household_ownership_and_recent_use": "hushållet äger/deläger båt och personen har vistats i fritidsbåt under året",
    "household_ownership_without_reported_recent_use": "hushållet äger/deläger båt men personen har inte rapporterat vistelse i fritidsbåt under året",
    "no_household_ownership_and_recent_use": "hushållet äger inte båt men personen har vistats i fritidsbåt under året",
    "no_household_ownership_without_reported_recent_use": "hushållet äger inte båt och personen har inte rapporterat vistelse i fritidsbåt under året",
}
# These rules contain a year-specific threshold or historical qualification.
# Future source releases must not silently inherit that reviewed definition.
REVIEWED_YEARS = {"ulf_E640": 2025, "ulf_F556": 2022, "person_registered_housing_form": 2025}
HOUSING_LABELS = {
    "SMAG": "småhus, äganderätt", "SMBO": "småhus, bostadsrätt", "SMHY0": "småhus, hyresrätt",
    "FBBO": "flerbostadshus, bostadsrätt", "FBHY0": "flerbostadshus, hyresrätt",
    "SPBO": "specialbostad", "OB": "övrigt boende", "ÖVRIGT": "uppgift saknas",
}

# Exact labels from data/grounded_sources/education_metadata.json. These are
# educational-duration groups, not ages in a person's timeline. No degree,
# subject, graduation date or reason for leaving education is inferred here.
EDUCATION_DURATIONS = {
    "förgymnasial utbildning kortare än 9 år": {"upper_exclusive": 9},
    "förgymnasial utbildning, 9 (10) år": {"alternatives": [9, 10]},
    "gymnasial utbildning, högst 2 år": {"upper_inclusive": 2},
    "gymnasial utbildning, 3 år": {"exact": 3},
    "eftergymnasial utbildning, mindre än 3 år": {"upper_exclusive": 3},
    "eftergymnasial utbildning, 3 år eller mer": {"lower_inclusive": 3},
}


def base_measurement_notes(base):
    """Return compact scope notes for reviewed base values, without mutation.

    These notes define a measured field; they do not invent a timeline or require
    that education appear in the biography. Unreviewed labels are left intact in
    the caller's base payload and receive no guessed numerical interpretation.
    """
    value = base.get("education_level")
    if not isinstance(value, str):
        return []
    if value == "uppgift om utbildningsnivå saknas":
        return [{"id": "base:education_level", "value": value,
                 "meaning_sv": "Utbildningsnivån är okänd; det betyder inte att personen saknar utbildning."}]
    if value not in EDUCATION_DURATIONS and value != "forskarutbildning":
        return []
    note = {"id": "base:education_level", "value": value,
            "meaning_sv": "Högsta avslutade utbildningsnivå. År i kategorin anger utbildningens längd på denna nivå, inte personens ålder.",
            "not_measured_sv": "Avslutsålder, kalenderår, inriktning och skäl är inte tilldelade. Förenlig utbildningshistoria kan utvecklas som fiktion."}
    if value in EDUCATION_DURATIONS:
        note["duration"] = {"unit_sv": "år utbildning på angiven nivå",
                            **copy.deepcopy(EDUCATION_DURATIONS[value])}
    return [note]


# SCB ULF definitions, archived at
# research/rich_personas/everyday/raw/scb_ulf_definitions.json, PDF page 19:
# E224 asks "Har du/ni tillgång till bil?", not whether another personal car
# could be bought. Existing food and screen rules remain unchanged below.
PRECISE_CAR_RULE = (
    "Frågan gäller tillgång till bil för personen/hushållet, inte att köpa ytterligare en egen bil. "
    "En sambos bil som personen har tillgång till är också tillgång. "
    "Ett nej till kostnadshindret lämnar andra skäl till att sakna bil öppna."
)

# Opt-in definitions, reviewed against the original sources rather than guessed
# from note keywords. Keep the older RULES/precise projection byte-compatible.
# FHM HLV question 1: health_crime/raw/fhm_hlv_2024_definitions.html.
# SCB inference definition: identity/raw/scb_household_position_data.json /note/1.
# ULF transport is the sampler's declared modelling assumption; the source's
# 2022 observation is not evidence of a particular persona's 2022 holiday.
SCOPE_SOURCES = {
    "health_good_general_health": (["fhm_health_report_2024"], 2024),
    "ulf_F556": (["scb_leisure_expanded"], 2022),
    # This adapter records the year in reference_period, not reference_year.
    "household_person_position": (["scb_household_position"], None),
    "young_adult_relationship_status": (["fhm_ungkab23"], 2023),
}
SCOPE_RULES = {
    "scope_realisation": "Ramarna behöver inte nämnas i porträttet. Utelämnande är tillåtet; "
        "bevara gränserna i det som sägs. Gör inte ej tilldelade uppgifter till säkra nekanden.",
    "scope_household_inference": "SCB räknar ogifta personer med gemensamt barn som ett sambopar. "
        "Även utan gemensamt barn kan ett par härledas när personerna är minst 18 år, har olika kön, "
        "är mindre än 15 år isär i ålder, inte är nära släkt och endast ett möjligt sambopar kan bildas i hushållet. "
        "Registerklassificeringen fastställer därför inte personernas självbeskrivna kärleksrelation. "
        "Behåll en separat tilldelad relationsstatus; ingen särskild förklaring eller relationshistoria är given.",
}


def _scope_boundary(a, reference_year):
    """Clarify a reviewed measure without choosing a narrower personal fact."""
    ident, value = a["id"], a["value"]
    if ident == "health_good_general_health":
        categories = ("bra eller mycket bra" if value == "meets_measure" else
                      "någorlunda, dåligt eller mycket dåligt")
        return ("Den tilldelade gruppen omfattar svaren " + categories + "; ingen enskild kategori är vald. "
                "Allmän hälsa och psykiskt välbefinnande är separata mått: ett gott psykiskt välbefinnande "
                "ändrar inte denna kategori. Diagnos, orsak och vardaglig funktionsförmåga är inte bestämda av svaret.")
    if ident == "ulf_F556":
        snapshot = ("personans referensår " + str(reference_year)
                    if reference_year is not None else "personans aktuella referenstidpunkt")
        return ("Källans observation gäller 2022. I denna tilldelning överförs den historiska frekvensen "
                "som modellantagande till " + snapshot + ": svaret avser de senaste tolv månaderna i personans liv. "
                "Källåret anger inte när personans resa inträffade. Exakt resdatum är inte valt; "
                "aktuell reseprevalens har inte mätts på nytt.")
    if ident == "household_person_position" and value["position"] == "Bsamm":
        return ("Samboställningen är här en registerklassificering, inte ett svar från personen om en kärleksrelation. "
                "En separat självbeskriven relationsstatus får inte skrivas om utifrån denna hushållskod. "
                "Juridiskt civilstånd är ytterligare en skild uppgift.")
    if ident == "young_adult_relationship_status":
        return ("Detta är personens aktuella självbeskrivning av sin relationsstatus. "
                "Juridiskt civilstånd och registrerat sammanboende ersätter inte detta svar; "
                "varken boendeform eller en viss relationshistoria är tilldelad av måttet.")
    return None


def _precise_statement(a, statement):
    """Make reviewed assigned meanings adjacent to their values, not a blacklist."""
    ident, value = a["id"], a["value"]
    if ident == "ulf_E224":
        return ("Saknar tillgång till bil på grund av kostnaden." if value == "yes" else
                "Uppger inte att tillgång till bil saknas på grund av kostnaden.")
    if ident == "ulf_E216":
        meal = "en måltid med kött, kyckling, fisk eller vegetariskt alternativ varannan dag"
        return ("Har inte råd med " + meal + "." if value == "yes" else
                "Uppger inte kostnadshindret för " + meal + ".")
    if ident == "health_good_general_health":
        return ("Självskattad allmän hälsa: bra eller mycket bra; vilket av dessa svar är inte tilldelat."
                if value == "meets_measure" else
                "Självskattad allmän hälsa: varken bra eller mycket bra; vilket av de övriga svaren är inte tilldelat.")
    return statement


def _precise_screen_boundary(a):
    ident, value = a["id"], a["value"]
    if ((ident == "alcohol_use_and_screen" and value in ("less_weekly_below_screen", "weekly_below_screen")) or
            (ident == "drug_use_and_screen" and value == "use_below_screen")):
        return "Bruk är tilldelat, men färre än två självrapporterade kriterier. Påverkan på vardag, arbete eller ekonomi är inte fastställd av detta svar."
    if ident == "gambling_participation_and_risk" and value != "no_gambling":
        return "Spel under året och en screeningnivå är tilldelade. Exakta förluster, följder för familjen och tidigare spelhistoria är inte fastställda."
    return None


def _object_states(fields):
    """An explicit finite product schema; extra keys require a fresh review."""
    def accepts(value):
        return (isinstance(value, dict) and set(value) == set(fields) and
                all(isinstance(value[k], str) and value[k] in states for k, states in fields.items()))
    return accepts


BOAT_TYPES = frozenset(("canoe_kayak", "rowboat", "open_motor_under_10hp", "tender", "motor_dayboat",
    "sail_no_overnight", "sail_temporary_overnight", "cabin_motorboat", "cabin_sail_or_motorsailer",
    "personal_watercraft", "sup_surf_kite_foil_board", "other_unspecified"))


def _boat_inventory(value):
    return (isinstance(value, list) and 1 <= len(value) <= 4 and all(
        isinstance(v, dict) and set(v) == {"type", "type_sv", "condition"} and
        isinstance(v["type"], str) and v["type"] in BOAT_TYPES and
        isinstance(v["type_sv"], str) and
        isinstance(v["condition"], str) and v["condition"] in {"seaworthy", "repair_needed", "scrap"}
        for v in value))


def _condition(a):
    value = a.get("conditioning")
    if value is None:
        distribution = a.get("distribution")
        value = distribution.get("conditioning") if isinstance(distribution, dict) else None
    return value if isinstance(value, dict) else {}


def _crime_window(a):
    """Review only the adapter's age-15 cohort window, with explicit censoring."""
    match = re.fullmatch(r"recorded decisions from age 15 through age (\d+), source cohort (\d{4}) "
                         r"\((\d{4})–(\d{4})\); later history unknown", a.get("reference_period", ""))
    if not match:
        return False
    cutoff, birth, start, end = map(int, match.groups())
    c = _condition(a)
    age, persona_birth = c.get("age"), c.get("birth_year")
    return (cutoff in {15, 17, 20, 25, 30, 35, 40, 45, 50, 55, 60, 65} and
            1958 <= birth <= 2007 and 1973 <= start <= end <= 2023 and
            start == birth + 15 and end == birth + cutoff and a.get("reference_year") == 2023 and
            type(age) is int and type(persona_birth) is int and cutoff <= age and
            c.get("through_age") == cutoff and c.get("source_birth_year") == birth and
            c.get("source_decision_years") == [start, end] and
            c.get("persona_history_years") == [persona_birth + 15, persona_birth + cutoff] and
            c.get("unobserved_later_ages") == ([cutoff + 1, age] if cutoff < age else []))


def _contract(unit, periods, states):
    return {"unit": unit, "periods": frozenset((periods,)) if isinstance(periods, str) else periods,
            "states": frozenset(states) if not callable(states) else states}


YES_NO = ("yes", "no")
MEETS = ("meets_measure", "does_not_meet_measure")
PARENT_LOSS = ("none", "mother_only", "father_only", "both")
SELF_REPORT = "current self-report"
YEAR_WINDOW = "past 12 months"
AFFORDABILITY = "current circumstances or affordability"
# Contracts are handwritten from the frozen sampler definitions, not inferred
# from input labels/notes or from a list of states supplied by the input itself.
# Every mapped component needs all three contracts before compacting it.
CONTRACTS = {
    "religious_service_attendance_frequency": _contract("person", YEAR_WINDOW, ("at_least_monthly", "some_but_less_than_monthly", "none_in_year")),
    CHILD_FAMILY_ID: _contract("person", (CHILD_FAMILY_PERIOD,), CHILD_FAMILY_STATES),
    CHILD_HEALTH_ID: _contract("person", SELF_REPORT, CHILD_HEALTH_STATES),
    **{i: _contract("person", YEAR_WINDOW, FREQUENCIES) for i in FREQUENCY_IDS},
    **{i: _contract("person", "current", YES_NO) for i in MEMBERSHIP_IDS},
    **{i: _contract("person", YEAR_WINDOW, YES_NO) for i in (*HOLIDAY_IDS, *VOLUNTEER_IDS)},
    **{i: _contract("person", AFFORDABILITY, YES_NO) for i in RESOURCE_DEFINITIONS},
    **{i: _contract("person", SELF_REPORT, ("daily", "occasional", "not_current"))
       for i in ("smoking_current", "snus_current", "vaping_current")},
    **{i: _contract("person", SELF_REPORT, ("below_threshold", "lower_severity", "higher_severity"))
       for i in ("health_sleep_severity", "health_anxiety_severity", "health_stress_severity")},
    "som_political_interest": _contract("person", "current", YES_NO),
    "som_demonstration": _contract("person", YEAR_WINDOW, YES_NO),
    "sexual_orientation_self_description": _contract("person", SELF_REPORT,
        ("heterosexual", "homosexual", "bisexual", "pansexual", "asexual", "declines_categorisation", "uncertain")),
    "gender_identity_self_description": _contract("person", SELF_REPORT,
        ("woman", "man", "nonbinary", "declines_categorisation", "uncertain")),
    **{i: _contract("person", SELF_REPORT, ("yes", "not_reported_yes"))
       for i in ("trans_experience_self_report", "intersex_variation_self_report")},
    "orientation_disclosure": _contract("person", SELF_REPORT,
        ("fully_as_open_as_wanted", "partly", "remaining_states_not_extracted")),
    "young_adult_relationship_status": _contract("person", SELF_REPORT,
        ("single", "one_relationship", "multiple_parallel_relationships", "other")),
    "parental_education_background": _contract("person", SELF_REPORT, _object_states({
        p: ("pre_upper_secondary", "upper_secondary", "higher_education") for p in ("mother", "father")})),
    "belief_in_god": _contract("person", "current belief", YES_NO),
    **{i: _contract("person", YEAR_WINDOW, ("yes", "not_reported_yes"))
       for i in ("weekly_prayer", "monthly_religious_attendance")},
    "church_of_sweden_membership": _contract("person", "year-end 2025", YES_NO),
    "personal_religious_affiliation": _contract("person", "2024",
        ("christian", "muslim", "jewish", "buddhist", "hindu", "other", "unaffiliated", "not_stated")),
    "religion_personal_importance": _contract("person", "2024", ("very", "somewhat", "not_very", "not_at_all", "not_stated")),
    "ulf_economic_ease": _contract("person", AFFORDABILITY, ("difficulty", "ease", "other_response")),
    "ulf_paid_leisure": _contract("person", AFFORDABILITY, ("participates", "cannot_afford", "other_nonparticipation")),
    "ulf_F556": _contract("person", YEAR_WINDOW, YES_NO),
    "enforcement_debt": _contract("person", "2025-12-31", YES_NO),
    "alcohol_use_and_screen": _contract("person", YEAR_WINDOW,
        ("no_use", "less_weekly_below_screen", "less_weekly_screen_positive", "weekly_below_screen", "weekly_screen_positive")),
    "drug_use_and_screen": _contract("person", YEAR_WINDOW, ("no_reported_use", "use_below_screen", "use_screen_positive")),
    "gambling_participation_and_risk": _contract("person", YEAR_WINDOW,
        ("no_gambling", "gambling_score_zero", "pgsi_1_2", "pgsi_3_7", "pgsi_8_plus")),
    "health_depression_doctor_history": _contract("person", YEAR_WINDOW, MEETS),
    "health_good_general_health": _contract("person", SELF_REPORT, MEETS),
    "health_good_mental_wellbeing": _contract("person", "past two weeks", MEETS),
    "health_disability_status": _contract("person", SELF_REPORT,
        ("no_self_reported_disability", "disability_not_classified_reduced", "disability_reduced_capacity")),
    "crime_person_victimization": _contract("person", "calendar year 2025", ("reported_victimization", "no_reported_victimization")),
    **{i: _contract("person", _crime_window, YES_NO)
       for i in ("crime_recorded_lagforing_history", "crime_recorded_fraud_history")},
    "household_person_position": _contract("person", "31 December 2025", _object_states({
        "household_type": ("ESUB", "ESMB25", "ESMB24", "SMUB", "SBMB25", "SBMB24", "OVRIUB", "ÖMB25", "ÖMB24", "SAKNAS"),
        "position": ("BBarn", "Bensf", "Bensm", "Bsamm", "Bgift", "Bbild", "Bovri")})),
    "household_resident_child_count_group": _contract("person_in_household", "31 December 2025", ("UB", "M1B", "M2B", "M3+B", "SAKNAS")),
    "person_registered_housing_form": _contract("person", "31 December 2025", HOUSING_LABELS),
    "registered_own_child_count_group": _contract("person", frozenset(("2018", "2018; 2025")), ("zero", "one", "two", "three", "four_or_more")),
    "childlessness_by_age": _contract("person", "registered parenthood status in 2023", YES_NO),
    "foreign_birth_country": _contract("foreign_born_person", "31 December 2025", (
        "AF AL DZ AD AO AG AR AM AU AZ BS BH BD BB BY BE BZ BJ BM BT BO BA BW BR VG BN BG BF BI CF CL CO CR CY DK CD DJ DM DO EC EG GQ SV CI ER EE SZ ET FJ PH FI FR AE GB US GA GM GE GH GI GR GD GT GN GW GY HT HN HK IN ID IQ IR IE IS IL IT JM JP YE JO YU KH CM CA CV KZ KE CN KG KI KM CG XK HR CU KW LA LS LV LB LR LY LI LT LU MG MW MY MV ML MT MA MH MR MU MX MZ MD MC MN ME MM NA NR NL NP NI NE NG KP MK NO NZ OM PK PW PS PA PG PY PE PL PT QA RO RW RU KN LC VC SB WS SM ST SA CH SN RS CS SC SL SG SK SI SO SU ES LK SD SR ZA KR SS SY TJ TW TZ TD TH CZ QT TG TO TT TN TR TM DE UG UA HU UY UZ VU VE VN ZM ZW AT ÖOF".split())),
    "migration_residence_history": _contract("foreign_born_person", "2025", _object_states({
        "years_in_sweden": ("630", "640", "650", "660"), "latest_residence_ground": ("130", "140", "150", "160", "170", "180", "190")})),
    "parental_loss_by_current_age": _contract("person", "2025", PARENT_LOSS),
    "parental_loss_by_age18": _contract("person", "birth cohorts 1975,1985,1995,2005 observed through 2023", PARENT_LOSS),
    **{i: _contract("household", "2024", YES_NO) for i in
       ("household_pet_any", "household_pet_dog", "household_pet_cat", "household_pet_small")},
    **{i: _contract("pet_owning_household", "2024", ("one", "two", "three_or_more"))
       for i in ("household_dog_count_group", "household_cat_count_group")},
    **{i: _contract("household", "2025", YES_NO) for i in ("household_boat", "household_sailboat")},
    "household_boat_count_group": _contract("boat_owning_household", "2025", ("one", "two", "three", "four_or_more")),
    "household_boat_inventory": _contract("boat_objects_in_household", "2025", _boat_inventory),
    "boat_club_household": _contract("boat_owning_household", "2025", YES_NO),
    "boating_participation": _contract("person", YEAR_WINDOW, YES_NO),
    "boat_ownership_use_relationship": _contract("person_in_household", "2025", BOAT_RELATION_SV),
}
CONTRACTS["ulf_E212"] = _contract("person", YEAR_WINDOW, YES_NO)


def _matches_contract(a):
    if a['id'] == 'religious_service_attendance_frequency' and (
            a.get('source_ids') != ['som_religious_practice_2025'] or a.get('reference_year') != 2025):
        return False
    contract = CONTRACTS.get(a["id"])
    if contract is None or a["unit"] != contract["unit"] or not isinstance(a["reference_period"], str):
        return False
    periods, states = contract["periods"], contract["states"]
    if not (periods(a) if callable(periods) else a["reference_period"] in periods):
        return False
    value = a["value"]
    if not (states(value) if callable(states) else isinstance(value, str) and value in states):
        return False
    if a["id"] in ("parental_loss_by_age18", "parental_loss_by_current_age"):
        window = a.get("event_age_window")
        if not (isinstance(window, list) and len(window) == 2 and all(type(x) is int for x in window) and
                window[0] == 0 and 0 <= window[1] <= 21):
            return False
        if a["id"] == "parental_loss_by_age18" and window != [0, 18]:
            return False
    return True


def _human(value):
    if isinstance(value, str):
        return value
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def _statement(a):
    ident, value = a["id"], a["value"]
    if not _matches_contract(a):
        return None
    if ident == CHILD_FAMILY_ID:
        if (a.get("measurement_semantics_version") != CHILD_FAMILY_SEMANTICS or
                a.get("source_ids") != [CHILD_FAMILY_SOURCE] or
                a.get("reference_year") != CHILD_FAMILY_YEAR):
            return None
        return "Registrerad familjetyp för barnet: " + CHILD_FAMILY_LABELS[value] + "."
    if ident == CHILD_HEALTH_ID:
        if (a.get("measurement_semantics_version") != CHILD_HEALTH_SEMANTICS or
                a.get("source_ids") != [CHILD_HEALTH_SOURCE] or
                a.get("reference_year") != CHILD_HEALTH_YEAR):
            return None
        return "Självskattad allmän hälsa: " + CHILD_HEALTH_LABELS[value] + "."
    if ident == "gambling_participation_and_risk" and "measurement_semantics_version" in a:
        # New measurements carry an explicit semantic contract. Do not silently
        # reinterpret an unknown future contract or historical unmarked labels.
        if a["measurement_semantics_version"] != PGSI_SEMANTICS_VERSION:
            return None
        return (a.get("label_sv", ident).strip() + ": " + PGSI_VALUE_LABELS[value] +
                " (under de senaste tolv månaderna).")
    if ident in REVIEWED_YEARS and a.get("reference_year") != REVIEWED_YEARS[ident]:
        return None
    if ident == "person_registered_housing_form":
        if (a.get("measurement_semantics_version") != HOUSING_SEMANTICS_VERSION or
                a.get("source_ids") != ["scb_person_housing_form_2025"]):
            return None
        return "Registrerad boendeform den 31 december 2025: " + HOUSING_LABELS[value] + "."
    label = a.get("label_sv", ident).strip()
    if ident in FREQUENCY_IDS:
        if value not in FREQUENCIES or a.get("reference_period") != "past 12 months":
            return None  # An unfamiliar state/window needs its complete notes.
        return f"{label}: {FREQUENCIES[value]} under de senaste tolv månaderna."
    if ident in RESOURCE_DEFINITIONS:
        if value not in ("yes", "no"):
            return None
        return RESOURCE_DEFINITIONS[ident] + (": ja." if value == "yes" else ": nej till detta hinder.")
    if ident == "boat_ownership_use_relationship":
        if value not in BOAT_RELATION_SV:
            return None
        return BOAT_RELATION_SV[value] + "."
    human = a.get("value_sv", value)
    period = PERIOD_SV.get(a.get("reference_period"))
    return f"{label}: {_human(human)}" + (f" ({period})" if period else "") + "."


def project_components(assignments, reference_year=None, *, precise=False, scope_clarifications=False):
    """Return a new prompt projection; never mutate input or drop selected IDs.

    Unknown component IDs and unreviewed states/windows retain the full assignment.
    Raw value/unit/period/origin are copied exactly, including dict/list/null values.
    Source-linked timelines keep their explicit age windows and censored intervals.
    """
    if type(scope_clarifications) is not bool:
        raise ValueError("scope_clarifications must be a boolean")
    if scope_clarifications and not precise:
        raise ValueError("scope_clarifications requires precise=True")
    if scope_clarifications and reference_year is not None and type(reference_year) is not int:
        raise ValueError("scope_clarifications requires an integer persona reference_year or None")
    items, shared, seen = [], {}, set()
    for a in assignments:
        if not isinstance(a, dict) or any(k not in a for k in PRESERVED):
            raise ValueError("Every active assignment must have id, value, origin, unit and reference_period")
        ident = a["id"]
        if not isinstance(ident, str) or not ident or ident in seen:
            raise ValueError("Assignment IDs must be nonempty and unique")
        seen.add(ident)
        if a.get("enabled") is False:
            raise ValueError("Disabled research rows are not active assignments")
        item = {k: copy.deepcopy(a[k]) for k in PRESERVED}
        for k in ("reference_year", "source_reference_periods", "event_age_window"):
            if a.get(k) is not None:
                item[k] = copy.deepcopy(a[k])
        statement = _statement(a) if ident in COMPONENT_RULES else None
        if scope_clarifications and ident in SCOPE_SOURCES:
            source_ids, source_year = SCOPE_SOURCES[ident]
            if a.get("source_ids") != source_ids or a.get("reference_year") != source_year:
                statement = None  # A revised source needs its own semantic review.
        if statement is None:
            # An unknown field or nested conditioning object may contain the only
            # scope definition. Do not guess that it is only sampling metadata.
            item = copy.deepcopy(a)
            item["projection"] = "full_assignment_fallback"
            item.setdefault("label_sv", ident)
            item.setdefault("value_sv", copy.deepcopy(a["value"]))
            item.setdefault("notes", [])
        else:
            item["sv"] = _precise_statement(a, statement) if precise else statement
            item["rule_ids"] = list(COMPONENT_RULES[ident])
            for rule in item["rule_ids"]:
                shared[rule] = RULES[rule]
            if ident == "gambling_participation_and_risk" and a.get("measurement_semantics_version") == PGSI_SEMANTICS_VERSION:
                # The enclosing projection contracts remain replayable for old
                # assignments. Only this explicitly versioned new row gets the
                # additional definition; archival rows retain their exact rules.
                item["measurement_semantics_version"] = PGSI_SEMANTICS_VERSION
                item["rule_ids"].append("pgsi_diagnosis_scope")
                shared["pgsi_diagnosis_scope"] = PGSI_DIAGNOSIS_SCOPE
            if ident == "person_registered_housing_form":
                item["measurement_semantics_version"] = HOUSING_SEMANTICS_VERSION
            if ident == CHILD_HEALTH_ID:
                item["measurement_semantics_version"] = CHILD_HEALTH_SEMANTICS
            if ident == CHILD_FAMILY_ID:
                item["measurement_semantics_version"] = CHILD_FAMILY_SEMANTICS
            if precise and ident == "ulf_E224":
                item["rule_ids"].append("car_access")
                shared["car_access"] = PRECISE_CAR_RULE
            if precise:
                boundary = _precise_screen_boundary(a)
                if boundary:
                    item["measurement_boundary_sv"] = boundary
            if scope_clarifications:
                boundary = _scope_boundary(a, reference_year)
                if boundary:
                    item["measurement_boundary_sv"] = boundary
                    item["rule_ids"].append("scope_realisation")
                    shared["scope_realisation"] = SCOPE_RULES["scope_realisation"]
                    if ident == "household_person_position":
                        item["rule_ids"].append("scope_household_inference")
                        shared["scope_household_inference"] = SCOPE_RULES["scope_household_inference"]
            condition = _condition(a)
            if condition.get("scope_transport") or condition.get("prior_reasons"):
                item["scope"] = "Källans personkrets/tidskohort har överförts med modellantagande; inte direkt uppmätt för denna undergrupp."
            if ident in ("crime_recorded_lagforing_history", "crime_recorded_fraud_history"):
                item["history_scope"] = {k: copy.deepcopy(condition[k]) for k in
                    ("through_age", "persona_history_years", "unobserved_later_ages") if k in condition}
        items.append(item)
    result = {"version": VERSION_SCOPE if scope_clarifications else VERSION_PRECISE if precise else VERSION,
              "global_rules": list(GLOBAL_RULES), "items": items, "shared_rules": shared}
    if reference_year is not None:
        result["persona_reference_year"] = copy.deepcopy(reference_year)
    return result


def size_counts(value):
    text = json.dumps(value, ensure_ascii=False, separators=(",", ":"))
    return {"characters": len(text), "whitespace_words": len(text.split())}


def measure_run(run):
    """Compare actual selected candidate components, without writing any files."""
    from rich_pipeline import compact_components
    run = Path(run)
    rows = json.loads((run / "sampled.json").read_text())
    measurements = []
    for row in rows:
        assignments, selection = row["components"]["assignments"], "sampled"
        candidate = run / "stages" / row["id"] / "candidates.json"
        if candidate.exists():
            document = json.loads(candidate.read_text())
            selection = document["selected"]
            assignments = document[selection]
        projected = project_components(assignments, row["base"]["grounded_dossier"]["population_reference_year"])
        measurements.append({"id": row["id"], "name": row["base"]["name"], "selection": selection,
            "assignments": len(assignments), "fallback_count": sum("projection" in a for a in projected["items"]),
            "before": size_counts(compact_components(assignments)), "after": size_counts(projected)})
    totals = {side: {unit: sum(r[side][unit] for r in measurements)
                     for unit in ("characters", "whitespace_words")} for side in ("before", "after")}
    return {"projection_version": VERSION, "run": str(run), "n": len(rows), "people": measurements,
            "totals": totals, "reduction_fraction": {u: 1 - totals["after"][u] / totals["before"][u]
                for u in totals["before"] if totals["before"][u]},
            "interpretation": "Serialized Unicode characters and whitespace-delimited words only, not tokenizer counts or inference cost. Full source-rich sidecars are unchanged. No generation-quality or population-readiness claim."}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(measure_run(args.run), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
