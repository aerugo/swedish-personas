"""Research material elicitation: seeded follow-ups on existing everyday drafts.

No trait draws, factual edits, quality judgments, or automatic rewrite loop.
The complete factual/source context is retained. Only declared fictional note
texts can change; the caller records their provenance and rebinds selection.
"""
import copy
import hashlib
import json

VERSION = "everyday-material-questions-0.1"
MAX_TOKENS = 3072
SYSTEM = """Du tar fram berättarstoff om en fiktiv person i Sverige. En skribent har
ställt några följdfrågor om personens redan etablerade vardag. Besvara frågorna
så att skribenten får något faktiskt att berätta, inte ett omdöme om personen.

Svaren är nya fiktiva livsanteckningar i tredje person. Utveckla de valda
aktiviteterna med handlingar, små val och konkreta omständigheter. Andra personer
får göra något själva när de ingår. Ett svar kan vara en kort vana, ett särskilt
tillfälle eller några sammanhängande iakttagelser. Du behöver inte skapa en
konflikt, sensmoral, lösning, positiv känsla eller ett samtal i varje svar.

Fasta personer, familjeförhållanden, tidslinje, arbete och statistiska ramar
gäller. Tidigare formuleringar om ro, mening eller personlighet är däremot inga
krav på svarens ton. Ange inte vilken god egenskap handlingen bevisar. Använd
vanliga svenska ord. Det är tillåtet att ge ett enkelt besked och sedan sluta.

Vardagsfiktionen får fylla i exempelvis en maträtt, ett föremåls användning,
en reaktion eller ett samtalsämne. Den får inte skapa diagnoser, brott, inkomster,
familjemedlemmar, ursprung, tro eller större livshändelser. Ändra inte frekvenser.
Alla källramar gäller också när en uppgift inte ska nämnas. Övriga anteckningar
ger kontinuitet men ska inte skrivas om. Du behöver inte göra något av svaren
till en sammanfattning av hela personen. Ett svar ryms ofta i ett par eller några
meningar, omkring 30–60 ord. Variera omfattning efter innehållet.

Svara endast med JSON: {"svar":[{"id":"angivet detalj-id","text":"ny anteckning"}]}.
Besvara exakt de angivna frågorna. Inga betyg, förklaringar eller nya nycklar.
"""

QUESTIONS = (
    "Hur går detta till vid ett vanligt tillfälle? Följ vad personen faktiskt gör en stund.",
    "Vilka små val gör personen inom den här aktiviteten? Ge ett konkret exempel som passar resten av livet.",
    "Vad skulle någon som kände personen kunna berätta om just den här vanan, utöver hur ofta den förekommer?",
    "Vad händer under den här aktiviteten? Utveckla ett innehåll som kan berättas utan ett avslutande omdöme.",
)
# Activity measures permit ordinary elaboration. Consequential traits, histories
# and absences are never selected for this stage. Inclusion here is a method
# scope, not a population distribution or a requirement to mention the topic.
ACTIVITIES = frozenset((
    "som_board_games", "som_reading_to_child", "som_crafts", "som_drawing_painting",
    "som_book_reading", "som_audiobook", "som_diary_poetry", "som_music_listening",
    "som_photography_filming", "som_digital_games", "som_study_circle",
    "som_political_discussion", "som_friends_socialising", "som_library",
    "som_restaurant_bar_pub", "som_outdoors", "som_exercise", "som_tv_series",
    "volunteering_culture", "volunteering_social", "volunteering_housing",
    "volunteering_interest_union", "volunteering_sport", "base:occupation",
))


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False,
        separators=(",", ":")).encode()).hexdigest()


def select(profile, payload, seed):
    chosen_entry = (profile.get("entrypoint_plan", {}).get("selected") or {}).get("detail_id")
    eligible = [d for d in payload["berattelsematerial"]
                if d.get("origin") == "fictional_elaboration" and d["id"] != chosen_entry
                and set(d.get("anchor_ids", [])) & ACTIVITIES]
    scope = [VERSION, profile["id"], seed]
    n = 2 + int(digest(scope + ["count"]), 16) % 3
    eligible.sort(key=lambda d: (digest(scope + ["detail", d["id"]]), d["id"]))
    questions = [{"id": d["id"], "utgangspunkt": d["text"],
                  "fraga": QUESTIONS[int(digest(scope + ["question", d["id"]]), 16) % len(QUESTIONS)]}
                 for d in eligible[:n]]
    return {"version": VERSION, "seed": seed, "id": profile["id"],
            "eligible_ids": sorted(d["id"] for d in eligible), "questions": questions,
            "source_payload_sha256": digest(payload),
            "scope": "2-4 seeded opportunities for optional ordinary fictional material, not final prose quotas"}


def payload_for(profile, writer_payload, seed):
    plan = select(profile, writer_payload, seed)
    # Preserve complete source semantics and all ten aspect values exactly.
    payload = {"givna_forhallanden": copy.deepcopy(writer_payload["givna_forhallanden"]),
               "statistiska_ramar": copy.deepcopy(writer_payload["statistiska_ramar"]),
               "ovriga_anteckningar": [{"id": d["id"], "text": d["text"]}
                                       for d in writer_payload["berattelsematerial"]],
               "fragor": copy.deepcopy(plan["questions"])}
    return plan, payload


def validate_answers(raw, plan):
    if not isinstance(raw, dict) or set(raw) != {"svar"} or not isinstance(raw["svar"], list):
        return ["Expected only svar array"]
    expected = {q["id"] for q in plan["questions"]}
    found, errors = [], []
    for item in raw["svar"]:
        if (not isinstance(item, dict) or set(item) != {"id", "text"}
                or not isinstance(item["id"], str) or not isinstance(item["text"], str)
                or not item["text"].strip()):
            errors.append("Each answer requires exactly a detail id and nonempty text")
        else:
            found.append(item["id"])
    if len(found) != len(set(found)) or set(found) != expected:
        errors.append("Answer IDs must match the selected questions exactly")
    return errors
