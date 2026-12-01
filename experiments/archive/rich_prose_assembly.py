"""Research-only prose-first composition and lossless span allocation.

The allocator returns IDs, never rewritten prose. Mechanical coverage is not
semantic field fitness, factual truth or literary acceptance.
"""
import hashlib
import json
import re

from rich_styleguide import SYSTEM as PREFERRED_SYSTEM
from rich_writer_interface import FIELD_MAP, normalize_prose, validate_writer_output

VERSION = "prose-first-span-assembly-0.1"
COMPOSE_TOKENS = 8192
ALLOCATE_TOKENS = 3072

_prefix = PREFERRED_SYSTEM.split("DISPOSITION OCH OMFÅNG", 1)[0]
_prefix = _prefix.replace(
    "Fördela stoffet mellan de elva fälten så att varje del tillför\nnågot.",
    "Låt stoffet utvecklas i sammanhängande stycken där varje del tillför något.")
COMPOSER_SYSTEM = _prefix + """DISPOSITION OCH OMFÅNG
Skriv nu själva porträttet som en sammanhängande text i tredje person, med
naturliga stycken och utan ämnesrubriker. Det är den färdiga prosan som läsaren
ska få, inte anteckningar eller ett synopsis för en senare skribent. Låt
personens innehåll bestämma ordningen och utveckla en tråd innan du går vidare.

Porträttet ska rymma personens vardag och bakgrund, arbete eller annan
sysselsättning, konkreta kunskaper, intressen, planer, rörelse, kultur, utflykter,
mat och hälsa. Ge områdena olika utrymme. En lugn vardag kräver ingen dramatik,
och ett barn eller en pensionär behöver inga påhittade karriärambitioner.
Skriv inte ett stycke per statistikrad eller följ denna uppräkning som disposition.
Den valda redaktionella ingången gäller stoff att utveckla när dess sammanhang
kommer in i berättelsen; du skriver inga namngivna fält i detta steg.

Sikta på omkring 600–850 ord totalt, med utrymme att avvika efter personens liv.
Skriv ingen analys, plan eller slutlig sammanfattning. Använd alla fasta fakta
och källramar som begränsningar även när du väljer att inte nämna en vanlig uppgift.

UTDATA
Svara endast med JSON: {"stycken":["första stycket","nästa stycke"],
"kunskaper":["konkret förmåga som framgår av prosan"],
"intressen":["konkret intresse som framgår av prosan"]}.
Välj själv antalet stycken. Listorna ska vara icke-tomma. Inga rubriker i styckena.
"""

ALLOCATOR_SYSTEM = """Ordna redan skriven svensk porträttprosa under de angivna
elva rubrikerna. Du får endast tilldela textenheter till rubriker; du får inte
skriva om, lägga till, upprepa eller stryka text. Returnera enheternas id.

Enheterna visar originalstycken och deras ordning. Håll ihop hänvisningar,
pronomen, svar och samband med det de syftar på. Bevara ordningen inom varje
fält. Låt en hel sammanhängande passage ligga tillsammans när en uppdelning
skulle göra den svår att förstå. Porträtt är personens huvudsakliga introduktion,
inte en kopia av de andra delarna. Bakgrund och sammanhang får innehålla familj,
historia och relationer. Arbetsliv och vardag gäller aktuell sysselsättning;
kunskaper och färdigheter gäller vad personen kan göra.

Alla enheter ska förekomma exakt en gång totalt. Varje fält behöver minst åtta
ord med relevant innehåll. Om det saknas användbart innehåll för ett fält ska
dess lista vara tom: flytta inte dit orelaterad text för att fylla rutan.
Detta registreras som saknad täckning. Du får inte hitta på ersättningstext.

Svara endast med JSON: {"falt":{"angiven rubrik":["p1s1","p1s2"]}}.
Använd exakt de elva rubrikerna i underlaget, även för tomma listor.
"""


def digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True,
        separators=(",", ":")).encode()).hexdigest()


def validate_composition(raw):
    if not isinstance(raw, dict) or set(raw) != {"stycken", "kunskaper", "intressen"}:
        return ["Expected stycken, kunskaper and intressen"]
    errors = []
    for key in raw:
        if (not isinstance(raw[key], list) or not raw[key]
                or not all(isinstance(x, str) and x.strip() for x in raw[key])):
            errors.append(key + " must be a nonempty list of nonempty strings")
    return errors


