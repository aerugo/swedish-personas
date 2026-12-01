"""One bounded prose refinement, with explicit adjudication and re-review.

The life record and sampled components are immutable here. The reviewer supplies
fallible feedback, not new facts. Failed re-review never erases the revised prose.
"""
import copy
from pathlib import Path
import rich_pipeline

from rich_assessment import DIMENSIONS, validate_assessment
from rich_pipeline import (StageRunner, base_context, compact_components, digest,
                           review_person, validate_prose, write_json)

VERSION = "rich-prose-refinement-0.2"
PROSE_KEYS = ("texts", "skills_and_expertise_list", "hobbies_and_interests_list")
REPAIR_STAGE = "prose_repair"
REVIEW_STAGE = "independent_review_after_prose_repair"
MUTABLE_KEYS = set(PROSE_KEYS) | {"review", "assessment_status", "prose_history",
                                "review_history", "prose_refinement", "automatic_quality"}

SYSTEM = """Du bearbetar en redan skriven svensk biografi, en gång, med ett fast livsunderlag.
Målet är ett rikt, trovärdigt porträtt av en bestämd människa. Granskarens förslag
är omdömen och kan vara fel. Läs hela livsunderlaget, särskilt de exakta d-id som
kopplats till varje anmärkning, innan du ändrar något. Bedöm VARJE feedback_target:
fix om du gör en motiverad förbättring, retain om den befintliga skildringen fungerar.
Motivera beslutet och ange de faktiska life_detail_ids du använt. Ett legitimt retain
är bättre än att följa ett felaktigt förslag. Hitta inte på evidens eller d-id.

Bevara personens familj, relationer, historia, tidigare och nuvarande sysselsättning,
identiteter, ursprung, ekonomi och hälsa enligt base, components och life_record.
Ändra inte livsunderlaget eller större fakta och lägg inte till nya sådana. Ta inte
bort familj, livshändelser eller vardagsfiktion för att lösa en saknad källa, en
brist i en logg eller en felaktig granskaranmärkning. Om ett verkligt problem kräver
ändrat livsunderlag: behåll fakta, förklara begränsningen i adjudication och försök
inte dölja problemet genom att göra personen tommare. En nytillkommen större
uppgift i själva texten får däremot rättas tillbaka till det fasta livsunderlaget.

Rimlig vardagsfiktion är tillåten: maträtter, arbetsmoment, böcker, små ärenden,
utrustning, samtalsämnen och konkreta sätt att göra saker. Utveckla befintliga
relationer och aktiviteter med sammanhängande detaljer så läsaren lär känna
personen. Skapa inte ytterligare en familjemedlem, diagnos, kris, förlust eller
religiös övertygelse för att göra texten mer individuell. Lägg inte på obligatorisk
tragedi, framgång, lärdom eller försoning. Vanligt ganska nöjt liv får vara rikt.

Behåll substans och särdrag som fungerar. Minska generiskt beröm, abstrakta
förklaringar, amerikanskt självhjälpsspråk och upprepningar. Låt handlingar visa
relationer och intressen. Upprepa inte samma ekonomiska begränsning i flera
fritidsfält. För barn handlar professional_persona om skola/förskola. Bevara
angivna frekvenser, tidsperioder och personkrets. Fyll inte ut för längdens skull,
korta inte ned till registerparafras och optimera inte för poäng eller ordantal.
Listorna ska stämma med de reviderade texterna. Alla elva fält ska förbli fylliga
och åldersanpassade. Ändra bara det som gör porträttet bättre eller mer korrekt.

Returnera enbart JSON:
{"texts":{alla elva fältnamn:"hela reviderade texten"},
"skills_and_expertise_list":["färdigheter från texten"],
"hobbies_and_interests_list":["intressen från texten"],
"adjudications":[{"target_id":"issue:0|new_attribute:0|quality:dimension",
"decision":"fix|retain","reason":"konkret motivering",
"life_detail_ids":["befintliga d-id som faktiskt ger stöd, annars tom lista"]}]}.
En adjudication per exakt target_id; inga egna eller utelämnade targets. Returnera
inga ändringar av base, components eller life_record. Ingen granskningsdiskussion,
källhänvisning eller pipelineförklaring får hamna i biografins elva textfält.
"""


