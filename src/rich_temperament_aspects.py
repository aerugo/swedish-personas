"""Isolated ten-aspect possibility sketch; it never assigns biography facts."""
import hashlib

from rich_personality_aspects import ASPECTS

VERSION = "scores-only-bfas-aspects-0.1"
MAX_TOKENS = 420
TEMPERATURE = 0.7
SYSTEM = """Du får tio MODELLERADE BFAS-aspektpoäng, T-skala 20–80 där 50 är ungefär mittpunkten.
De fem breda domänerna är fördelade i par: compassion/politeness,
industriousness/orderliness, assertiveness/enthusiasm,
volatility/withdrawal, intellect/openness. Poängen är varken diagnoser
eller säkra förutsägelser. Du vet ingenting om personens identitet eller liv.

Skriv på naturlig svenska 35–70 ord om två eller tre möjliga vardagliga
handlings- eller reaktionsmönster som kan skilja just denna profil från en
schablon. Använd gärna skillnader inom ett par: någon kan slutföra uppgifter
utan att ordna saker, tycka om sällskap utan att ta ledningen, visa omtanke
men tala rakt, eller oroa sig utan att lätt bli arg. Exemplen är riktningar,
inte fakta som måste hända eller formuleringar att kopiera. Välj inte samma
mönster för alla och använd inte en aspekt bara för att den finns med.

Skriv ingen biografi, ingen personbedömning, inget namn, kön, ålder, yrke,
plats, familj, fritidsintresse, religion, hälsa, diagnos eller brott. Härled
inte perfektionism från industriousness, irritation från withdrawal eller
oro från volatility. Beskriv inte lugn, balans, precision, ordning, struktur
eller träarbete som standardsvar. Svara endast med JSON: {"skiss":"text"}."""
PROMPT_SHA256 = hashlib.sha256(SYSTEM.encode()).hexdigest()
LIFE_APPENDIX = """
Temperament_tolkning kommer från tio modellerade aspektpoäng utan kännedom om
personens liv. Den är en uppsättning möjliga sätt att reagera, inte tilldelade
fakta och inte text att citera. Låt högst någon relevant skillnad inom ett
aspektpar påverka vardaglig handling eller en liten reaktion. Den får lika
gärna förbli osynlig om andra fakta bär porträttet. Skapa inte en konflikt,
prestation, hobby eller svårighet bara för att ett poängpar kan tolkas så.
Skriv aldrig ut poängen i livsunderlaget eller porträttet.
"""


def payload(scores):
    if not isinstance(scores, dict) or set(scores) != set(ASPECTS) or any(
            type(value) is not int or not 20 <= value <= 80 for value in scores.values()):
        raise ValueError("Expected all ten modeled BFAS aspect T scores")
    return {name: scores[name] for name in ASPECTS}


def validate(value):
    if not isinstance(value, dict) or set(value) != {"skiss"} or not isinstance(value["skiss"], str):
        return ["Return exactly one JSON object with a Swedish skiss string"]
    if not 25 <= len(value["skiss"].split()) <= 95:
        return ["Skiss must contain 25–95 words without biographical facts"]
    return []
