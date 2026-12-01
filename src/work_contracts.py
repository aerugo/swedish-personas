"""Shared work-profile schemas and compatibility behavior.

This standard-library-only module has no generator, transport or dataset imports.
The current rich pipeline uses the schema and taxonomy lookup. ``work_profile``
retains the released-v3 prompt, validation and share normalization for historical
callers and the explicitly requested post-life work adapter. New rich runs build
fixed work before life through ``rich_work``.
"""

WORK_SYSTEM = """Du beskriver arbetsuppgifter i svenska yrken till en datamängd som ska användas för att bygga realistiska övningsuppgifter för AI-system. Var saklig, konkret och korrekt. Skriv på svenska. Svara endast med JSON enligt schemat."""

COMPUTER = ("helt", "delvis", "nej")

SENIORITY = ("ny i yrket", "några års erfarenhet", "erfaren", "mycket erfaren", "arbetsledande")

TEXT = {"type": "string"}


def strings(low, high):
    return {"type": "array", "items": TEXT, "minItems": low, "maxItems": high}


def obj(props):
    return {"type": "object", "properties": props, "required": list(props), "additionalProperties": False}


def profile_schema(task_ids, titles):
    return obj({
        "job_title": TEXT, "workplace": TEXT, "seniority": {"type": "string", "enum": list(SENIORITY)},
        "tasks": {"type": "array", "minItems": 4, "maxItems": 7, "items": obj({
            "task_id": {"type": "string", "enum": task_ids}, "share_percent": {"type": "integer", "minimum": 5, "maximum": 70}, "detail": TEXT})},
        "tools": strings(2, 8),
    })


def group(taxonomy, code):
    """Official text for an occupation group. SCB splits manager groups by level (1211, 1212) where the
    taxonomy has one group (1210), and a few groups differ in the last digit."""
    for key in (code, code[:3] + "0"):
        if key in taxonomy:
            return taxonomy[key]
    near = sorted(k for k in taxonomy if k[:3] == code[:3])
    return taxonomy[near[0]] if near else {"label": "", "definition": "", "titles": [], "skills": []}


def work_profile(client, seed, catalogue, taxonomy, base):
    entry = catalogue.get(seed["occupation_code"])
    if not entry:
        return None, 0, 0, ["no catalogue for occupation"]
    ids = [t["task_id"] for t in entry["tasks"]]
    titles = group(taxonomy, seed["occupation_code"])["titles"]
    user = (f"Person: {seed['first_name']} {seed['last_name']}, {seed['sex'].lower()}, {seed['age']} år, bor i {seed['kommun']} kommun ({seed['lan']}).\n"
            f"Utbildning: {seed['education_level']}\nSysselsättning: {seed['employment_status']}\n"
            f"Yrkesgrupp (SSYK {seed['occupation_code']}): {seed['occupation']}\nBransch: {seed['industry']}\n"
            f"Yrkestitlar i gruppen: {', '.join(titles[:40]) or 'saknas'}\n\nUppgifter i yrkesgruppen:\n"
            + "\n".join(f"{t['task_id']}: {t['task']}" for t in entry["tasks"])
            + "\n\nBeskriv den här personens arbete:\n"
            "- job_title: en konkret yrkestitel, helst en av titlarna ovan, som passar ålder, utbildning och bransch.\n"
            "- workplace: typ av arbetsplats och ungefärlig storlek, rimlig för kommunen. Använd inte verkliga företagsnamn; offentliga arbetsgivare som en region eller kommun får nämnas.\n"
            "- seniority: rimlig för åldern.\n"
            "- tasks: de 4-7 uppgifter ur listan som personen faktiskt gör en vanlig vecka. share_percent är andelen av arbetstiden och ska summera till 100. detail är en mening om hur just den här personen gör uppgiften på sin arbetsplats.\n"
            "- tools: de system, verktyg eller maskiner personen använder mest.\n"
            "Olika personer i samma yrkesgrupp har olika tyngdpunkt: välj en tydlig inriktning.")

    def check(result):
        picked = [t["task_id"] for t in result.get("tasks", [])]
        found = []
        if len(set(picked)) != len(picked) or not set(picked) <= set(ids):
            found.append("bad task ids")
        if not 60 <= sum(t["share_percent"] for t in result.get("tasks", [])) <= 140:
            found.append("shares do not sum to about 100")
        if len(result.get("job_title", "").strip()) < 3 or "yrkesgrupp" in result.get("job_title", "").lower():
            found.append("bad job title")
        return found

    result, tokens, retries, problems = client.attempt(WORK_SYSTEM, user, profile_schema(ids, titles), base + 100, check)
    if problems:
        return None, tokens, retries, problems
    total = sum(t["share_percent"] for t in result["tasks"])
    for t in result["tasks"]:  # rescale so that the shares sum to exactly 100
        t["share_percent"] = round(100 * t["share_percent"] / total)
    result["tasks"].sort(key=lambda t: -t["share_percent"])
    result["tasks"][0]["share_percent"] += 100 - sum(t["share_percent"] for t in result["tasks"])
    return result, tokens, retries, []
