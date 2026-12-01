"""Rich biography stages with preserved empirical, editorial and fictional origins.

The development recipe deliberately exposes its uncalibrated editor drift. It is
not a population certification; cohort selection/calibration is a separate gate.
"""
import copy
import hashlib
import json
import random
import re
from collections import Counter
from functools import lru_cache
from graphlib import CycleError, TopologicalSorter
from pathlib import Path

from grounded_population import FIELDS, PopulationSampler
from inference_client import GroundedClient, completion_failure
from rich_assessment import (LIFE_AUDIT_SYSTEM, REVIEW_SYSTEM as GROUNDED_REVIEW_SYSTEM,
                             reference_pack, validate_assessment)
from rich_family import FAMILY_PROMPT, family_diagnostics, validate_family
from rich_request_representation import (VERSION as REQUEST_REPRESENTATION_VERSION,
                                         payload_text, assistant_text)
from rich_origin_repair import repair_origin_labels
from rich_model_policy import stage_tokens

ROOT = Path(__file__).resolve().parents[1]
RECIPE = "rich-swedish-development-0.24"
SCOPED_RECIPE = "rich-swedish-development-0.18"
PRACTICES_RECIPE = "rich-swedish-development-0.19"
INTERACTIONS_RECIPE = "rich-swedish-development-0.20"
RELATIONSHIPS_RECIPE = "rich-swedish-development-0.21"
CHILD_HEALTH_RECIPE = "rich-swedish-development-0.22"
CHILD_FAMILY_RECIPE = "rich-swedish-development-0.23"
RELIABILITY_RECIPE = "rich-swedish-development-0.24"
ORIGIN_REPAIR_RECIPE = "rich-swedish-development-0.25"
PERSONALITY_RECIPE = "rich-swedish-development-0.26"
ASPECT_RECIPE = "rich-swedish-development-0.27"
JOINT_PERSONALITY_RECIPE = "rich-swedish-development-0.28"
HISTORY_PERSONALITY_RECIPE = "rich-swedish-development-0.29"
RELIGIOUS_PRACTICE_RECIPE = "rich-swedish-development-0.30"
HISTORY_PERSONALITY_RECIPES = frozenset((HISTORY_PERSONALITY_RECIPE, RELIGIOUS_PRACTICE_RECIPE))
JOINT_PERSONALITY_RECIPES = frozenset((JOINT_PERSONALITY_RECIPE, *HISTORY_PERSONALITY_RECIPES))
ASPECT_RECIPES = frozenset((ASPECT_RECIPE, *JOINT_PERSONALITY_RECIPES))
PERSONALITY_RECIPES = frozenset((PERSONALITY_RECIPE, *ASPECT_RECIPES))
ORIGIN_REPAIR_RECIPES = frozenset((ORIGIN_REPAIR_RECIPE, *PERSONALITY_RECIPES))
RELIABILITY_RECIPES = frozenset((RELIABILITY_RECIPE, *ORIGIN_REPAIR_RECIPES))
RELATIONSHIPS_RECIPES = frozenset((RELATIONSHIPS_RECIPE, CHILD_HEALTH_RECIPE, CHILD_FAMILY_RECIPE,
                                    *RELIABILITY_RECIPES))
INTERACTIONS_RECIPES = frozenset((INTERACTIONS_RECIPE, *RELATIONSHIPS_RECIPES))
PRACTICES_RECIPES = frozenset((PRACTICES_RECIPE, *INTERACTIONS_RECIPES))
SCOPED_RECIPES = frozenset((SCOPED_RECIPE, *PRACTICES_RECIPES))
LEGACY_LIFE_VALIDATION_VERSION = "context-references-timeline-0.2"
LIFE_VALIDATION_VERSION = "context-references-timeline-origin-0.3"
ORIGIN_REPAIR_LIFE_VALIDATION_VERSION = "context-references-timeline-origin-repair-0.4"
LIFE_SCHEMA_VERSION = "connected-life-1.1"
SUPPORTED_LIFE_SCHEMAS = frozenset(("connected-life-1.0", LIFE_SCHEMA_VERSION))
WRITER_MODEL = "nvidia/google/gemma-4-31b-it"
REVIEWER_MODEL = "azure/anthropic/claude-sonnet-4-6"
WRITER_STYLES = ("legacy", "swedish-guide-v1", "swedish-guide-v3")

EDITOR_SYSTEM = """Du granskar en fiktiv persons samlade biografiska förutsättningar i dagens Sverige.
Statistiska komponenter kan ge en dålig kombination. Du får faktiskt ändra enstaka
komponentvärden när helheten är motsägelsefull eller mycket osannolik. Behåll också
ovanliga men trovärdiga personer. Gör minsta användbara ändring. Du behöver inte
göra alla typiska, lyckliga, olyckliga eller sammanhängande på ett prydligt sätt.
Skilj på hård motsägelse, mycket osannolik kombination och en kombination som bara
är ovanlig. Ange konkret vad som krockar. Ditt omdöme är inte en uppmätt sannolikhet.
Läs måttens betydelse och tidsperiod: en aktivitet senaste året är inte en identitet,
ett negativt tröskelvärde betyder inte aldrig och ett registermått är inte en känsla.
Statistiska tabeller kan gälla olika frågor. Hitta inte på nya källor.
Subjektivt lätt att få ekonomin att gå ihop betyder inte att ha råd med allt.
Att avstå semester eller en viss fritidsutgift är därför inte automatiskt en hård
motsägelse. Du får ändå göra en motiverad helhetsbedömning av mycket osannolika
kombinationer; redovisa då modellomdömet som sådant och behåll möjliga undantag.
En katalog med många mått kan innehålla både styrkor och begränsningar. Försök inte
göra hela livet fattigt eller välmående bara för att ett enskilt mått pekar dit.
Grunduppgifter såsom ålder, ort och högsta avslutade utbildning ändras inte i denna
etapp. Komponenter får ändras till ett av sina angivna möjliga värden.
Svara med JSON: {"classification":"ordinary|unusual_credible|very_unlikely|incoherent",
"reason":"kort motivering", "edits":[{"id":"komponent-id","value":"nytt värde",
"reason":"vad ändringen löser", "basis":"model_judgment|empirical_dependency"}],
"retained_unusual":[{"ids":["komponent-id"],"reason":"varför detta fungerar"}]}.
En tom ändringslista är helt giltig. Skriv endast JSON."""

LIFE_SYSTEM = """Du bygger ett rikt livsunderlag för en fiktiv person i samtida Sverige. Indata är base, components, narrative_priorities och life_schema_version. Läs dem som en helhet. Uppgifterna beskriver en syntetisk person; de är inte observationer av en verklig individ. Använd din kunskap om svenska vardagsliv för att ge de tilldelade förutsättningarna ett mänskligt sammanhang.

Bygg ett förråd av användbart berättelsestoff, som en skribent kan forma till ett fylligt personporträtt. details är råmaterial från livet. Låt varje passage handla om något avgränsat som faktiskt går att berätta: personer som gör något tillsammans, en erfarenhet, ett arbetsmoment, en vana eller ett val. En kort sakuppgift kan stå själv; handlingar som hör ihop får bilda en längre passage. Omkring 700–1000 ord berättande material är en riktning för fyllighet, inte en kvot. Antalet passager och deras längd följer innehållet. Skriv inte en minibiografi per livsområde eller en sammanfattande värdering av personen.

Ge skribenten både något att säga och något att utveckla. Om personen träffar en vän: vilka är de för varandra, vad gör de och vad händer när de ses? Om en förmåga spelar roll: vilken uppgift använder personen den till? Välj själv vilka trådar som förtjänar utrymme. Knyt gärna ihop några detaljer genom samma människa eller syssla, men låt annat i livet stå fritt. Varken föremålsfärger eller slutsatser om trygghet, balans och personlig utveckling kan ersätta själva innehållet. Små känslor och reaktioner får finnas kvar utan förklaring eller sensmoral. En uppgift om god hälsa eller tro behöver inte göras till orsak till arbetet, intressena eller personligheten.

Två exempel på råmaterialets konkretion, inte innehåll att kopiera: »Hennes syster brukar komma med cykeln när bromsarna börjar ta dåligt. De vänder den upp och ner på gården; systern håller i framhjulet medan hon justerar vajern. Efteråt följer de varandra en bit till affären.« »Han spelar kort med två gamla arbetskamrater. De turas om att bjuda hem varandra. Hos honom står kaffet framme när de kommer; själva kortleken tar en av de andra med sig.« Sådant material anger vad som händer och vilka som deltar. Andra liv har helt andra sysslor och relationer; alla behöver inte en episod, ett problem eller en särskild egenhet.

narrative_priorities pekar ut valda uppgifter att ge utrymme. Utveckla dem normalt i materialet och håll dem spårbara med anchor_ids. Betydelsefull livshistoria eller en ovanlig kombination ska inte försvinna bland vanliga aktivitetsuppgifter. Vanliga vanor kan få olika tyngd i olika liv. Urvalet är ingen beställning av sorg, framgång eller en viss personlighet. Ett nöjt liv behöver ingen tillagd motgång; besvär kräver ingen försoning. Låt personen kunna vara hjälpsam, irriterad, likgiltig eller glad utan berättarens betyg.

base och components är fasta i detta steg. Följ deras betydelser, personkrets, tidsperioder och frekvensgränser även när de inte berättas ut. Luckor får fyllas med förenlig fiktion. Namn, bostadsområde och ursprung avgör inte identitet, tro eller beteende. Behåll ovanliga men möjliga kombinationer. Motiv och känslor är egna fiktiva val, inte följder som bevisas av ett medlemskap eller mätvärde.

Samordna household, timeline och details innan du svarar. Skilj egna barn från hushållets barn och ange relevanta relationer och boendeförhållanden. Samma barn ska ha förenliga åldrar genom hela underlaget. Bestäm en anhörigs nuvarande ålder en gång. Om födelsen tas med i tidslinjen, räkna personens ålder vid födelsen från deras åldersskillnad, med utrymme för ett års skillnad beroende på födelsedagar. Att bli förälder genom adoption eller att ett barn flyttar in är en annan händelse och behöver inte ske vid födelsen. Tidslinjen gäller inträffade händelser under personens faktiska livstid. Ålder 0 är ett spädbarn: dess vardag gäller omsorg, samspel och rörelser, inte skolminnen eller egna yrkesplaner. För andra åldrar följer vardagen deras aktuella situation; tidigare arbete får utvecklas när det är förenligt.

Redovisa betydande nya familjeuppgifter, identiteter, religion, sjukdomar, ekonomiska förhållanden, brott eller livshändelser i major_attributes som model_prior_assignment. Där behöver inte varje vanlig handling loggas. För redan tilldelade uppgifter behåller du deras ursprung och riktiga komponent-id. Använd base:-id för grundfakta. En ny betydande modelluppgift kan ha tom component_ids; empirical_assignment och derived kräver faktiskt stöd. Fyll inte liggaren med upprepningar.

details består av sammanhängande passager med unika id. significance anger innehållets betydelse i just detta liv: central bär viktig historia eller vardag, supporting utvecklar sammanhanget, incidental är en mindre uppgift. Inga fasta andelar gäller. anchor_ids hänvisar till befintliga komponenter, base:-id eller andra detaljer, aldrig till sig själv. Hela en rent härledd passage måste följa av stödet för att få origin derived, med minst ett giltigt ankare. När du tillför personer, omständigheter, motiv eller handlingar används fictional_elaboration, även när passagen också utvecklar förankrade fakta. Ankaren anger då sammanhang, inte statistiskt belägg för hela scenen.

Svara endast med giltig JSON enligt denna struktur. members har heltalsåldrar och boolesk co_resident; även relevanta familjemedlemmar som bor någon annanstans kan anges. Texten är livsunderlag, inte instruktioner till nästa skribent.

{"preferred_name":"namn","pronouns":"hon|han|hen|namn","current_activity":"aktuell vardag eller sysselsättning","family_accounting":{"version":"rich-family-0.1","own_children_complete":true,"resident_children_complete":true},"household":{"description":"boende och relationer","members":[{"id":"r1","name":"namn eller relation","relation":"relation till personen","age":0,"co_resident":true,"registered_own_child":false,"household_child_position":false}]},"timeline":[{"age":0,"event":"inträffad händelse"}],"major_attributes":[{"attribute":"kort namn","value":"uppgift","origin":"empirical_assignment|model_plausibility_edit|model_prior_assignment|derived","component_ids":[],"reason":"stöd eller uttryckligt modellantagande"}],"details":[{"id":"d01","text":"sammanhängande passage","anchor_ids":[],"origin":"fictional_elaboration|derived","significance":"central|supporting|incidental"}]}"""

