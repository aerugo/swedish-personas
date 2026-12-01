"""Scores-only Swedish temperament sketch, before the model sees a persona."""
import hashlib

VERSION = "scores-only-temperament-0.1"
MAX_TOKENS = 380
TEMPERATURE = 0.75
SYSTEM = """Du får endast fem T-poäng (20–80, 50 är genomsnittet) för en fiktiv vuxen:
openness=öppenhet, conscientiousness=samvetsgrannhet, extraversion=utåtriktning,
agreeableness=välvillighet, neuroticism=benägenhet till oro och starkare negativa känslor.
Skriv på naturlig svenska en kort tolkningsskiss, 35–75 ord, med två eller tre
möjliga vardagliga beteenden eller reaktioner som kan hänga ihop med just denna
kombination. Låt dragen samspela: en social person kan vara slarvig, en ordningsam
person kan vara lättirriterad, och ingen behöver vara lugn eller duktig.
Skriv ingen biografi, inget namn, yrke, kön, ålder, plats, familj, hobby,
diagnos eller säker orsak. Förutsäg inte brott, religion eller hälsa.
Inget drag är ett öde och alla fem behöver inte synas i en levnadsteckning.
Undvik klyschor om trygghet, balans, struktur, precision och personlig utveckling.
Svara endast med JSON: {"skiss":"svensk text"}."""
PROMPT_SHA256 = hashlib.sha256(SYSTEM.encode()).hexdigest()
LIFE_APPENDIX = """
Temperament_tolkning är skriven utifrån fem numeriska vuxenpoäng utan kännedom
om personens liv. Använd den som ett möjlighetsrum, inte som tilldelad händelse
eller text att citera. Låt högst ett par drag märkas i förenliga handlingar och
reaktioner; andra kan förbli osynliga. Alla behöver inte vara lugna, metodiska,
träslöjdande eller sympatiska. Skapa inte en obligatorisk negativ episod.
Den strukturerade poängvektorn får inte skrivas ut i livsunderlaget.
"""


def payload(scores):
    from rich_personality import TRAITS
    if not isinstance(scores, dict) or set(scores) != set(TRAITS) or any(
            type(v) is not int or not 20 <= v <= 80 for v in scores.values()):
        raise ValueError("Invalid Big Five scores for isolated temperament sketch")
    return {trait: scores[trait] for trait in TRAITS}


def validate(value):
    if not isinstance(value, dict) or set(value) != {"skiss"} or not isinstance(value["skiss"], str):
        return ["Return exactly one JSON object with a Swedish skiss string"]
    words = value["skiss"].split()
    if not 25 <= len(words) <= 100:
        return ["Skiss must contain 25–100 words without biography or demographic facts"]
    return []