def prose_state(profile):
    return {key: copy.deepcopy(profile[key]) for key in PROSE_KEYS}


def fixed_state(profile):
    # New statistical/work/identity fields are fixed by default, too.
    return {key: value for key, value in profile.items() if key not in MUTABLE_KEYS}


def feedback_targets(profile):
    """Include the actual linked life entries, not just the reviewer's paraphrase."""
    review = profile.get("review")
    if not isinstance(review, dict):
        raise ValueError("Final prose refinement requires an existing independent review")
    document = {"base": base_context(profile["base"]), "components": compact_components(profile["selected_components"]),
                "life_record": profile["life_record"], **prose_state(profile),
                "established_work": profile.get("established_work"),
                "work_record": profile.get("work_record"),
                "component_narrative_policies": {item["id"]: item["narrative_policy"]
                     for item in profile["selected_components"] if item.get("narrative_policy")}}
    errors = validate_assessment(review, document)
    if errors:
        raise ValueError("Cannot refine from an invalid review: " + str(errors))
    details = {d["id"]: d for d in profile["life_record"]["details"]}
    targets = []
    for kind, records, link_key in (("issue", review["issues"], "life_detail_ids"),
                                     ("new_attribute", review["new_major_attributes"], "life_detail_ids_checked")):
        for index, item in enumerate(records):
            linked = item[link_key]
            targets.append({"id": kind + ":" + str(index),
                            "feedback": {k: copy.deepcopy(v) for k, v in item.items() if k != link_key},
                            "linked_life_details": [copy.deepcopy(details[i]) for i in linked]})
    for dimension in sorted(DIMENSIONS):
        if review["scores"][dimension] < 4:
            targets.append({"id": "quality:" + dimension, "dimension": dimension,
                            "feedback": "Granskaren bedömer denna aspekt som otillräcklig. Pröva om porträttet kan bli mer specifikt och sammanhängande utan nya större fakta.",
                            "linked_life_details": []})
    return targets


def validate_refinement(result, targets, life_record):
    errors = validate_prose(result)
    if set(result) != set(PROSE_KEYS) | {"adjudications"}:
        errors.append("Only all eleven texts, both lists and adjudications may be returned; life/base/components are fixed")
    adjudications = result.get("adjudications")
    if not isinstance(adjudications, list):
        return errors + ["adjudications must be an array"]
    expected = {t["id"] for t in targets}
    actual = [a.get("target_id") if isinstance(a, dict) else None for a in adjudications]
    if len(actual) != len(expected) or any(not isinstance(i, str) for i in actual) or set(actual) != expected:
        errors.append("Address every exact feedback target once; no missing, repeated or extra target IDs")
    known_details = {d["id"] for d in life_record["details"]}
    for item in adjudications:
        if not isinstance(item, dict):
            errors.append("Every adjudication must be an object")
            continue
        if set(item) != {"target_id", "decision", "reason", "life_detail_ids"}:
            errors.append("Every adjudication needs target_id, decision, reason and life_detail_ids")
        if item.get("decision") not in {"fix", "retain"} or not isinstance(item.get("reason"), str) or not item["reason"].strip():
            errors.append("Every target needs a fix/retain decision and substantive reason")
        ids = item.get("life_detail_ids")
        if not isinstance(ids, list) or any(not isinstance(i, str) for i in ids) or not set(ids) <= known_details:
            errors.append("Adjudication life_detail_ids must refer to actual fixed life entries")
    return errors