LIFE_SYSTEM += "\n\n" + FAMILY_PROMPT


def editor_system(*, report_fixed_conflicts=False):
    """Keep historical editor instructions exact unless the new policy is enabled."""
    if not report_fixed_conflicts:
        return EDITOR_SYSTEM
    from rich_reliability import EDITOR_INSTRUCTION
    return EDITOR_SYSTEM + "\n\n" + EDITOR_INSTRUCTION


def life_system(*, editorial_material=False, work_before_life=False, explicit_timeline=False,
                relationship_context=None, reliable_references=False, personality=False):
    """Versioned development material without changing the preferred prose guide."""
    system = LIFE_SYSTEM
    if explicit_timeline:
        from rich_family import family_prompt
        system = system[:-len(FAMILY_PROMPT)] + family_prompt(explicit_timeline=True)
    if editorial_material:
        from rich_material import material_prompt
        start = system.index("\n\nBygg ett förråd")
        end = system.index("\n\nnarrative_priorities", start)
        system = system[:start] + "\n\n" + material_prompt() + system[end:]
        system = system.replace("details består av sammanhängande passager med unika id.",
                                "details består av konkreta anteckningar med unika id.")
        system = system.replace('"text":"sammanhängande passage","anchor_ids":[]',
                                '"text":"konkret sakuppgift eller sammanhängande handling","entrypoint_candidate":false,"anchor_ids":[]')
    if work_before_life:
        system += """

established_work anger det arbete som redan har valts för denna fiktiva person.
Om status är validated är titel, arbetsplats och arbetsuppgifternas betydelser
fasta modellval. Utveckla människor, erfarenheter och handgrepp runt det arbetet
utan att välja ett annat yrke eller arbetsområde. Arbetsfördelningen är fiktion,
inte uppmätta frekvenser. Låt bara de arbetsdetaljer som hjälper porträttet få
utrymme; livsunderlaget ska också rymma livet utanför arbetet. Kopiera inte hela
arbetsschemat till details. För andra statusvärden ska ingen detaljerad aktuell
arbetsprofil uppfinnas för att dölja luckan; använd de kända grunduppgifterna.
"""
    if relationship_context is not None:
        from rich_relationships import life_prompt
        addition = life_prompt(relationship_context)
        if addition:
            system += "\n\n" + addition
    if reliable_references:
        from rich_reliability import apply_life_reference_policy
        system = apply_life_reference_policy(system)
    if personality:
        if personality == "aspects":
            from rich_temperament_aspects import LIFE_APPENDIX
        else:
            from rich_temperament import LIFE_APPENDIX
        system += "\n\n" + LIFE_APPENDIX
    return system

WRITER_SYSTEM = """Skriv ett rikt porträtt av en fiktiv person i samtida Sverige. Du får base, components, life_record, narrative_priorities och writer_interface_version. Läs hela livet innan du fördelar materialet mellan textfälten. Skriv om personen, inte om hur underlaget är konstruerat.

Låt innehållet bestämma dispositionen. Välj en ingång som gör just detta liv begripligt och skriv vidare därifrån. Placera bostad, ålder och andra grunduppgifter där läsaren behöver dem. En relation eller erfarenhet får utvecklas över flera meningar. Andra delar kan sammanfattas. Omkring 600–850 ord totalt är en riktning för fyllighet, inte en kvot; fördela utrymmet efter materialet och ge varje fält användbart innehåll. Varierad meningslängd och styckeindelning ska följa tankegången.

De valda uppgifterna och episoderna i narrative_priorities ska normalt överleva konkret någonstans i helheten. Bevara också livsunderlagets centrala historia. En relation är mer än att personen ”är social”: behåll vilka som gör något tillsammans och vad det innebär i situationen. När en episod används ska dess meningsbärande handling eller reaktion finnas kvar. Byt inte ut den mot beröm, en färdighetsetikett eller en förklaring om välbefinnande. Det krävs inte att varje stödjande detalj eller komponent nämns. Ett förbigånget ämne finns kvar i den strukturerade personen.

Skriv naturlig, samtida svenska med konkreta verb. Visa handlag genom det som görs och låt små känslor stå för sig själva. Personen behöver varken framstå som föredömlig eller problemtyngd. Glädje får vara vanlig; irritation behöver ingen moralisk upplösning. Skriv inte rutinmässigt fram en nytta, lärdom eller framtidsambition som avslutning. En konkret detalj ska tillföra något, inte bara göra meningen längre.

Fälten är olika perspektiv på samma liv:
Porträtt ger närvaro och sammanhang. Bakgrund och sammanhang utvecklar erfarenheter eller relationer som betyder något nu; det är ingen obligatorisk redovisning av födelseland, tro och högtider. Arbetsliv och vardag visar faktisk sysselsättning och arbetsmoment, eller åldersanpassad skola, omsorg eller pensionärsvardag. Kunskaper och färdigheter visar hur något behärskas. Intressen låter läsaren förstå valda sysslor. Planer och ambitioner ger personens verkliga förhållande till framtiden, även när inget stort projekt finns. Rörelse och idrott samt Konst och kultur utvecklar utövande, åskådande eller upplevelser. Resor och utflykter kan gälla vardagliga utflykter. Mat och måltider handlar om måltidernas praktiska och sociala liv. Hälsa och omsorg visar de relevanta förhållandena och deras vardagspåverkan.

Låt återkommande människor och sysslor tillföra en ny sida när de återkommer. Samma sak i små omskrivningar fyller inte flera fält. Fältnamnen kräver inga nya diagnoser, vårdbesök, resedrömmar, sportintressen eller karriärmål. Ett spädbarns ålder gäller även framtidsfältet.

Grunduppgifter och komponenternas betydelser gäller genom hela texten. Följ deras tidsperioder, frekvenser och vem uppgiften avser. Använd livsunderlagets förenliga fiktion och bygg naturliga övergångar. Du får fylla vardagsluckor med förenliga små detaljer, exempelvis en måltid eller ett handgrepp, men ändra inte betydande familjeuppgifter, utbildning, yrke, identitet, religion, hälsa eller livshistoria. Ett påstående som går längre än sitt ankare får inte ersätta den tilldelade uppgiften. Behåll skillnaden mellan egna barn och boende, och mellan ett negativt enkätsvar och en fullständig livstidshistoria. Hitta inte på samband för att få alla uppgifter att förklara varandra. Källhänvisningar, mätkategorier och osäkerhetskommentarer hör inte till porträttet.

Svara endast med giltig JSON enligt strukturen nedan. Alla elva textvärden ska vara prosa med minst åtta ord vardera; detta är en teknisk nedre gräns, inte ett längdmål. kunskaper och intressen är korta listor över sådant som faktiskt framgår av texterna; välj relevant innehåll utan ett bestämt antal poster.

{"texter":{"Porträtt":"text","Bakgrund och sammanhang":"text","Arbetsliv och vardag":"text","Kunskaper och färdigheter":"text","Intressen":"text","Planer och ambitioner":"text","Rörelse och idrott":"text","Konst och kultur":"text","Resor och utflykter":"text","Mat och måltider":"text","Hälsa och omsorg":"text"},"kunskaper":["konkret förmåga"],"intressen":["konkret intresse eller uppmärksamhet"]}"""

REVIEW_SYSTEM = GROUNDED_REVIEW_SYSTEM + """
Läs också hela skills_and_expertise_list och hobbies_and_interests_list. Lokalisera
listfel med JSON-pointer och index. Kontrollera arbete mot established_work och
work_record: ett null-arbete eller catalogue_role_mismatch fastställer inte en
detaljerad nuvarande arbetsplats eller konkreta nuvarande arbetsuppgifter.
"""

LIFE_REPAIR_SYSTEM = LIFE_SYSTEM + """
Du får nu ett befintligt livsunderlag och ett granskningsförslag. Bedöm varje
anmärkning innan du ändrar: granskaren kan ha fel. Rätta verkliga motsägelser,
mätfel och tunnhet, men bevara rimlig vardagsfiktion och fungerande särdrag.
Returnera hela det förbättrade livsunderlaget, samma detalj-id där innehållet är
kvar, plus adjudications:[{issue_index:0,decision:"fix|retain",reason:"motivering"}]
för varje anmärkning. Ta inte bort relationer, konkreta detaljer eller hela
livsområden enbart för att sakna en egen statistisk tabell.
"""


def digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True,
                                    separators=(",", ":")).encode()).hexdigest()


@lru_cache(maxsize=None)
def source_code_hashes(root=ROOT):
    paths = sorted((Path(root) / "src").rglob("*.py"))
    return {str(p.relative_to(root)): hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}