def units(raw):
    """Reversible slices at punctuation/whitespace boundaries, not linguistic truth.

    Keep common abbreviations and quoted endings intact. Uncertain boundaries
    can be allocated together. Manual reading still checks anaphora and field fit.
    Every non-whitespace character belongs to exactly one original slice.
    """
    errors = validate_composition(raw)
    if errors:
        raise ValueError("; ".join(errors))
    result = []
    abbreviation = re.compile(r"(?:t\.ex\.|bl\.a\.|dvs\.|osv\.|m\.m\.|o\.d\.|dr\.|prof\.|ca\.)$", re.I)
    boundary = re.compile(r"[.!?][\"”’»')\]]*\s+")
    for i, paragraph in enumerate(raw["stycken"], 1):
        start, number = 0, 0
        ends = []
        for match in boundary.finditer(paragraph):
            prefix = paragraph[:match.start()+1]
            if abbreviation.search(prefix) or re.search(r"(?:^|\s)[A-ZÅÄÖ]\.$", prefix):
                continue
            following = paragraph[match.end():].lstrip('"”’»(«„')
            if following and following[0].islower():
                continue  # E.g. ”Kom hit!” säger hon belongs to one sentence.
            ends.append(match.end())
        ends.append(len(paragraph))
        for end in ends:
            chunk = paragraph[start:end]
            left = start + len(chunk) - len(chunk.lstrip())
            right = end - (len(chunk) - len(chunk.rstrip()))
            if left < right:
                number += 1
                result.append({"id": f"p{i}s{number}", "paragraph": i,
                    "start": left, "end": right, "text": paragraph[left:right]})
            start = end
    return result


def allocation_payload(raw):
    return {"falt": list(FIELD_MAP), "enheter": units(raw)}


def allocation_errors(raw, allocation, *, require_coverage=True):
    if not isinstance(allocation, dict) or set(allocation) != {"falt"}:
        return ["Expected only falt"]
    fields = allocation["falt"]
    if not isinstance(fields, dict) or set(fields) != set(FIELD_MAP):
        return ["Expected exactly eleven field labels"]
    source = units(raw)
    order = {u["id"]: i for i, u in enumerate(source)}
    found, errors = [], []
    for label, ids in fields.items():
        if not isinstance(ids, list) or not all(isinstance(x, str) for x in ids):
            errors.append(label + ": IDs must be strings in a list")
            continue
        found.extend(ids)
        if any(x not in order for x in ids):
            errors.append(label + ": unknown unit")
        elif ids != sorted(ids, key=order.get):
            errors.append(label + ": original order changed")
    if len(found) != len(set(found)):
        errors.append("A unit is repeated")
    if set(found) != set(order):
        errors.append("Every original unit must be allocated exactly once")
    if errors or not require_coverage:
        return errors
    by_id = {u["id"]: u for u in source}
    for label, ids in fields.items():
        if sum(len(by_id[x]["text"].split()) for x in ids) < 8:
            errors.append(label + ": missing substantive coverage (minimum eight words)")
    return errors


def assemble(raw, allocation):
    errors = allocation_errors(raw, allocation)
    if errors:
        raise ValueError("; ".join(errors))
    source = units(raw)
    by_id = {u["id"]: u for u in source}
    order = {u["id"]: i for i, u in enumerate(source)}
    texts = {}
    for label, ids in allocation["falt"].items():
        chunks, previous = [], None
        for ident in ids:
            item = by_id[ident]
            separator = (" " if previous and item["paragraph"] == previous["paragraph"]
                         and order[ident] == order[previous["id"]]+1 else "\n\n")
            chunks.append((separator if chunks else "") + item["text"])
            previous = item
        texts[label] = "".join(chunks)
    result = {"texter": texts, "kunskaper": list(raw["kunskaper"]), "intressen": list(raw["intressen"])}
    assert not validate_writer_output(result)
    return {"profile_fields": normalize_prose(result),
            "receipt": {"version": VERSION, "composition_sha256": digest(raw),
                        "allocation_sha256": digest(allocation), "units_sha256": digest(source),
                        "units": len(source), "rewritten_units": 0, "dropped_units": 0,
                        "duplicated_units": 0,
                        "scope": "Exact source text slices; whitespace joins only. Semantic fit and cross-field continuity require reading."}}