def _rereview(profile, output, reviewer, reuse_run, profile_directory=None):
    path = Path(profile_directory or Path(output) / "profiles") / (profile["id"] + ".json")
    # Save BEFORE the network call; an unavailable reviewer cannot erase a repair.
    profile["assessment_status"] = "prose_refined_pending_review"
    profile["prose_refinement"]["status"] = "pending_review"
    profile["prose_refinement"].pop("last_review_error", None)
    write_json(path, profile)
    try:
        review = review_person(profile, output, reviewer, reuse_run=reuse_run, stage=REVIEW_STAGE)
    except Exception as error:
        if isinstance(error, getattr(rich_pipeline, "DrainRequested", ())):
            raise
        profile["assessment_status"] = "prose_refined_review_failed"
        profile["prose_refinement"]["status"] = "review_failed"
        profile["prose_refinement"]["last_review_error"] = type(error).__name__ + ": " + str(error)
        write_json(path, profile)
        raise
    profile["review"] = review
    profile["assessment_status"] = "model_reviewed"
    profile["prose_refinement"]["status"] = "reviewed"
    profile["prose_refinement"]["review_sha256"] = digest(review)
    write_json(path, profile)
    return profile


def refine_person(profile, output, writer, reviewer, reuse_run=None, *, profile_directory=None):
    """At most one logical repair and re-review; matching StageRunner receipts resume."""
    if profile.get("prose_refinement"):
        marker = profile["prose_refinement"]
        if (marker.get("version") != VERSION or marker.get("after_prose_sha256") != digest(prose_state(profile)) or
                marker.get("fixed_state_sha256") != digest(fixed_state(profile))):
            raise ValueError("Refined profile or its fixed life changed; use a new development run")
        if marker.get("status") == "reviewed":
            if marker.get("review_sha256") != digest(profile.get("review")):
                raise ValueError("Refinement re-review changed after its receipt")
            return profile
        if marker.get("status") not in {"pending_review", "review_failed"}:
            raise ValueError("Unknown refinement status")
        return _rereview(copy.deepcopy(profile), output, reviewer, reuse_run, profile_directory)
    targets = feedback_targets(profile)
    if not targets:
        return profile
    if reviewer is None:
        raise ValueError("A prose refinement requires one subsequent independent re-review")
    updated = copy.deepcopy(profile)
    old_prose = prose_state(profile)
    old_review = copy.deepcopy(profile["review"])
    payload = {"base": base_context(profile["base"]), "components": compact_components(profile["selected_components"]),
               "life_record": profile["life_record"], "current_prose": old_prose, "feedback_targets": targets,
               "established_work": profile.get("established_work"), "work_record": profile.get("work_record"),
               "component_narrative_policies": {item["id"]: item["narrative_policy"]
                    for item in profile["selected_components"] if item.get("narrative_policy")},
               "review_context": {k: copy.deepcopy(old_review.get(k)) for k in
                                  ("summary", "style_reference_comparison", "v3_substance_comparison")}}
    from rich_pipeline import RECIPE
    runner = StageRunner(output, writer, reuse_run=reuse_run, recipe=profile.get("recipe", RECIPE))
    result = runner.run(profile["id"], REPAIR_STAGE, SYSTEM, payload,
                        lambda value: validate_refinement(value, targets, profile["life_record"]),
                        temperature=0.5, max_tokens=5000)
    updated.update({key: result[key] for key in PROSE_KEYS})
    updated.setdefault("prose_history", []).append({"stage": "prose", "prose": old_prose, "sha256": digest(old_prose)})
    updated.setdefault("review_history", []).append({"stage": "independent_review", "review": old_review,
                                                    "prose_sha256": digest(old_prose)})
    updated.pop("review", None)
    updated["prose_refinement"] = {"version": VERSION, "stage": REPAIR_STAGE, "review_stage": REVIEW_STAGE,
                                  "input_profile_sha256": digest(profile), "before_prose_sha256": digest(old_prose),
                                  "after_prose_sha256": digest(prose_state(updated)),
                                  "fixed_state_sha256": digest(fixed_state(profile)),
                                  "targets": targets, "adjudications": result["adjudications"], "status": "pending_review",
                                  "limit": "One fallible model refinement and re-review; schema checks do not prove semantic fact preservation."}
    return _rereview(updated, output, reviewer, reuse_run, profile_directory)