def write_json(path, value):
    """Atomically replace a progress document, including across worker crashes."""
    import os
    import tempfile
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix=".json-write-", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            stream.write(json.dumps(value, ensure_ascii=False, indent=2) + "\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
        directory = os.open(path.parent, os.O_RDONLY)
        try:
            os.fsync(directory)
        finally:
            os.close(directory)
    finally:
        Path(temporary).unlink(missing_ok=True)


def write_fixed_json(path, value):
    """Selection receipts cannot be replaced before a changed request is rejected."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        StageRunner._durable_json_new(path, value)
    except FileExistsError:
        if json.loads(path.read_text()) != value:
            raise ValueError("Narrative inputs changed: use a new run directory")


def writer_contract(writer_style="legacy", *, integrated=False, brief="full"):
    """Identify a writer independently of life construction and output mapping."""
    if writer_style in ("swedish-guide-v1", "swedish-guide-v3"):
        from rich_styleguide import contract
        return contract(writer_style, integrated=integrated, brief=brief)
    if brief != "full":
        raise ValueError("Alternative writer briefs require a Swedish style-guide writer")
    if writer_style != "legacy":
        raise ValueError("Unsupported writer style: " + str(writer_style))
    from rich_writer_interface import VERSION
    return {"style": "legacy", "version": "legacy-writer-0.10",
            "payload_version": "full-life-writer-0.12" if integrated else "full-life-writer-0.10",
            "prompt_sha256": hashlib.sha256(WRITER_SYSTEM.encode()).hexdigest(),
            "max_tokens": 7000, "temperature": 0.7, "writer_interface": VERSION}


def generation_contract(writer_style="legacy", *, work_before_life=False, editorial_material=False,
                        writer_brief="full", recipe=RECIPE, everyday_practices=False,
                        practice_interactions=False, relationship_context=False, birth_chronology=False,
                        persist_joint_state=False, recondition_history=False, migration_scenario=None,
                        name_model="independent"):
    from rich_context import VERSION as context
    from rich_salience import VERSION as salience
    from rich_writer_interface import VERSION as writer
    result = {"life_schema": LIFE_SCHEMA_VERSION,
              "life_validation": (ORIGIN_REPAIR_LIFE_VALIDATION_VERSION if recipe in ORIGIN_REPAIR_RECIPES else
                                  LIFE_VALIDATION_VERSION if recipe in RELIABILITY_RECIPES
                                  else LEGACY_LIFE_VALIDATION_VERSION), "context": context,
              "narrative_selection": salience, "writer_interface": writer}
    if name_model not in {"independent", "dependent", "evidence", "family-birthplaces"}:
        raise ValueError("Unknown name model")
    if name_model == "dependent":
        from rich_name_dependencies import KEY, VERSION
        result[KEY] = VERSION
    if name_model == "evidence":
        from rich_name_evidence_sampler import KEY, VERSION
        result[KEY] = VERSION
    if name_model == "family-birthplaces":
        from rich_name_birthplaces import KEY, VERSION
        result[KEY] = VERSION
    if migration_scenario is not None:
        from rich_migration_integration import KEY, VERSION, check_options
        check_options(migration_scenario, recipe)
        result[KEY] = VERSION
    if persist_joint_state:
        if recipe not in HISTORY_PERSONALITY_RECIPES:
            raise ValueError("Joint state persistence requires recipe 0.29 or 0.30")
        from rich_personality_state_integration import KEY, VERSION
        result[KEY] = VERSION
    if recondition_history:
        if recipe not in HISTORY_PERSONALITY_RECIPES or not persist_joint_state:
            raise ValueError('History reconditioning requires recipe 0.29/0.30 and persisted joint state')
        from rich_recondition_integration import KEY, VERSION
        result[KEY] = VERSION
    if birth_chronology:
        if recipe != RELIGIOUS_PRACTICE_RECIPE:
            raise ValueError("Birth chronology requires explicit recipe 0.30")
        from rich_birth_chronology import VERSION, VALIDATION_POLICY
        result.update(birth_chronology=VERSION, life_validation=VALIDATION_POLICY)
    if recipe == RELIGIOUS_PRACTICE_RECIPE:
        from rich_religious_practice import VERSION as attendance_version
        result["religious_practice"] = attendance_version
    if recipe in RELIABILITY_RECIPES:
        from rich_reliability import REFERENCE_POLICY, EDITOR_POLICY
        result.update(life_references=REFERENCE_POLICY, editor_policy=EDITOR_POLICY)
    if recipe in ORIGIN_REPAIR_RECIPES:
        from rich_origin_repair import VERSION as origin_repair_version
        result["origin_repair"] = origin_repair_version
    if recipe in PERSONALITY_RECIPES:
        from rich_personality import VERSION as personality_version
        if recipe in ASPECT_RECIPES:
            from rich_personality_aspects import VERSION as aspects_version
            from rich_temperament_aspects import VERSION as temperament_version
            result["aspect_model"] = aspects_version
        else:
            from rich_temperament import VERSION as temperament_version
        result["personality_model"] = personality_version
        result["temperament"] = temperament_version
        if recipe in JOINT_PERSONALITY_RECIPES:
            from rich_personality_joint import VERSION as joint_version
            from rich_personality_target import VERSION as target_version
            result.update(personality_joint=joint_version, personality_target=target_version)
        if recipe in HISTORY_PERSONALITY_RECIPES:
            from rich_personality_history_integration import POLICY
            result["personality_history"] = POLICY
    integrated = work_before_life or editorial_material
    if integrated:
        from rich_context import VERSION_PRECISE
        result["context"] = VERSION_PRECISE
        if recipe in SCOPED_RECIPES:
            from rich_context import VERSION_SCOPE
            result["context"] = VERSION_SCOPE
    if recipe in SCOPED_RECIPES:
        from rich_family import TIMELINE_PROMPT_VERSION
        result["life_prompt"] = TIMELINE_PROMPT_VERSION
    if work_before_life:
        result["work"] = "prelife-work-1.0"
    if editorial_material:
        from rich_material import MATERIAL_VERSION, ENTRYPOINT_VERSION
        result.update(life_material=MATERIAL_VERSION, entrypoint=ENTRYPOINT_VERSION)
    if practice_interactions and (not everyday_practices or recipe not in INTERACTIONS_RECIPES):
        raise ValueError("Practice interactions require recipe 0.20 or 0.21 everyday practices")
    if everyday_practices:
        if recipe not in PRACTICES_RECIPES or not editorial_material:
            raise ValueError("Everyday practices require recipe 0.19, 0.20 or 0.21 concrete life notes")
        from rich_practices import VERSION as practices_version, INTERACTIONS_VERSION
        result["everyday_practices"] = INTERACTIONS_VERSION if practice_interactions else practices_version
    if relationship_context:
        if recipe not in RELATIONSHIPS_RECIPES or writer_style == "legacy" or writer_brief not in ("full", "budget-canonical"):
            raise ValueError("Relationship context requires recipe 0.21 onward and a full Swedish guide writer")
        from rich_relationships import VERSION as relationship_version
        result["relationship_context"] = relationship_version
    chosen = writer_contract(writer_style, integrated=integrated, brief=writer_brief)
    # Preserve the legacy contract shape. Opt-in runs explicitly identify their
    # different prompt/projection; they cannot masquerade as legacy export input.
    if writer_style != "legacy":
        result.update(writer_style=writer_style, writer_contract=chosen)
    return result


def parse_json(text):
    text = text.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*", "", text, flags=re.I)
        text = re.sub(r"\s*```$", "", text)
    def unique_keys(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError("Duplicate JSON key: " + key)
            result[key] = value
        return result

    value = json.loads(text, object_pairs_hook=unique_keys)
    if not isinstance(value, dict):
        raise ValueError("Expected a JSON object")
    return value


def name_model_for_base(base):
    if base.get("family_birthplace_receipt"):
        return "family-birthplaces"
    return {"dependent-names-1.0": "dependent", "evidence-names-2.0": "evidence"}.get(
        base.get("naming_receipt", {}).get("version"), "independent")


def base_context(row, *, precise=False):
    keys = ("name", "age", "age_is_lower_bound", "sex", "marital_status", "education_level",
            "occupation", "occupation_code", "industry", "employment_status", "country_of_birth",
            "background", "kommun", "lan")
    result = {k: row.get(k) for k in keys}
    result["reference_year"] = row["grounded_dossier"]["population_reference_year"]
    result["employment_note"] = "null means not established, not unemployed or retired"
    if row.get("family_birthplace_receipt") or row.get("naming_receipt", {}).get("version") in {"dependent-names-1.0", "evidence-names-2.0"}:
        result["name_note"] = ("Behåll det tilldelade fullständiga namnet. Namnkombinationen är modellerad; "
                               "den fastställer inte etnicitet, tro, språk eller en viss familjehistoria. "
                               "Hitta inte på adoption, giftermål eller namnbyte för att förklara namnet.")
    if row.get("family_birthplace_receipt"):
        result["parent_birth_countries"] = row["parent_birth_countries"]
        result["family_birthplace_note"] = (
            "Födelseländer är syntetiska modellutfall. Okända föräldraländer förblir okända; "
            "namnet fastställer inte etnicitet, språk eller religion.")
    # Zero is a valid observed age, never a missing-value sentinel. Include a
    # human-readable boundary beside it so household age groups cannot replace it.
    if row.get("age") == 0:
        result["age_interpretation"] = "spädbarn, under ett år; ålder 0 är känd och får inte ersättas"
    from rich_health_crime import base_health_context
    result["health_observations"] = [{k: a.get(k) for k in ("indicator", "value", "reference_period", "measurement_note")}
                                     for a in base_health_context(row)]
    if precise:
        from rich_context import base_measurement_notes
        result["measurement_notes"] = base_measurement_notes(row)
    return result


def compact_components(assignments):
    # Repeated source caveats used to consume most of the model context. Retain
    # each complete caveat once, with explicit per-component references.
    shared, note_ids, items = {}, {}, []
    for assignment in assignments:
        item = {k: assignment.get(k) for k in ("id", "label_sv", "value", "value_sv", "origin",
                                               "unit", "reference_period")}
        item["note_ids"] = []
        notes = assignment.get("notes", [])
        if isinstance(notes, str):
            notes = [notes]
        for note in notes:
            if note not in note_ids:
                key = f"n{len(note_ids) + 1:02d}"
                note_ids[note] = key
                shared[key] = note
            item["note_ids"].append(note_ids[note])
        items.append(item)
    return {"items": items, "shared_notes": shared}


def prepare_rich_sampler(*args, **kwargs):
    """Compatibility entry point for the prepared statistical sampler."""
    from rich_sampling import prepare_rich_sampler as prepare
    return prepare(*args, **kwargs)


def sample_rich(size, seed, root=ROOT, resource_strength=1.0, row_consumer=None, *, include_child_health=True,
                include_child_family=True, recipe=RECIPE, persist_joint_state=False, migration_scenario=None,
                name_model="auto", indices=None, compact_identity=False):
    """Sample stable global indices, streaming rows when a consumer is supplied."""
    if isinstance(size, bool) or not isinstance(size, int) or size < 0:
        raise ValueError("size must be a non-negative integer")
    if row_consumer is not None and not callable(row_consumer):
        raise TypeError("row_consumer must be callable")
    prepared = prepare_rich_sampler(seed, root, resource_strength,
        include_child_health=include_child_health, include_child_family=include_child_family,
        recipe=recipe, persist_joint_state=persist_joint_state,
        migration_scenario=migration_scenario, name_model=name_model, compact_identity=compact_identity)
    chosen = range(size) if indices is None else indices
    rows, count = [], 0
    for index in chosen:
        if count >= size:
            raise ValueError("indices contains more entries than size")
        row = prepared.sample_one(index)
        if row_consumer is None:
            rows.append(row)
        else:
            row_consumer(row)
        count += 1
    if count != size:
        raise ValueError("indices length differs from size")
    return rows, prepared.registry


def editor_payload(base, assignments):
    """The complete editor input, shared with exact export reconstruction."""
    return {"base": base_context(base), "components": compact_components(assignments),
            "allowed_values": {a["id"]: possible_values(a) for a in assignments
                               if a.get("editable") is not False},
            "fixed_derived_components": [a["id"] for a in assignments if a.get("editable") is False],
            "value_labels": {a["id"]: a["value_labels"] for a in assignments if a.get("value_labels")}}


def edited_assignments(assignments, proposal):
    if proposal.get("classification") not in {"ordinary", "unusual_credible", "very_unlikely", "incoherent"}:
        raise ValueError("Missing valid editor classification")
    if not isinstance(proposal.get("reason"), str) or not proposal["reason"].strip():
        raise ValueError("Editor must give a reason")
    result = copy.deepcopy(assignments)
    by_id = {a["id"]: a for a in result}
    touched = set()
    if not isinstance(proposal.get("edits"), list):
        raise ValueError("Editor edits must be an array")
    for edit in proposal["edits"]:
        key = edit.get("id")
        if key not in by_id or key in touched:
            raise ValueError("Unknown or repeated edited component")
        if not edit.get("reason") or edit.get("basis") not in {"model_judgment", "empirical_dependency"}:
            raise ValueError("Edit requires a reason and basis")
        a = by_id[key]
        if a.get("editable") is False:
            raise ValueError("Derived component is fixed within this editor stage: " + key)
        states = possible_values(a)
        if not any(edit.get("value") == v and type(edit.get("value")) is type(v) for v in states):
            raise ValueError("Edited value is outside the component states")
        a["source_assigned_value"] = a["value"]
        a["value"] = edit["value"]
        labels = a.get("value_labels", {})
        if isinstance(a["value"], dict):
            a["value_sv"] = {k: labels.get(k, {}).get(v, v) for k, v in a["value"].items()}
        else:
            from rich_components import STATE_SV
            a["value_sv"] = labels.get(a["value"], STATE_SV.get(a["value"], a["value"]))
        a["origin"] = "model_plausibility_edit"
        a["edit"] = copy.deepcopy(edit)
        touched.add(key)
    from rich_religious_practice import synchronize_threshold
    synchronize_threshold(result)
    errors = component_constraints(result)
    if errors:
        raise ValueError("Component constraints: " + "; ".join(errors))
    return result


def component_constraints(assignments):
    from rich_components import FREQUENCY_STATES
    from rich_household_assets import validate_asset_constraints
    from rich_life_history import validate_life_history_constraints
    from rich_crime_history import PARENT as CRIME_PARENT, FRAUD as CRIME_FRAUD
    by_id = {a["id"]: a for a in assignments}
    errors = []
    for a in assignments:
        dependency = a.get("distribution", {}).get("parent_conditioning")
        if not dependency or dependency["id"] not in by_id:
            continue
        parent = by_id[dependency["id"]]
        if dependency.get("method") == "maximum_entropy_with_nested_frequency_support":
            if FREQUENCY_STATES.index(a["value"]) < FREQUENCY_STATES.index(parent["value"]):
                errors.append(a["id"] + " exceeds the frequency of its parent activity")
        elif a["value"] == "yes" and parent["value"] != "yes":
            errors.append(a["id"] + " requires " + parent["id"])
    position = by_id.get("household_person_position", {}).get("value")
    count = by_id.get("household_resident_child_count_group", {}).get("value")
    if position and count and count != "SAKNAS":
        kind, role = position["household_type"], position["position"]
        if kind in {"ESUB", "SMUB", "OVRIUB"} and count != "UB":
            errors.append("Household without children cannot have a positive resident-child count")
        if kind in {"ESMB25", "ESMB24", "SBMB25", "SBMB24", "ÖMB25", "ÖMB24"} and count == "UB":
            errors.append("Household with children cannot have zero resident children")
        if role == "BBarn" and count == "UB":
            errors.append("Focal child must be included in household child count")
    errors.extend(validate_asset_constraints(assignments))
    errors.extend(validate_life_history_constraints(assignments))
    from rich_religious_practice import constraints as attendance_constraints
    errors.extend(attendance_constraints(assignments))
    crime_ids = {CRIME_PARENT, CRIME_FRAUD} & set(by_id)
    if crime_ids:
        if crime_ids != {CRIME_PARENT, CRIME_FRAUD}:
            errors.append("Recorded crime history requires the complete parent/fraud bundle for one observation window")
        else:
            parent, fraud = by_id[CRIME_PARENT], by_id[CRIME_FRAUD]
            if any(a.get("value") not in {"yes", "no"} for a in (parent, fraud)):
                errors.append("Recorded crime-history states must be yes or no")
            if fraud.get("value") == "yes" and parent.get("value") != "yes":
                errors.append("Recorded fraud history requires a positive any-lagföring history in the same period")
            contexts = [a.get("distribution", {}).get("conditioning", {}) for a in (parent, fraud)]
            for key in ("source_birth_year", "source_registered_sex", "through_age",
                        "source_decision_years", "persona_history_years"):
                if contexts[0].get(key) != contexts[1].get(key):
                    errors.append("Recorded crime-history parent and fraud have different " + key)
    return errors


def possible_values(assignment):
    distribution = assignment.get("distribution", {})
    if isinstance(distribution, dict):
        if "states" in distribution:
            states = distribution["states"]
            return list(states) if isinstance(states, dict) else states
        if "probabilities" in distribution:
            return list(distribution["probabilities"])
    raise ValueError("Component has no explicit possible states")


def life_field_diagnostics(life):
    """Tags describe indexed material; missing tags are not a reason to invent it."""
    covered = {field for detail in life["details"] for field in detail.get("fields", [])}
    return {"fields_without_detail_tags": sorted(set(FIELDS) - covered),
            "untagged_passages": sum(not detail.get("fields") for detail in life["details"]),
            "used_for_retries": False}


def validate_life(life, row, assignments, *, schema_version=None,
                  context_references=False, established_work=None, require_timeline_shape=False,
                  require_source_origins=False, fixed_context=None):
    errors = []
    if schema_version is not None and schema_version not in SUPPORTED_LIFE_SCHEMAS:
        return ["Unsupported life schema version"]
    connected = schema_version in SUPPORTED_LIFE_SCHEMAS
    for key in ("preferred_name", "pronouns", "current_activity"):
        if not isinstance(life.get(key), str) or not life[key].strip():
            errors.append("missing " + key)
    if life.get("pronouns") not in {"hon", "han", "hen", "namn"}:
        errors.append("unsupported pronouns")
    details = life.get("details", [])
    if not isinstance(details, list) or len(details) < (1 if connected else 18):
        errors.append("missing connected life material" if connected else
                      "life record too sparse: requires at least18 concrete details")
        return errors
    used = set()
    components = {a["id"] for a in assignments} | {"base:" + k for k in base_context(
        row["base"], precise=fixed_context is not None)}
    detail_ids = {d["id"] for d in details if isinstance(d, dict) and isinstance(d.get("id"), str)}
    detail_dependencies = {}
    context_ids = set()
    if context_references:
        # These are links within the fictional person's established context,
        # not empirical sources. Family validation below still checks the actual
        # member records/counts, and the caller supplies canonical work separately
        # from model-authored life output. Do not promote them into `components`.
        household = life.get("household")
        members = household.get("members", []) if isinstance(household, dict) else []
        if isinstance(members, list):
            context_ids = {m["id"] for m in members if isinstance(m, dict)
                           and isinstance(m.get("id"), str) and m["id"].strip()}
        work_available = (isinstance(established_work, dict)
                          and established_work.get("status") == "validated"
                          and isinstance(established_work.get("work"), dict)
                          and bool(established_work["work"].get("tasks")))
        if work_available:
            if "established_work" in context_ids:
                errors.append("ambiguous context anchor id: established_work")
            context_ids.add("established_work")
        if fixed_context is not None:
            from rich_material_references import fixed_context_ids
            try:
                extra_ids = fixed_context_ids(life, fixed_context)
                if extra_ids & context_ids:
                    errors.append('ambiguous fixed-context and member/work ids')
                context_ids |= extra_ids
            except (ValueError, TypeError, KeyError) as error:
                errors.append('invalid supplied fixed context: ' + str(error))
        collisions = (context_ids & (components | detail_ids)) | (detail_ids & components)
        if collisions:
            errors.append("ambiguous anchor ids across context/detail/component namespaces: " + repr(sorted(collisions)))
    elif fixed_context is not None:
        errors.append('Fixed context requires explicit context-reference validation')
    for detail in details:
        if not isinstance(detail, dict) or not isinstance(detail.get("id"), str):
            errors.append("invalid detail object")
            continue
        if detail["id"] in used:
            errors.append("duplicate detail id")
        used.add(detail["id"])
        if not isinstance(detail.get("text"), str) or len(detail["text"].split()) < 4:
            errors.append("empty/label-only detail")
        fields = detail.get("fields")
        if (not connected or fields is not None) and (not isinstance(fields, list) or not fields or
                                                     not all(isinstance(f, str) for f in fields) or
                                                     not set(fields) <= set(FIELDS)):
            errors.append("invalid detail fields")
        if connected and detail.get("significance", "supporting") not in {"central", "supporting", "incidental"}:
            errors.append("invalid passage significance")
        anchor_ids = detail.get("anchor_ids", [])
        if not isinstance(anchor_ids, list) or not all(isinstance(a, str) for a in anchor_ids):
            errors.append("detail " + detail["id"] + " anchor_ids must be an array of ids; ordinary invented details may use fictional_elaboration with an empty array")
            anchors = set()
        else:
            anchors = set(anchor_ids)
        # Match passage_selection's detail lookup before component aliasing.
        # Keep the existing unknown/self-reference checks below unchanged.
        references = {a[2:] if a.startswith("d:") else a for a in anchors}
        detail_dependencies[detail["id"]] = sorted(references & detail_ids)
        unknown = anchors - components - detail_ids - context_ids
        if unknown:
            errors.append("detail " + detail["id"] + " has unknown anchors " + repr(sorted(unknown)) +
                          "; use actual component/base ids or ids of existing life details" +
                          (", household members or supplied validated established_work" if context_references else ""))
        if detail["id"] in anchors:
            errors.append("detail " + detail["id"] + " cannot support itself")
        valid_anchors = anchors & (components | context_ids | (detail_ids - {detail["id"]}))
        if detail.get("origin") == "derived" and not valid_anchors:
            errors.append("detail " + detail["id"] +
                          ": derived requires at least one valid component/base id or other existing detail in anchor_ids. "
                          "An ordinary invented detail should use origin fictional_elaboration and may leave anchor_ids empty.")
        if detail.get("origin") not in {"fictional_elaboration", "derived"}:
            errors.append("detail must distinguish fiction from derivation")
    try:
        TopologicalSorter(detail_dependencies).prepare()
    except CycleError as error:
        errors.append("Cyclic life-detail references: " + " -> ".join(error.args[1]) +
                      "; anchor_ids must not form a circular chain of detail support.")
    timeline = life.get("timeline", [])
    # The opt-in family validator reports the malformed container precisely.
    # Do not raise a TypeError before it can supply useful retry feedback.
    if require_timeline_shape and not isinstance(timeline, list):
        timeline = []
    for event in timeline:
        if not isinstance(event, dict) or isinstance(event.get("age"), bool) or not isinstance(event.get("age"), (int, float)) or not 0 <= event["age"] <= row["base"]["age"]:
            errors.append("timeline age outside life: base:age is fixed at " +
                          str(row["base"]["age"]) + "; remove impossible events and rebuild all dependent life details. "
                          "Age 0 means an infant, not unknown age. Do not replace base facts in major_attributes.")
    household = life.get("household")
    if not isinstance(household, dict) or not isinstance(household.get("members"), list):
        errors.append("missing household record")
    else:
        for member in household["members"]:
            if not isinstance(member, dict):
                errors.append("household member must be an object")
                continue
            unknown_relative_age = schema_version == LIFE_SCHEMA_VERSION and member.get("age") is None
            if not unknown_relative_age and (isinstance(member.get("age"), bool) or not isinstance(member.get("age"), int) or not 0 <= member["age"] <= 115):
                errors.append("invalid household-member age")
            if not isinstance(member.get("co_resident"), bool):
                errors.append("missing co-residence flag")
    if not isinstance(life.get("major_attributes"), list):
        errors.append("missing important-attribute ledger")
    else:
        for attribute in life["major_attributes"]:
            if not isinstance(attribute, dict):
                errors.append("major attribute must be an object")
                continue
            if not all(k in attribute for k in ("attribute", "value", "origin", "component_ids", "reason")):
                errors.append("incomplete major attribute")
                continue
            if str(attribute["attribute"]).strip().casefold() in {"age", "ålder", "alder", "base:age"}:
                # Regression: the model explicitly replaced an observed infant's
                # age with21. Removing its timeline must not hide that override.
                value = attribute["value"]
                normalized = str(value).strip().casefold()
                allowed = {str(row["base"]["age"]), str(row["base"]["age"]) + " år"}
                numeric_match = type(value) in (int, float) and value == row["base"]["age"]
                if not numeric_match and normalized not in allowed:
                    errors.append("major_attributes age override: base:age is fixed at " +
                                  str(row["base"]["age"]) + ". Remove the override and rebuild dependent details; "
                                  "the household age category cannot replace the observed age.")
            if attribute["origin"] not in {"empirical_assignment", "model_plausibility_edit", "model_prior_assignment", "derived"}:
                errors.append("invalid major attribute origin")
            if not set(attribute["component_ids"]) <= components:
                errors.append("major_attributes " + str(attribute["attribute"]) + ": unknown component id")
            if attribute["origin"] == "empirical_assignment" and not attribute["component_ids"]:
                errors.append("major_attributes " + str(attribute["attribute"]) +
                              ": empirical_assignment needs the actual source id in component_ids. "
                              "For known base facts use e.g. [base:marital_status] or [base:education_level]. "
                              "Do not attach an unrelated household component or relabel a known fact as fiction.")
            if attribute["origin"] == "derived" and not attribute["component_ids"]:
                errors.append("major_attributes " + str(attribute["attribute"]) +
                              ": derived requires actual input component/base ids. A new modeled fact is model_prior_assignment.")
    if require_source_origins:
        from rich_reliability import empirical_origin_errors
        errors.extend(empirical_origin_errors(life, assignments))
    errors.extend(validate_family(life, row["base"], assignments,
                                  require_schema=schema_version == LIFE_SCHEMA_VERSION,
                                  require_timeline_shape=require_timeline_shape))
    return errors


def validate_prose(prose):
    texts = prose.get("texts")
    if not isinstance(texts, dict) or set(texts) != set(FIELDS):
        return ["Expected exactly all eleven text fields"]
    errors = []
    for field, value in texts.items():
        if not isinstance(value, str) or len(value.split()) < 8:
            errors.append("Empty or skeletal field: " + field)
    for key in ("skills_and_expertise_list", "hobbies_and_interests_list"):
        value = prose.get(key)
        if not isinstance(value, list) or not value or not all(isinstance(x, str) and x.strip() for x in value):
            errors.append("Missing concrete list: " + key)
    return errors


class DrainRequested(Exception):
    """The scheduler requested a checkpoint before another inference call."""


class StageValidationExhausted(ValueError):
    """A bounded semantic/schema retry budget was consumed, without new draws."""

    def __init__(self, stage, attempts):
        self.stage = stage
        self.attempts = copy.deepcopy(attempts)
        super().__init__(stage + " failed: " + json.dumps(attempts, ensure_ascii=False))


class StageRunner:
    REQUEST_GUARD_VERSION = "durable-stage-dispatch-1.0"

    def __init__(self, output, client, reuse_run=None, recipe=RECIPE):
        self.output = Path(output)
        self.client = client
        if recipe not in RELIABILITY_RECIPES:
            raise ValueError("Unsupported current stage recipe")
        self.recipe = recipe
        self.reuse_run = Path(reuse_run) if reuse_run is not None else None
        if self.reuse_run is not None and self.reuse_run.resolve() == self.output.resolve():
            raise ValueError("Prior-run reuse must point to a different run")

    def request_config(self):
        """Only explicit transport options extend the legacy stage signature."""
        effort = getattr(self.client, "reasoning_effort", None)
        config = {"reasoning_effort": effort} if effort is not None else {}
        thinking = getattr(self.client, "enable_thinking", None)
        if thinking is not None:
            if type(thinking) is not bool:
                raise ValueError("enable_thinking must be None or a bool")
            config["chat_template_kwargs"] = {"enable_thinking": thinking}
        return config

    def receipt_config_matches(self, receipt):
        request = receipt.get("request", {})
        actual = ({"reasoning_effort": request["reasoning_effort"]}
                  if isinstance(request, dict) and "reasoning_effort" in request else {})
        if isinstance(request, dict) and "chat_template_kwargs" in request:
            actual["chat_template_kwargs"] = request["chat_template_kwargs"]
        return (digest(actual) == digest(self.request_config()) and
                digest(receipt.get("transport_config", {})) == digest(self.transport_config()))

    def transport_config(self):
        method = getattr(self.client, "transport_config", None)
        if method is None:
            return {}
        config = method()
        if (not isinstance(config, dict) or type(config.get("max_attempts")) is not int
                or not 1 <= config["max_attempts"] <= 3):
            raise ValueError("Invalid explicit transport configuration")
        return copy.deepcopy(config)

    @staticmethod
    def _durable_json_new(path, value):
        """Publish one complete, fsynced file without ever replacing evidence."""
        StageRunner._durable_bytes_new(
            path, (json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))

    @staticmethod
    def _durable_bytes_new(path, content):
        """Same-filesystem no-overwrite publication, including exact input bytes."""
        import os
        import tempfile
        path = Path(path)
        fd, temporary = tempfile.mkstemp(prefix=".stage-write-", dir=path.parent)
        try:
            with os.fdopen(fd, "wb") as stream:
                stream.write(content)
                stream.flush()
                os.fsync(stream.fileno())
            # link is an atomic no-replace publication on this same filesystem.
            os.link(temporary, path)
            directory = os.open(path.parent, os.O_RDONLY)
            try:
                os.fsync(directory)
            finally:
                os.close(directory)
        finally:
            Path(temporary).unlink(missing_ok=True)

    @staticmethod
    def _read_guard(path):
        try:
            value = json.loads(path.read_text(encoding="utf-8"))
        except (ValueError, UnicodeError) as error:
            raise ValueError("Invalid preserved request guard; do not redispatch: " + str(path)) from error
        if not isinstance(value, dict):
            raise ValueError("Invalid preserved request guard: " + str(path))
        return value

    def _attempt_binding(self, person_id, stage, attempt, signature, messages, temperature, max_tokens):
        request = {"model": self.client.model, "messages": copy.deepcopy(messages),
                   "temperature": temperature, "max_tokens": max_tokens, "stream": False,
                   **self.request_config()}
        binding = {"version": self.REQUEST_GUARD_VERSION, "person_id": person_id,
                "stage": stage, "attempt": attempt, "input_sha256": signature,
                "messages_sha256": digest(messages), "endpoint": getattr(self.client, "url", None),
                "request": request, "request_sha256": hashlib.sha256(
                    json.dumps(request, ensure_ascii=False).encode("utf-8")).hexdigest()}
        if self.transport_config():
            binding["transport_config"] = self.transport_config()
        return binding

    @staticmethod
    def _check_guard(value, binding, label):
        if any(key not in value or digest(value[key]) != digest(expected)
               for key, expected in binding.items()):
            raise ValueError(label + " differs from the exact stage request; preserve this run")

    @staticmethod
    def _check_budget_identity(budget, binding):
        # Unconfigured transports have no estimate. Minimal offline checker
        # doubles have no version; a real versioned budget must bind every
        # actual message and the unchanged completion allowance.
        if budget is None or "version" not in budget:
            return
        request = binding["request"]
        expected = {"request_sha256": binding["request_sha256"],
                    "messages_sha256": hashlib.sha256(json.dumps(
                        request["messages"], ensure_ascii=False).encode("utf-8")).hexdigest(),
                    "max_tokens": request["max_tokens"], "temperature": request["temperature"],
                    "message_count": len(request["messages"]),
                    "roles": [message["role"] for message in request["messages"]],
                    "requested_enable_thinking": request.get("chat_template_kwargs", {}).get("enable_thinking"),
                    "reasoning_effort": request.get("reasoning_effort"),
                    "messages_truncated": False, "output_allowance_reduced": False}
        if any(key not in budget or digest(budget[key]) != digest(value) for key, value in expected.items()):
            raise ValueError("Request budget does not describe the exact unchanged request")

    @classmethod
    def _check_receipted_guard(cls, cached, binding, dispatch_path, budget_path, *, require=False):
        """Old receipts remain readable; new guard claims must be complete."""
        from recovery_contract import validate_recovery
        validate_recovery(Path(dispatch_path).parent, binding["stage"], binding["attempt"], cached)
        guard = cached.get("request_guard")
        if guard is None and not dispatch_path.exists() and not budget_path.exists():
            if require:
                raise ValueError("Attempt is missing its preserved request guard")
            return
        if not isinstance(guard, dict) or not dispatch_path.exists() or not budget_path.exists():
            raise ValueError("Attempt is missing its preserved request guard")
        dispatch, budget = cls._read_guard(dispatch_path), cls._read_guard(budget_path)
        cls._check_guard(dispatch, binding, "Dispatch marker")
        cls._check_guard(budget, binding, "Request budget")
        if (guard.get("version") != cls.REQUEST_GUARD_VERSION or
                guard.get("dispatch_sha256") != digest(dispatch) or
                guard.get("budget_sha256") != digest(budget) or
                dispatch.get("budget_sha256") != digest(budget) or
                guard.get("receipt_sha256") != digest(cached["receipt"])):
            raise ValueError("Attempt request guard or receipt hash mismatch")
        cls._check_budget_identity(budget.get("budget"), binding)
        if budget.get("budget") is not None and budget["budget"].get("dispatch_allowed") is not True:
            raise ValueError("Receipted attempt was blocked by its preserved request budget")
        request = cached["receipt"].get("request")
        if request is not None:
            # Minimal offline clients historically omit stream; real transport
            # always records it. No other request option may differ.
            recorded = {"stream": False, **request} if isinstance(request, dict) else request
            if digest(recorded) != digest(binding["request"]):
                raise ValueError("Received request differs from the durable dispatch marker")
        endpoint = cached["receipt"].get("endpoint", binding["endpoint"])
        if endpoint != binding["endpoint"]:
            raise ValueError("Received endpoint differs from the durable dispatch marker")
        transport = binding.get("transport_config", {})
        if digest(cached["receipt"].get("transport_config", {})) != digest(transport):
            raise ValueError("Received transport configuration differs from the durable dispatch marker")
        if transport:
            count = cached["receipt"].get("http_attempts")
            if (type(count) is not int or not 1 <= count <= transport["max_attempts"] or
                    count != 1 + len(cached["receipt"].get("transport_errors", []))):
                raise ValueError("Received HTTP attempt count violates the transport budget")

    @classmethod
    def validate_saved_attempt(cls, folder, person_id, stage, attempt, envelope, *, require=False):
        """Export hook; its caller also verifies the stage's full input signature.

        Return the saved budget, or None for a declared historical replay/legacy
        receipt. Never infer a dispatch from the presence of a copied response.
        """
        folder = Path(folder)
        dispatch_path = folder / f"{stage}.dispatch{attempt}.json"
        budget_path = folder / f"{stage}.budget{attempt}.json"
        replay = envelope.get("reused_from")
        if replay is not None:
            if envelope.get("request_guard") is not None or dispatch_path.exists() or budget_path.exists():
                raise ValueError("Replayed receipt cannot claim a new dispatch")
            if not isinstance(replay, dict) or not isinstance(replay.get("path"), str):
                raise ValueError("Invalid prior receipt reference")
            raw = Path(replay["path"]).read_bytes()
            if (hashlib.sha256(raw).hexdigest() != replay.get("sha256") or
                    digest(json.loads(raw).get("receipt")) != digest(envelope.get("receipt"))):
                raise ValueError("Replayed receipt differs from its preserved source")
            return None
        if not require and envelope.get("request_guard") is None and not dispatch_path.exists() and not budget_path.exists():
            return None
        receipt = envelope.get("receipt", {})
        request = receipt.get("request") if isinstance(receipt, dict) else None
        if not isinstance(request, dict) or not isinstance(request.get("messages"), list):
            raise ValueError("Guarded export needs an exact recorded request")
        request = {"stream": False, **request}
        # Reproduce GroundedClient's field order for the byte hash. Its values
        # are checked separately against the dispatch and caller's stage inputs.
        ordered = {key: request[key] for key in ("model", "messages", "temperature", "max_tokens", "stream")}
        ordered.update({key: value for key, value in request.items() if key not in ordered})
        binding = {"version": cls.REQUEST_GUARD_VERSION, "person_id": person_id,
                   "stage": stage, "attempt": attempt, "input_sha256": envelope.get("input_sha256"),
                   "messages_sha256": digest(request["messages"]), "endpoint": receipt.get("endpoint"),
                   "request": ordered, "request_sha256": hashlib.sha256(
                       json.dumps(ordered, ensure_ascii=False).encode("utf-8")).hexdigest()}
        if receipt.get("transport_config"):
            binding["transport_config"] = copy.deepcopy(receipt["transport_config"])
        if envelope.get("messages_sha256") != binding["messages_sha256"]:
            raise ValueError("Guarded receipt messages differ from the stage envelope")
        cls._check_receipted_guard(envelope, binding, dispatch_path, budget_path, require=require)
        return cls._read_guard(budget_path)["budget"]

    def _new_attempt(self, binding, messages, temperature, max_tokens, receipt_path,
                     budget_path, dispatch_path, failure_path):
        from datetime import datetime, timezone
        from rich_request_budget import audit_request_budget
        def check_drain():
            stop = getattr(self.client, "stop_requested", None)
            if stop is not None and stop():
                raise DrainRequested("Deferred before new " + binding["stage"] + " request")
        check_drain()
        budget = audit_request_budget(self.client, messages, temperature, max_tokens)
        if budget is not None and (not isinstance(budget, dict) or
                                   type(budget.get("dispatch_allowed")) is not bool):
            raise ValueError("Request budget must return a boolean dispatch_allowed or None")
        self._check_budget_identity(budget, binding)
        check_drain()
        budget_record = {**binding, "budget": budget}
        try:
            self._durable_json_new(budget_path, budget_record)
        except FileExistsError:
            if digest(self._read_guard(budget_path)) != digest(budget_record):
                raise ValueError("Preserved request budget changed; use a new run")
        if budget is not None and not budget["dispatch_allowed"]:
            failure = {**binding, "status": "context_budget_blocked", "dispatched": False,
                       "received_response": False, "usage_unknown": False,
                       "budget_sha256": digest(budget_record)}
            try:
                self._durable_json_new(failure_path, failure)
            except FileExistsError:
                if digest(self._read_guard(failure_path)) != digest(failure):
                    raise ValueError("Preserved budget failure changed")
            raise ValueError("Request exceeds the context budget; no dispatch made. " + str(budget_path))
        dispatch = {**binding, "budget_sha256": digest(budget_record),
                    "started_utc": datetime.now(timezone.utc).isoformat(),
                    "status": "dispatch_started"}
        try:
            self._durable_json_new(dispatch_path, dispatch)
        except FileExistsError as error:
            raise ValueError("Dispatch already started; missing receipt is terminal uncertain. " +
                             str(dispatch_path)) from error
        receipt = None
        try:
            receipt = self.client.chat(messages, temperature=temperature, max_tokens=max_tokens)
            envelope = {"input_sha256": binding["input_sha256"],
                        "messages_sha256": binding["messages_sha256"], "receipt": receipt,
                        "request_guard": {"version": self.REQUEST_GUARD_VERSION,
                            "dispatch_sha256": digest(dispatch), "budget_sha256": digest(budget_record),
                            "receipt_sha256": digest(receipt)}}
            self._durable_json_new(receipt_path, envelope)
            self._check_receipted_guard(envelope, binding, dispatch_path, budget_path)
        except Exception as error:
            failure = {**binding, "status": "dispatch_exception", "dispatched": True,
                       "received_response": receipt is not None,
                       "receipt_persisted": receipt_path.exists(),
                       "usage_unknown": receipt is None,
                       "usage": receipt.get("usage", {}) if isinstance(receipt, dict) else None,
                       "exception_type": type(error).__name__, "error": str(error)}
            try:
                self._durable_json_new(failure_path, failure)
            except FileExistsError:
                pass
            raise
        return receipt

    def matching_prior_receipt(self, person_id, stage, messages, temperature, max_tokens):
        """Reuse actual identical requests, never a merely similar biography.

        This is explicit development replay, not a fresh stochastic sample. New
        validation runs against the old result and any changed retry is inferred
        normally. Original receipts and their parent run remain untouched.
        """
        if self.reuse_run is None:
            return None
        requested = {"model": self.client.model, "messages": messages,
                     "temperature": temperature, "max_tokens": max_tokens}
        folder = self.reuse_run / "stages" / person_id
        for path in sorted(folder.glob(stage + ".attempt*.json")):
            raw = path.read_bytes()
            saved = json.loads(raw)
            receipt = saved.get("receipt", {})
            request = receipt.get("request", {})
            if not isinstance(request, dict) or any(request.get(k) != v for k, v in requested.items()):
                continue
            if not self.receipt_config_matches(receipt):
                continue
            if receipt.get("endpoint") != getattr(self.client, "url", None):
                continue
            return receipt, {"path": str(path.resolve()), "sha256": hashlib.sha256(raw).hexdigest(),
                             "basis": "identical model, endpoint, messages, temperature, output limit and explicit request configuration; revalidated under current code"}
        return None

    def run(self, person_id, stage, system, payload, validate, temperature=0.7, max_tokens=6000,
            max_attempts=3, validation_policy=None, normalize=None):
        max_tokens = stage_tokens(self.client.model, stage, max_tokens)
        if type(max_attempts) is not int or max_attempts < 1:
            raise ValueError("max_attempts must be a positive integer")
        if validation_policy is not None and (not isinstance(validation_policy, str) or not validation_policy.strip()):
            raise ValueError("validation_policy must be a nonempty version string")
        from rich_birth_chronology import VALIDATION_POLICY as birth_policy
        policies = {ORIGIN_REPAIR_LIFE_VALIDATION_VERSION}
        if self.recipe == RELIGIOUS_PRACTICE_RECIPE:
            policies.add(birth_policy)
        if normalize is not None and (self.recipe not in ORIGIN_REPAIR_RECIPES or stage != "life" or
                                      validation_policy not in policies):
            raise ValueError("Life normalization requires its explicit versioned policy")
        if (self.recipe in ORIGIN_REPAIR_RECIPES and stage == "life" and
                (validation_policy not in policies or normalize is None)):
            raise ValueError("Origin repair policy requires its normalizer")
        folder = self.output / "stages" / person_id
        folder.mkdir(parents=True, exist_ok=True)
        signature_inputs = {"recipe": self.recipe, "model": self.client.model, "system": system,
                            "payload": payload, "temperature": temperature, "max_tokens": max_tokens,
                            "max_attempts": max_attempts,
                            "request_representation": REQUEST_REPRESENTATION_VERSION,
                            "code_sha256": digest(source_code_hashes())}
        if validation_policy is not None:
            signature_inputs["validation_policy"] = validation_policy
        config = self.request_config()
        if config:
            signature_inputs["request_config"] = config
        if self.transport_config():
            signature_inputs["transport_config"] = self.transport_config()
        signature = digest(signature_inputs)
        final = folder / (stage + ".json")
        saved = None
        if final.exists():
            saved = json.loads(final.read_text())
            if saved.get("input_sha256") != signature:
                raise ValueError("Stage inputs changed: use a new run directory to preserve comparisons")
            errors = validate(saved["result"])
            if errors:
                raise ValueError("Cached result no longer validates: " + str(errors))
        initial_messages = [{"role": "system", "content": system},
                            {"role": "user", "content": payload_text(payload)}]
        messages = initial_messages
        attempts = []
        for attempt in range(max_attempts):
            receipt_path = folder / f"{stage}.attempt{attempt + 1}.json"
            budget_path = folder / f"{stage}.budget{attempt + 1}.json"
            dispatch_path = folder / f"{stage}.dispatch{attempt + 1}.json"
            failure_path = folder / f"{stage}.failure{attempt + 1}.json"
            attempt_signature = digest(messages)
            binding = self._attempt_binding(person_id, stage, attempt + 1, signature, messages,
                                            temperature, max_tokens)
            if receipt_path.exists():
                cached = json.loads(receipt_path.read_text())
                if cached.get("messages_sha256") != attempt_signature or cached.get("input_sha256") != signature:
                    raise ValueError("Attempt inputs changed; use a new run directory")
                receipt = cached["receipt"]
                if cached.get("reused_from") is not None:
                    self.validate_saved_attempt(folder, person_id, stage, attempt + 1, cached)
                self._check_receipted_guard(cached, binding, dispatch_path, budget_path,
                                            require=not bool(cached.get("reused_from")))
            else:
                if saved is not None:
                    raise ValueError("Cached stage is missing its raw attempt receipt")
                if dispatch_path.exists():
                    self._check_guard(self._read_guard(dispatch_path), binding, "Dispatch marker")
                    raise ValueError("Dispatch started without a saved receipt; terminal uncertain, "
                                     "do not redispatch. " + str(dispatch_path))
                reused = self.matching_prior_receipt(person_id, stage, messages, temperature, max_tokens)
                if reused:
                    if budget_path.exists() or failure_path.exists():
                        raise ValueError("Preserved attempt guard cannot be replaced by a prior-run replay")
                    receipt = reused[0]
                    self._durable_json_new(receipt_path, {"input_sha256": signature,
                        "messages_sha256": attempt_signature, "receipt": receipt, "reused_from": reused[1]})
                else:
                    receipt = self._new_attempt(binding, messages, temperature, max_tokens, receipt_path,
                                                budget_path, dispatch_path, failure_path)
            if not self.receipt_config_matches(receipt):
                raise ValueError("Attempt request configuration disagrees with the current client")
            failure = completion_failure(receipt)
            if failure:
                raise ValueError(stage + " stopped: " + failure +
                                 "; receipt archived at " + str(receipt_path) +
                                 ". No JSON-format retry was made.")
            try:
                result = parse_json(receipt["text"])
                normalization = []
                if normalize is not None:
                    result, normalization = normalize(result)
                errors = validate(result)
            except (ValueError, TypeError, KeyError, AttributeError, IndexError) as error:
                errors = [str(error)]
                result = None
                normalization = []
            summary = {"attempt": attempt + 1, "errors": errors}
            if normalize is not None:
                summary["normalization"] = normalization
            attempts.append(summary)
            if not errors:
                if saved is not None:
                    if (saved.get("result") != result or saved.get("model") != self.client.model
                            or saved.get("validation_attempts") != attempts):
                        raise ValueError("Cached stage disagrees with its raw attempt receipts")
                    return result
                # The authenticated raw receipt is the recovery checkpoint. A
                # crash before publication replays it without calling inference.
                # Never replace another worker's accepted result.
                accepted = {"input_sha256": signature, "model": self.client.model,
                            "result": result, "validation_attempts": attempts}
                try:
                    self._durable_json_new(final, accepted)
                except FileExistsError:
                    if self._read_guard(final) != accepted:
                        raise ValueError("Concurrent stage publication disagrees with its raw receipts")
                return result
            # Preserve the original request plus the most recent attempt. Earlier
            # invalid copies remain on disk, not repeatedly in the context window.
            messages = initial_messages + [{"role": "assistant", "content": assistant_text(receipt["text"])},
                         {"role": "user", "content": "Rätta JSON-resultatet. Behåll fungerande innehåll. Fel: " + json.dumps(errors, ensure_ascii=False)}]
        raise StageValidationExhausted(stage, attempts)


def write_person_prose(row, selected, life, output, client, narrative_seed=0,
                       writer_style="swedish-guide-v1", reuse_run=None, *,
                       anchors=None, passages=None, established_work=None,
                       entrypoint=None, precise=False, writer_brief="full", writer_max_attempts=3,
                       everyday_practices=False, practice_interactions=False,
                       relationship_context=False, recipe=RECIPE, birth_chronology=False,
                       recondition_history=False):
    """Write an existing life through the production writer stage only.

    Explicit plans are archived and used unchanged. Otherwise the current
    selector creates plans at the declared seed. This function never invokes
    life construction, classification, editing, or quality-driven revision.
    Research callers can lower writer_max_attempts; the production default
    remains three and its export contract does not accept a different policy.
    """
    from rich_context import project_components
    from rich_salience import anchor_selection, passage_selection, prompt_selection
    from rich_writer_interface import normalize_prose, validate_writer_output

    if type(writer_max_attempts) is not int or writer_max_attempts < 1:
        raise ValueError("writer_max_attempts must be a positive integer")
    if everyday_practices and entrypoint is None:
        raise ValueError("Everyday practices require the concrete life notes contract")
    if practice_interactions and not everyday_practices:
        raise ValueError("Practice interactions require everyday practices")
    if relationship_context and (writer_style == "legacy" or writer_brief not in ("full", "budget-canonical")):
        raise ValueError("Relationship context requires a full Swedish guide writer")
    relationship_plan = None
    if relationship_context:
        from rich_relationships import build_context, validate_interpretation
        relationship_plan = build_context(row["base"], selected)
        errors = validate_interpretation(life, relationship_plan)
        if errors:
            raise ValueError("Invalid relationship interpretation: " + "; ".join(errors))
    integrated = established_work is not None or entrypoint is not None
    if precise and not integrated:
        raise ValueError("Precise writer context requires its work or material generation contract")
    precise = integrated
    scope_clarifications = integrated
    contract = writer_contract(writer_style, integrated=integrated, brief=writer_brief)
    if entrypoint is not None:
        from rich_material import choose_entrypoint
        if entrypoint != choose_entrypoint(life, row["id"], narrative_seed):
            raise ValueError("Writer entrypoint differs from the life material or declared seed")
    if passages is not None and anchors is None:
        raise ValueError("Supplied passages require their original anchor plan")
    if anchors is None:
        anchors = anchor_selection(row, selected, variant_seed=narrative_seed)
    if passages is None:
        passages = passage_selection(row["id"], life, anchors, variant_seed=narrative_seed)
    for kind, plan in (("anchors", anchors), ("passages", passages)):
        if (plan.get("person_id") != str(row["id"]) or plan.get("kind") != kind or
                plan.get("variant_seed") != narrative_seed):
            raise ValueError("Writer narrative plan differs from person, kind or declared seed")
    budget_selection = None
    if writer_style in ("swedish-guide-v1", "swedish-guide-v3"):
        from rich_styleguide import system_prompt, build_payload
        system = system_prompt(writer_style)
        payload = build_payload(row["base"], selected, life, anchors, passages,
                                established_work=established_work, entrypoint=entrypoint, precise=precise,
                                scope_clarifications=scope_clarifications,
                                relationship_context=relationship_plan)
        if writer_brief == "canonical":
            from rich_writer_brief import build_brief
            payload = build_brief(payload)
        elif writer_brief == "adjacent":
            from rich_statistical_brief import build_brief
            payload = build_brief(payload)
        elif writer_brief == "budget-canonical":
            from rich_writer_budget import choose
            payload, budget_selection = choose(client, system, payload,
                temperature=contract["temperature"],
                max_tokens=stage_tokens(client.model, "prose", contract["max_tokens"]))
    else:
        system = WRITER_SYSTEM
        # Keep the exact legacy payload and key order for identical-request replay.
        payload = {"base": base_context(row["base"], precise=precise),
                   "components": project_components(selected, row["base"]["grounded_dossier"]["population_reference_year"],
                                                    precise=precise, scope_clarifications=scope_clarifications),
                   "life_record": life, "writer_interface_version": contract["writer_interface"],
                   "narrative_priorities": prompt_selection(passages)}
        if established_work is not None:
            payload["established_work"] = copy.deepcopy(established_work)
        if entrypoint is not None:
            from rich_material import prompt_entrypoint
            payload["redaktionell_ingang"] = prompt_entrypoint(entrypoint)
    folder = Path(output) / "stages" / row["id"]
    if budget_selection is not None:
        write_fixed_json(folder / "writer_budget_selection.json", budget_selection)
    write_fixed_json(folder / "writer_contract.json", contract)
    write_fixed_json(folder / "narrative_anchors.json", anchors)
    write_fixed_json(folder / "narrative_passages.json", passages)
    if relationship_plan is not None:
        write_fixed_json(folder / "relationship_context.json", relationship_plan)
    if entrypoint is not None:
        write_fixed_json(folder / "narrative_entrypoint.json", entrypoint)
    raw = StageRunner(output, client, reuse_run=reuse_run, recipe=recipe).run(
        row["id"], "prose", system, payload, validate_writer_output,
        temperature=contract["temperature"], max_tokens=contract["max_tokens"], max_attempts=writer_max_attempts)
    result = {**normalize_prose(raw), "writer_style": writer_style,
            "writer_contract": contract, "writer_interface_version": contract["writer_interface"],
            "generation_contract": generation_contract(writer_style,
                work_before_life=established_work is not None, editorial_material=entrypoint is not None,
                writer_brief=writer_brief, everyday_practices=everyday_practices,
                practice_interactions=practice_interactions, relationship_context=relationship_context,
                recipe=recipe, birth_chronology=birth_chronology,
                persist_joint_state="personality_joint_state" in row,
                recondition_history=recondition_history,
                migration_scenario=row.get("regional_migration", {}).get("scenario"),
                name_model=name_model_for_base(row["base"])),
            "narrative_selection": {"anchors": copy.deepcopy(anchors), "passages": copy.deepcopy(passages)}}
    if writer_brief != "full":
        result["writer_brief"] = writer_brief
    if relationship_plan is not None:
        result["relationship_context"] = relationship_plan
    return result


def run_person(row, output, client, editor=True, review_client=None, reuse_run=None, narrative_seed=0,
               writer_style="legacy", *, work_assets=None, life_material="connected", writer_brief="full",
               practice_library=None, practice_interactions=False, relationship_context=False,
               recipe=RECIPE, birth_chronology=False, history_reconditioning=None):
    from rich_believability import classify
    from rich_context import VERSION as CONTEXT_VERSION, project_components
    from rich_salience import anchor_selection, passage_selection, prompt_selection
    from rich_writer_interface import VERSION as WRITER_INTERFACE_VERSION

    if "regional_migration" in row:
        from rich_migration_integration import check_options as check_migration_options
        check_migration_options(row["regional_migration"]["scenario"], recipe)
    if birth_chronology and recipe != RELIGIOUS_PRACTICE_RECIPE:
        raise ValueError("Birth chronology requires explicit recipe 0.30")
    if life_material not in ("connected", "concrete-notes"):
        raise ValueError("Unsupported life material mode: " + str(life_material))
    editorial_material = life_material == "concrete-notes"
    if practice_library is not None and not editorial_material:
        raise ValueError("Everyday practices require concrete life notes")
    if practice_interactions and practice_library is None:
        raise ValueError("Practice interactions require an everyday-practice library")
    if relationship_context and (writer_style == "legacy" or writer_brief not in ("full", "budget-canonical")):
        raise ValueError("Relationship context requires a full Swedish guide writer")
    precise = work_assets is not None or editorial_material
    writer_contract(writer_style, integrated=precise, brief=writer_brief)  # Reject unknown mode before inference.
    if recipe not in RELIABILITY_RECIPES:
        raise ValueError("Unsupported current person recipe")
    runner = StageRunner(output, client, reuse_run=reuse_run, recipe=recipe)
    initial = row["components"]["assignments"]
    editable_initial = (history_reconditioning.editor_assignments(row)
                        if history_reconditioning is not None else initial)
    reconditioning_receipt = None
    believability = None
    if editor:
        believability = classify(row["id"],
                                 {"base": base_context(row["base"]), "components": compact_components(initial)},
                                 output, client, reuse_run=reuse_run, recipe=recipe)
        believability["input_scope"] = "base_and_sampled_components_before_editor"
    editor_invoked = believability is not None and believability["score"] == 1
    if editor_invoked:
        from rich_reliability import EDITOR_POLICY, FixedBaseConflict, fixed_base_conflict
        payload = (history_reconditioning.editor_payload(row) if history_reconditioning is not None
                   else editor_payload(row["base"], editable_initial))

        def check_editor(value):
            conflict = fixed_base_conflict(value, payload["base"], editable_initial)
            if conflict:
                path = Path(output) / "stages" / row["id"] / "editor_conflict.json"
                try:
                    write_fixed_json(path, {**conflict, "base_sha256": digest(payload["base"]),
                        "initial_components_sha256": digest(initial), "proposal_sha256": digest(value)})
                except ValueError as error:
                    # Changed diagnostics are not another request to repair model JSON.
                    raise RuntimeError("Preserved editor conflict changed: " + str(path)) from error
                raise FixedBaseConflict(conflict)
            try:
                if history_reconditioning is not None:
                    history_reconditioning.apply(row, believability, value)
                else:
                    edited_assignments(initial, value)
                return []
            except (ValueError, TypeError, KeyError) as error:
                return [str(error)]

        proposal = runner.run(row["id"], "editor", editor_system(report_fixed_conflicts=True),
                              payload, check_editor, temperature=0.3, validation_policy=EDITOR_POLICY)
        selected = edited_assignments(editable_initial, proposal)
    else:
        reason = ("Editor-off ablation; neither classifier nor editor invoked" if not editor else
                  f"Editor not invoked: believability score {believability['score']}; only score 1 permits revision")
        proposal = {"classification": "ordinary", "reason": reason, "edits": [], "retained_unusual": []}
        selected = copy.deepcopy(initial)
    if history_reconditioning is not None:
        selected, reconditioning_receipt = history_reconditioning.apply(row, believability, proposal)
        history_reconditioning.persist(Path(output) / "stages" / row["id"], reconditioning_receipt)
        if not reconditioning_receipt['downstream_cross_run_replay_allowed']:
            reuse_run = None
            runner = StageRunner(output, client, recipe=recipe)
    write_json(Path(output) / "stages" / row["id"] / "candidates.json",
               {"original": initial, "edited": selected, "proposal": proposal,
                "selected": "edited" if editor_invoked else "original",
                "believability": believability, "editor_invoked": editor_invoked,
                "revision_policy": "One classification before the editor; only score 1 permits editing. Optional audits are diagnostic only.",
                "calibration": "not applied in this development recipe; measure drift explicitly"})
    anchors = anchor_selection(row, selected, variant_seed=narrative_seed)
    write_fixed_json(Path(output) / "stages" / row["id"] / "narrative_anchors.json", anchors)
    factual_input = {"base": base_context(row["base"], precise=precise),
                     "components": project_components(selected, row["base"]["grounded_dossier"]["population_reference_year"],
                                                      precise=precise, scope_clarifications=precise)}
    temperament = None
    if recipe in PERSONALITY_RECIPES:
        if recipe in ASPECT_RECIPES:
            from rich_temperament_aspects import SYSTEM, MAX_TOKENS, TEMPERATURE, payload as temperament_payload, validate as validate_temperament
            personality_id = "personality_bfas_aspects"
        else:
            from rich_temperament import SYSTEM, MAX_TOKENS, TEMPERATURE, payload as temperament_payload, validate as validate_temperament
            personality_id = "personality_big_five"
        personality = next((a for a in selected if a["id"] == personality_id), None)
        if personality is not None:
            temperament = runner.run(row["id"], "temperament", SYSTEM,
                                     temperament_payload(personality["value"]), validate_temperament,
                                     temperature=TEMPERATURE, max_tokens=MAX_TOKENS)
    work_record = established_work = None
    if work_assets is not None:
        from rich_work import run_work, work_context
        work_record = run_work(row, selected, runner, work_assets, factual_input)
        established_work = work_context(work_record, work_assets)
    life_input = {**factual_input, "life_schema_version": LIFE_SCHEMA_VERSION,
                  "narrative_priorities": prompt_selection(anchors)}
    if temperament is not None:
        life_input["temperament_tolkning"] = temperament["skiss"]
    if established_work is not None:
        life_input["established_work"] = established_work
    if editorial_material:
        from rich_material import material_contract, validate_material_annotations
        life_input["material_contract"] = material_contract()
    relationship_plan = None
    if relationship_context:
        from rich_relationships import build_context, prompt_context, validate_interpretation
        relationship_plan = build_context(row["base"], selected)
        write_fixed_json(Path(output) / "stages" / row["id"] / "relationship_context.json", relationship_plan)
        if relationship_plan["applicable"]:
            life_input["relationship_context"] = prompt_context(relationship_plan)
    practice_selection = None
    if practice_library is not None:
        from rich_practices import choose_practices, prompt_practices
        practice_selection = choose_practices(row["base"], selected, row["id"],
                                              narrative_seed, practice_library,
                                              interactions=practice_interactions)
        write_fixed_json(Path(output) / "stages" / row["id"] / "practice_selection.json",
                         practice_selection)
        life_input["everyday_practices"] = prompt_practices(practice_selection)

    def check_life(value):
        errors = validate_life(value, row, selected, schema_version=LIFE_SCHEMA_VERSION,
                               context_references=True, established_work=established_work,
                               require_timeline_shape=True, require_source_origins=True)
        if editorial_material:
            errors.extend(validate_material_annotations(value))
        if relationship_plan is not None:
            errors.extend(validate_interpretation(value, relationship_plan))
        return errors

    life_policy = ORIGIN_REPAIR_LIFE_VALIDATION_VERSION if recipe in ORIGIN_REPAIR_RECIPES else LIFE_VALIDATION_VERSION
    normalizer = (lambda value: repair_origin_labels(value, selected, base=row["base"])) if recipe in ORIGIN_REPAIR_RECIPES else None
    if birth_chronology:
        from rich_birth_chronology import VALIDATION_POLICY, normalize_life
        life_policy = VALIDATION_POLICY
        normalizer = lambda value: normalize_life(value, row["base"], selected)
    life = runner.run(row["id"], "life", life_system(editorial_material=editorial_material,
                      work_before_life=work_assets is not None, explicit_timeline=True,
                      relationship_context=relationship_plan, reliable_references=True,
                      personality="aspects" if recipe in ASPECT_RECIPES else recipe == PERSONALITY_RECIPE), life_input, check_life,
                      max_tokens=8192 if editorial_material else 7500,
                      validation_policy=life_policy, normalize=normalizer)
    life_audit = None
    if review_client is not None:
        auditor = StageRunner(output, review_client, reuse_run=reuse_run, recipe=recipe)

        def audit_life(record, stage):
            document = {**life_input, "life_record": record}
            return auditor.run(row["id"], stage, LIFE_AUDIT_SYSTEM, document,
                               lambda x: validate_assessment(x, document, life_only=True),
                               temperature=0.1, max_tokens=4000)

        life_audit = audit_life(life, "life_audit")
        # Model review is an optional diagnostic, not another revision gate.
    passages = passage_selection(row["id"], life, anchors, variant_seed=narrative_seed)
    write_fixed_json(Path(output) / "stages" / row["id"] / "narrative_passages.json", passages)
    entrypoint = None
    if editorial_material:
        from rich_material import choose_entrypoint
        entrypoint = choose_entrypoint(life, row["id"], narrative_seed)
    prose = write_person_prose(row, selected, life, output, client, narrative_seed=narrative_seed,
                               writer_style=writer_style, reuse_run=reuse_run,
                               anchors=anchors, passages=passages, established_work=established_work,
                               entrypoint=entrypoint, precise=precise, writer_brief=writer_brief,
                               everyday_practices=practice_library is not None,
                               practice_interactions=practice_interactions,
                               relationship_context=relationship_context, recipe=recipe,
                               birth_chronology=birth_chronology,
                               recondition_history=history_reconditioning is not None)
    profile = {"id": row["id"], "recipe": recipe, "registry_sha256": row["registry_sha256"],
            "base": row["base"], "initial_components": initial, "editor": proposal,
            "believability": believability, "editor_invoked": editor_invoked,
            "selected_components": selected, "life_record": life, "life_audit": life_audit,
            "life_schema_version": LIFE_SCHEMA_VERSION, "context_version": factual_input["components"]["version"],
            "writer_interface_version": WRITER_INTERFACE_VERSION,
            "narrative_selection": {"anchors": anchors, "passages": passages},
            "life_field_diagnostics": life_field_diagnostics(life),
            "family_diagnostics": family_diagnostics(life, row["base"], selected,
                                                     require_timeline_shape=True), **prose,
            "assessment_status": "unreviewed", "population_certified": False}
    if recipe in PERSONALITY_RECIPES:
        profile["temperament_tolkning"] = temperament
    if recipe in JOINT_PERSONALITY_RECIPES:
        profile["personality_joint_receipt"] = copy.deepcopy(row["components"]["personality_joint_receipt"])
    if recipe in HISTORY_PERSONALITY_RECIPES:
        profile["personality_history_receipt"] = copy.deepcopy(row["components"]["personality_history_receipt"])
    from rich_personality_state_integration import carry_to_profile
    carry_to_profile(row, profile)
    from rich_migration_integration import carry_to_profile as carry_migration
    carry_migration(row, profile)
    if reconditioning_receipt is not None:
        from rich_recondition_integration import KEY
        profile[KEY] = reconditioning_receipt
    if recipe == RELIGIOUS_PRACTICE_RECIPE:
        profile["religious_practice_receipt"] = copy.deepcopy(row["components"]["religious_practice_receipt"])
    if work_record is not None:
        profile.update(work_record=work_record, established_work=established_work)
    if entrypoint is not None:
        profile["entrypoint_plan"] = entrypoint
    if practice_selection is not None:
        profile["practice_selection"] = practice_selection
    return profile


def validate_review(review):
    dimensions = {"richness", "individuality", "continuity", "plausibility", "swedish", "emotional_framing"}
    scores = review.get("scores", {})
    errors = []
    if set(scores) != dimensions or any(type(v) is not int or not 1 <= v <= 5 for v in scores.values()):
        errors.append("Invalid six-dimension rating")
    for key in ("issues", "new_major_attributes"):
        if not isinstance(review.get(key), list):
            errors.append("Missing review list: " + key)
    for issue in review.get("issues", []):
        if issue.get("severity") not in {"major", "minor"} or not issue.get("reason"):
            errors.append("Invalid issue")
    return errors


def review_person(profile, output, client, reuse_run=None, stage="independent_review"):
    runner = StageRunner(output, client, reuse_run=reuse_run, recipe=profile.get("recipe", RECIPE))
    references = reference_pack(ROOT, profile["base"].get("age", 40))
    document = {"base": base_context(profile["base"]),
                "components": compact_components(profile["selected_components"]),
                "life_record": profile["life_record"], "texts": profile["texts"],
                "skills_and_expertise_list": profile.get("skills_and_expertise_list", []),
                "hobbies_and_interests_list": profile.get("hobbies_and_interests_list", []),
                "work_record": profile.get("work_record"),
                "established_work": profile.get("established_work"),
                "component_narrative_policies": {
                    a["id"]: a["narrative_policy"] for a in profile["selected_components"]
                    if a.get("narrative_policy") is not None}}
    review = runner.run(profile["id"], stage, REVIEW_SYSTEM,
                        {**document, "references": references},
                        lambda x: validate_assessment(x, document, references), temperature=0.1, max_tokens=6000)
    review["assessment_type"] = "model"
    review["model"] = client.model
    review["provisional_pass"] = (min(review["scores"].values()) >= 4
                                   and not any(i["severity"] == "major" for i in review["issues"])
                                   and not review["new_major_attributes"]
                                   and not any(i["severity"] == "major" for i in (profile.get("life_audit") or {}).get("issues", [])))
    review["references_sha256"] = digest(references)
    review["limit"] = "Located quotations and model scores are not human validation; interpretation requires adjudication."
    return review


def component_counts(profiles, key):
    result = Counter()
    for profile in profiles:
        for assignment in profile[key]:
            result[assignment["id"] + ":" + json.dumps(assignment["value"], ensure_ascii=False, sort_keys=True)] += 1
    return dict(sorted(result.items()))


def cohort_summary(profiles):
    before = component_counts(profiles, "initial_components")
    after = component_counts(profiles, "selected_components")
    return {"recipe": profiles[0].get("recipe", RECIPE) if profiles else RECIPE,
            "n": len(profiles), "ids": [p["id"] for p in profiles],
            "words": {p["id"]: sum(len(s.split()) for s in p["texts"].values()) for p in profiles},
            "populated_fields": {p["id"]: sum(bool(s) for s in p["texts"].values()) for p in profiles},
            "component_counts_sampled": before, "component_counts_after_editor": after,
            "editor_count_changes": {k: after.get(k, 0) - before.get(k, 0) for k in set(before) | set(after)
                                     if after.get(k, 0) != before.get(k, 0)},
            "model_major_attributes": {p["id"]: p["life_record"]["major_attributes"] for p in profiles},
            "limits": ["Development cohort; population calibration has not yet been applied.",
                       "Important world-building additions are retained but not yet mapped to common population controls.",
                       "Schema validation does not verify prose semantics, Swedish quality or empirical joint distributions."],
            "population_certified": False}
