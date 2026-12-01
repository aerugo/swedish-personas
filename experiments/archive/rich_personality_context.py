"""Experimental semantic projection of ten aspects, with no inference call.

These are Swedish editorial glosses of BFAS constructs, not validated Swedish
scale items or new observations. This module is not enabled by production defaults.
"""
from rich_temperament_aspects import payload as validate_scores

VERSION = "defined-bfas-context-0.1"
SOURCE = "https://ipip.ori.org/BFASKeys.htm"

# Keep aspects separate; do not infer intelligence, occupation, diagnosis,
# biography events or moral worth from self-report-like modeled scores.
DEFINITIONS = {
    "compassion": ("Medkänsla", "Mottaglighet för andras känslor och behov; benägenhet att bry sig om hur andra har det."),
    "politeness": ("Hänsyn i motsättningar", "Återhållsamhet med att pressa, förolämpa eller utnyttja andra; respekt för andra och för gränser. Det gäller mer än artighetsfraser."),
    "industriousness": ("Flit och genomförande", "Att komma i gång, hålla fast vid en uppgift och slutföra den; självdisciplin. Detta är skilt från ordningsbehov och perfektionism."),
    "orderliness": ("Ordningsbehov", "Att vilja hålla saker organiserade, följa rutiner och ha detaljer som man vill ha dem. Detta är skilt från att få mycket gjort."),
    "assertiveness": ("Att ta plats", "Att föra fram sin mening, ta initiativ i en grupp och ta ledningen. Detta är skilt från sällskapsglädje."),
    "enthusiasm": ("Social entusiasm", "Sällskapsglädje, social värme och att uttrycka positiva känslor. Detta är skilt från att ta ledningen."),
    "volatility": ("Känslomässig reaktivitet", "Benägenhet att lätt bli irriterad eller upprörd och att få skiftande humör. Detta är skilt från oro och modlöshet."),
    "withdrawal": ("Oro och sårbarhet", "Benägenhet till tvivel, oro, rädsla eller modlöshet när något känns svårt. Här betyder ordet inte introversion, att dra sig undan sällskap eller att ogilla stora grupper."),
    "intellect": ("Intellektuellt engagemang", "Engagemang i idéer och resonemang och upplevd lätthet att hantera abstraktion eller komplex information. Poängen är inte ett uppmätt IQ eller bevis för kunskap."),
    "openness": ("Estetisk öppenhet", "Mottaglighet för konst, musik, skönhet och fantasi. Detta är en aspekt, inte hela domänen Openness/Intellect; ett lågt värde betyder inte ointresse för abstrakta idéer."),
}

LIFE_APPENDIX = """personlighet_aspekter innehåller tio modellerade tendenspoäng och
deras betydelser. Det är statistiskt samplad variation, inte en personbedömning
eller en lista över händelser som ska inträffa. Läs varje aspekt för sig; två
aspekter i samma par kan skilja sig åt. Värden nära modellens mittpunkt ger svagt
stöd för att framhäva något. En hög eller låg poäng bestämmer inte varje reaktion.

Använd profilen som en möjlighet när du utvecklar vardagligt samspel och val i
just det liv som redan finns. Olika situationer kan locka fram olika sidor. Det
behövs ingen särskild scen, konflikt, diagnos eller prestation för att visa ett
drag. Låt sådant som händer bära tolkningen i stället för att skriva en allmän
psykologisk beskrivning. Ingen aspekt måste synas eller få ett eget textstycke.
Skriv inte poäng eller psykologiska skalnamn i livsunderlaget eller porträttet.
"""


def context(scores):
    scores = validate_scores(scores)
    return {
        "version": VERSION,
        "status": "modellerade tendenser; inga nya biografiska fakta",
        "skala": "T-skala 20–80; 50 är modellens mittpunkt och 10 poäng ungefär en standardavvikelse. Detta är inte uppmätta svenska BFAS-normer.",
        "riktning": "Högre poäng anger större benägenhet i den beskrivna riktningen; lägre poäng mindre. Ingen poäng anger hur ofta en särskild handling sker.",
        "aspekter": [{"id": name, "poang": value, "namn": DEFINITIONS[name][0],
                       "betydelse": DEFINITIONS[name][1]}
                      for name, value in scores.items()],
    }


def replace_sketch(system, life_payload, scores):
    """Replace only the archived sketch interface; preserve all other inputs."""
    from copy import deepcopy
    from rich_temperament_aspects import LIFE_APPENDIX as OLD_APPENDIX
    suffix = "\n\n" + OLD_APPENDIX
    if not system.endswith(suffix) or "temperament_tolkning" not in life_payload:
        raise ValueError("Expected the exact archived ten-aspect sketch interface")
    if "personlighet_aspekter" in life_payload:
        raise ValueError("An aspect context is already present")
    updated = deepcopy(life_payload)
    del updated["temperament_tolkning"]
    updated["personlighet_aspekter"] = context(scores)
    return system[:-len(suffix)] + "\n\n" + LIFE_APPENDIX, updated
