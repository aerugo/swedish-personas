"""Export complete rich cohorts through the existing Swedish Personas schemas.

This module never infers an occupation, identity or country from biography text.
The optional ``work`` command reuses the original catalogue/work-profile schema;
``export`` itself makes no inference calls and never publishes anything.
"""
import argparse
import ast
import copy
import hashlib
import json
import re
import shutil
import tempfile
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

from dataset_schema import SCHEMA, SEED_SCHEMA, CONDITION_SCHEMA, STRUCTURED, SEED, TEXT, INTS
from grounded_population import FIELDS
from work_contracts import COMPUTER, SENIORITY, profile_schema, work_profile
from rich_writer_interface import VERSION as WRITER_INTERFACE_VERSION, normalize_prose
from rich_work import load_catalogue, established_occupation, validate_work
import rich_work as prelife_work

from rich_model_policy import stage_tokens

ROOT = Path(__file__).resolve().parents[1]
VERSION = "rich-export-0.6.0"
SUPPORTED_LIFE_SCHEMAS = frozenset(("connected-life-1.0", "connected-life-1.1"))
WORK_PROMPT_VERSION = "life-tethered-work-1.0"
WORK_TETHER_SYSTEM = """Beskriv den redan etablerade personens arbete på saklig svenska.
Yrkesgruppen och uppgiftskatalogen är gränser, inte en meny av nya yrkesroller.
Behåll personens nuvarande roll, arbetsplats, bransch och inriktning såsom de
framgår av etablerat_arbete och livsunderlag. Byt inte verksamhet för att få fler
uppgifter att passa. Om underlaget är brett får du precisera förenliga detaljer;
uppfinn inte en annan specialisering eller ett annat slags arbetsgivare.

Välj 4–7 uppgifter ur katalogen som passar just det arbetet. Behåll varje uppgifts
betydelse: ett befintligt task_id får inte ges en annan arbetsuppgift i detail.
Andelarna ska summera till 100. job_title ska benämna den redan beskrivna rollen;
en bred korrekt titel går före en annan konkret titel. workplace ska behålla
angiven verksamhet och ort. Fyll bara i förenlig arbetsplatsinformation som
saknas. Hitta inte på verkliga företag. Skriv konkreta arbetsmoment utan att
tillskriva personen särskild empati, fallenhet eller moral.

Om färre än 4 kataloguppgifter går att förena med det etablerade arbetet ska du
svara med catalogue_role_mismatch enligt det alternativa schemat. Ange ett
ordagrant role_quote från current_activity eller professional_persona och de
0–3 kompatibla task_id som faktiskt finns. Behåll personen och katalogen; byt
inte yrke och tänj inte på uppgifternas betydelse för att undvika detta utfall.
Svara endast med JSON enligt något av de två schemaalternativen."""
# Keep the historical English-contract alias for archived clients and fixtures.
CLASSIFIER_RECIPE = "rich-swedish-development-0.9"
SWEDISH_WRITER_RECIPE = "rich-swedish-development-0.10"
SWEDISH_WRITER_RECIPES = {SWEDISH_WRITER_RECIPE, "rich-swedish-development-0.11", "rich-swedish-development-0.12",
                          "rich-swedish-development-0.13", "rich-swedish-development-0.14",
                          "rich-swedish-development-0.15", "rich-swedish-development-0.16",
                          "rich-swedish-development-0.17", "rich-swedish-development-0.18",
                          "rich-swedish-development-0.19", "rich-swedish-development-0.20",
                          "rich-swedish-development-0.21", "rich-swedish-development-0.22",
                          "rich-swedish-development-0.23", "rich-swedish-development-0.24",
                          "rich-swedish-development-0.25", "rich-swedish-development-0.26",
                          "rich-swedish-development-0.27", "rich-swedish-development-0.28", "rich-swedish-development-0.29", "rich-swedish-development-0.30"}
GUARDED_RECIPES = frozenset(("rich-swedish-development-0.16", "rich-swedish-development-0.17",
                             "rich-swedish-development-0.18", "rich-swedish-development-0.19",
                             "rich-swedish-development-0.20", "rich-swedish-development-0.21",
                             "rich-swedish-development-0.22", "rich-swedish-development-0.23",
                             "rich-swedish-development-0.24", "rich-swedish-development-0.25",
                             "rich-swedish-development-0.26", "rich-swedish-development-0.27", "rich-swedish-development-0.28", "rich-swedish-development-0.29", "rich-swedish-development-0.30"))
COMPACT_REQUEST_RECIPE = "rich-swedish-development-0.17"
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
COMPACT_REQUEST_RECIPES = frozenset((COMPACT_REQUEST_RECIPE, *SCOPED_RECIPES))
CLASSIFIER_RECIPES = {"rich-swedish-development-0.5", "rich-swedish-development-0.6",
                      "rich-swedish-development-0.7", "rich-swedish-development-0.8",
                      CLASSIFIER_RECIPE} | SWEDISH_WRITER_RECIPES
DEFAULT_CATALOGUE = ROOT / "data/taxonomy/task_catalogue_v3.parquet"
DEFAULT_TAXONOMY = ROOT / "data/taxonomy/ssyk4.json"
LISTS = ("skills_and_expertise_list", "hobbies_and_interests_list")
REVIEW_ADDITIONS = {"assessment_type", "model", "provisional_pass", "references_sha256", "limit"}


def digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True,
                                    separators=(",", ":")).encode()).hexdigest()


def file_hash(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def write_json(path, value):
    Path(path).write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def read_jsonl(path):
    return [json.loads(line) for line in Path(path).read_text(encoding="utf-8").splitlines() if line.strip()]


def unique_by_id(rows, key="id", label="records"):
    ids = [r.get(key) for r in rows]
    if not rows or any(not isinstance(i, str) or not re.fullmatch(r"[A-Za-z0-9_-]+", i) for i in ids):
        raise ValueError(label + ": missing or unsafe IDs")
    if len(ids) != len(set(ids)):
        raise ValueError(label + ": duplicate IDs")
    return dict(zip(ids, rows))


def parse_result(text):
    def unique_object(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError("Duplicate JSON response key: " + key)
            result[key] = value
        return result
    text = re.sub(r"^```(?:json)?\s*", "", text.strip(), flags=re.I)
    return json.loads(re.sub(r"\s*```$", "", text), object_pairs_hook=unique_object)


def _request_representation(manifest):
    """Choose the recorded request format; never rewrite an archived request."""
    if manifest.get("recipe") not in COMPACT_REQUEST_RECIPES:
        return None
    from rich_request_representation import VERSION as REPRESENTATION_VERSION
    policy = manifest.get("request_policy", {})
    if (not isinstance(policy, dict) or policy.get("version") != "rich-request-policy-0.2" or
            policy.get("json_representation") != REPRESENTATION_VERSION or
            "src/rich_request_representation.py" not in manifest.get("source_code_hashes", {})):
        raise ValueError("Recipe " + manifest["recipe"] + " lacks its frozen request representation policy")
    return REPRESENTATION_VERSION


def _life_normalization_policy(manifest):
    from rich_birth_chronology import VERSION, VALIDATION_POLICY
    contract = manifest.get("generation_contract", {})
    if "birth_chronology" in contract:
        if (manifest["recipe"] != RELIGIOUS_PRACTICE_RECIPE or
                contract["birth_chronology"] != VERSION or contract.get("life_validation") != VALIDATION_POLICY):
            raise ValueError("Unsupported birth chronology generation_contract")
        return VALIDATION_POLICY
    if contract.get("life_validation") == VALIDATION_POLICY:
        raise ValueError("Birth chronology missing from generation_contract")
    return ("context-references-timeline-origin-repair-0.4" if manifest["recipe"] in ORIGIN_REPAIR_RECIPES
            else "context-references-timeline-origin-0.3")


def _normalize_life_result(value, payload, policy):
    from rich_birth_chronology import VALIDATION_POLICY, normalize_life
    if policy == VALIDATION_POLICY:
        return normalize_life(value, payload["base"], payload["components"])
    from rich_origin_repair import repair_origin_labels
    return repair_origin_labels(value, payload["components"], base=payload["base"])


def _replay_stage_messages(folder, ident, name, final, signature, final_request, representation):
    """Reconstruct every compact request from the unchanged payload/raw drafts.

    The saved validation errors are the retry feedback, not a fresh judgement by
    today's validators. Work's semantic validation history is checked separately.
    """
    from rich_pipeline import completion_failure
    from rich_request_representation import payload_text, assistant_text
    origin_repair = (signature["recipe"] in ORIGIN_REPAIR_RECIPES and name == "life")
    attempts = final["validation_attempts"]
    if (not 1 <= len(attempts) <= signature["max_attempts"] or
            any(not isinstance(a, dict) or set(a) != ({"attempt", "errors", "normalization"}
                    if origin_repair else {"attempt", "errors"}) or
                type(a["attempt"]) is not int or not isinstance(a["errors"], list) or
                (origin_repair and not isinstance(a["normalization"], list)) or
                any(not isinstance(error, str) for error in a["errors"]) for a in attempts) or
            [a["attempt"] for a in attempts] != list(range(1, len(attempts) + 1)) or
            any(not a["errors"] for a in attempts[:-1]) or
            {p.name for p in folder.glob(name + ".attempt*.json")} !=
            {name + ".attempt%d.json" % n for n in range(1, len(attempts) + 1)}):
        raise ValueError(ident + ": invalid stage attempt inventory or validation history: " + name)
    initial = [{"role": "system", "content": signature["system"]},
               {"role": "user", "content": payload_text(signature["payload"], version=representation)}]
    messages = initial
    for summary in attempts:
        number = summary["attempt"]
        envelope = read_json(folder / (name + ".attempt%d.json" % number))
        receipt = envelope["receipt"]
        expected_request = {**final_request, "messages": messages}
        if (receipt.get("request") != expected_request or
                envelope.get("input_sha256") != final["input_sha256"] or
                envelope.get("messages_sha256") != digest(messages) or
                receipt.get("request_sha256") != hashlib.sha256(
                    json.dumps(receipt["request"], ensure_ascii=False).encode()).hexdigest() or
                completion_failure(receipt)):
            raise ValueError(ident + ": stage request replay differs at " + name + ".attempt" + str(number))
        if origin_repair:
            try:
                raw = parse_result(receipt["text"])
                _, changes = _normalize_life_result(raw, signature["payload"], signature.get("validation_policy"))
            except (ValueError, TypeError, KeyError, AttributeError):
                changes = []
            if summary["normalization"] != changes:
                raise ValueError(ident + ": origin repair history differs from raw attempt " + str(number))
        messages = initial + [{"role": "assistant", "content": assistant_text(receipt["text"], version=representation)},
                    {"role": "user", "content": "Rätta JSON-resultatet. Behåll fungerande innehåll. Fel: " +
                     json.dumps(summary["errors"], ensure_ascii=False)}]


def _stage(run, ident, name, manifest):
    """Check the saved final result against its successful request/response receipt."""
    folder = Path(run) / "stages" / ident
    final = read_json(folder / (name + ".json"))
    expected_model = manifest.get("review_model") if name.startswith(("life_audit", "independent_review")) else manifest.get("model")
    if final.get("model") != expected_model:
        raise ValueError(ident + ": stage model differs from run manifest: " + name)
    attempts = final.get("validation_attempts", [])
    if not attempts or attempts[-1].get("errors") != []:
        raise ValueError(ident + ": stage has no successful validation: " + name)
    receipt = read_json(folder / (name + ".attempt" + str(attempts[-1]["attempt"]) + ".json"))
    request = receipt["receipt"]["request"]
    parsed = parse_result(receipt["receipt"]["text"])
    if manifest["recipe"] in ORIGIN_REPAIR_RECIPES and name == "life":
        payload = json.loads(request["messages"][1]["content"])
        parsed, changes = _normalize_life_result(parsed, payload, _life_normalization_policy(manifest))
        if attempts[-1].get("normalization") != changes:
            raise ValueError(ident + ": life origin repair differs from raw receipt")
    if (receipt.get("input_sha256") != final.get("input_sha256") or
            receipt.get("messages_sha256") != digest(request["messages"]) or
            receipt["receipt"].get("request_sha256") != hashlib.sha256(
                json.dumps(request, ensure_ascii=False).encode()).hexdigest() or
            request.get("model") != final.get("model") or
            parsed != final.get("result")):
        raise ValueError(ident + ": stage receipt mismatch: " + name)
    messages = request["messages"]
    signature = {"recipe": manifest["recipe"], "model": final["model"], "system": messages[0]["content"],
                 "payload": json.loads(messages[1]["content"]), "temperature": request["temperature"],
                 "max_tokens": request["max_tokens"]}
    if manifest["recipe"] in CLASSIFIER_RECIPES:
        # Recipes from 0.5 bind the retry budget in StageRunner's signature. Earlier
        # receipts, including 0.3, predate this field and keep their exact format.
        signature["max_attempts"] = 1 if name == "believability" else (4 if name == "work" else 3)
        if name == "believability" and (request["max_tokens"] != stage_tokens(manifest["model"], "believability", 32) or request["temperature"] != 0 or
                                        len(attempts) != 1 or attempts[0].get("attempt") != 1):
            raise ValueError(ident + ": classifier must have one short validated attempt")
    if manifest.get("source_code_hashes"):
        signature["code_sha256"] = digest(manifest["source_code_hashes"])
    config = {key: request[key] for key in ("reasoning_effort", "chat_template_kwargs") if key in request}
    if config:
        signature["request_config"] = config
    transport = receipt["receipt"].get("transport_config", {})
    if transport:
        signature["transport_config"] = transport
    if "transport_config" in manifest and manifest["transport_config"] != transport:
        raise ValueError(ident + ": stage transport policy differs from run manifest: " + name)
    representation = _request_representation(manifest)
    if representation is not None:
        signature["request_representation"] = representation
    if manifest.get("recipe") in RELIABILITY_RECIPES and name in {"life", "editor"}:
        from rich_reliability import EDITOR_POLICY
        signature["validation_policy"] = EDITOR_POLICY if name == "editor" else _life_normalization_policy(manifest)
    if digest(signature) != final["input_sha256"]:
        raise ValueError(ident + ": stage signature mismatch: " + name)
    if representation is not None:
        _replay_stage_messages(folder, ident, name, final, signature, request, representation)
    if manifest["recipe"] in GUARDED_RECIPES:
        from rich_pipeline import StageRunner
        for attempt in attempts:
            number = attempt["attempt"]
            envelope = read_json(folder / f"{name}.attempt{number}.json")
            if envelope.get("input_sha256") != final["input_sha256"]:
                raise ValueError(ident + ": attempt differs from its stage signature")
            if envelope["receipt"].get("transport_config", {}) != transport:
                raise ValueError(ident + ": attempt transport policy differs from its stage")
            StageRunner.validate_saved_attempt(folder, ident, name, number, envelope, require=True)
            if "reused_from" not in envelope:
                budget = read_json(folder / f"{name}.budget{number}.json")["budget"]
                gate = manifest.get("request_policy", {}).get("context_gate")
                if gate is not None and expected_model == manifest["model"]:
                    if not isinstance(budget, dict) or any(budget.get(k) != v for k, v in gate.items()):
                        raise ValueError(ident + ": attempt context estimator differs from frozen run policy")
    return final["result"], signature["payload"]


def _revision_route(run, profile, candidates, manifest, *, row=None, reconditioning=None):
    """Validate the recorded classifier decision without classifying again."""
    ident, mode = profile["id"], manifest.get("editor")
    initial, selected = profile["initial_components"], profile["selected_components"]
    folder = Path(run) / "stages" / ident
    reliable = manifest.get("recipe") in RELIABILITY_RECIPES
    if reliable and (folder / "editor_conflict.json").exists():
        raise ValueError(ident + ": terminal editor conflict cannot be a completed persona")
    if manifest["recipe"] not in CLASSIFIER_RECIPES:
        if any(k in profile or k in candidates for k in ("believability", "editor_invoked")):
            raise ValueError(ident + ": classifier metadata requires a supported classifier recipe")
        if mode == "on":
            result, _ = _stage(run, ident, "editor", manifest)
            if result != profile["editor"]:
                raise ValueError(ident + ": editor differs from receipt")
        elif mode != "off" or initial != selected:
            raise ValueError(ident + ": invalid editor mode or edited editor-off cohort")
        return

    from rich_believability import LABELS, VERSION as CLASSIFIER_VERSION, validate_score
    from rich_pipeline import base_context, compact_components, edited_assignments

    if mode not in {"on", "off"}:
        raise ValueError(ident + ": invalid editor mode")
    if ("believability" not in profile or "believability" not in candidates or
            type(profile.get("editor_invoked")) is not bool or
            type(candidates.get("editor_invoked")) is not bool or
            candidates["believability"] != profile["believability"] or
            candidates["editor_invoked"] != profile["editor_invoked"]):
        raise ValueError(ident + ": classifier routing metadata differs from candidates")
    expected_base = base_context(profile["base"])
    editable_initial = reconditioning.editor_assignments(row) if reconditioning is not None else initial
    if reliable:
        from rich_reliability import fixed_base_conflict
        if fixed_base_conflict(profile["editor"], expected_base, editable_initial):
            raise ValueError(ident + ": terminal editor conflict cannot be a completed persona")
    if manifest["recipe"] in {"rich-swedish-development-0.5", "rich-swedish-development-0.6"}:
        # Recipe 0.7 added an explicit infant hint. Reconstruct the exact earlier
        # payload; do not discard this or any other key from the saved receipt.
        expected_base.pop("age_interpretation", None)
    expected_payload = {"base": expected_base, "components": compact_components(initial)}
    classification = profile["believability"]
    if mode == "on":
        result, payload = _stage(run, ident, "believability", manifest)
        if validate_score(result) or payload != expected_payload:
            raise ValueError(ident + ": classifier did not evaluate the exact sampled base and components")
        invoked = result["score"] == 1
        expected = {"version": CLASSIFIER_VERSION, "score": result["score"], "label_sv": LABELS[result["score"]],
                    "revision_allowed": invoked, "threshold": 1, "assessment_type": "model",
                    "model": manifest["model"], "input_scope": "base_and_sampled_components_before_editor"}
        if (not isinstance(classification, dict) or any(classification.get(k) != v for k, v in expected.items()) or
                type(classification.get("score")) is not int or type(classification.get("threshold")) is not int or
                type(classification.get("revision_allowed")) is not bool):
            raise ValueError(ident + ": classifier profile metadata differs from its receipt or threshold")
    else:
        invoked = False
        if classification is not None or list(folder.glob("believability*.json")):
            raise ValueError(ident + ": editor-off run must not invoke the classifier")
    if profile["editor_invoked"] != invoked or candidates.get("selected") != ("edited" if invoked else "original"):
        raise ValueError(ident + ": editor invocation disagrees with the classifier gate")
    if invoked:
        result, payload = _stage(run, ident, "editor", manifest)
        if reliable:
            from rich_pipeline import editor_payload, editor_system
            from rich_reliability import fixed_base_conflict
            from rich_request_representation import payload_text
            expected_editor = (reconditioning.editor_payload(row) if reconditioning is not None
                               else editor_payload(profile["base"], editable_initial))
            final = read_json(folder / "editor.json")
            for attempt in final["validation_attempts"]:
                receipt = read_json(folder / ("editor.attempt%d.json" % attempt["attempt"]))["receipt"]
                request = receipt["request"]
                if (request["messages"][0] != {"role": "system", "content": editor_system(report_fixed_conflicts=True)} or
                        request["messages"][1] != {"role": "user", "content": payload_text(expected_editor)} or
                        request.get("temperature") != 0.3 or request.get("max_tokens") != stage_tokens(manifest["model"], "editor", 6000)):
                    raise ValueError(ident + ": reliable editor differs from its exact system, full payload or budget")
                # A terminal model disagreement cannot become a schema retry,
                # even if a later response and all request hashes look valid.
                try:
                    proposal = parse_result(receipt["text"])
                    conflict = fixed_base_conflict(proposal, expected_base, editable_initial)
                except (ValueError, TypeError, KeyError):
                    if attempt == final["validation_attempts"][-1]:
                        raise ValueError(ident + ": malformed accepted editor conflict declaration")
                    continue
                if conflict:
                    raise ValueError(ident + ": terminal editor conflict cannot be accepted or retried")
            if digest(payload) != digest(expected_editor):
                raise ValueError(ident + ": reliable editor full payload differs from fixed inputs")
        expected_selected = (reconditioning.apply(row, classification, result)[0] if reconditioning is not None
                             else edited_assignments(initial, result))
        expected_editor_base = {"base": expected_base, "components": compact_components(editable_initial)}
        if (result != profile["editor"] or any(payload.get(k) != v for k, v in expected_editor_base.items()) or
                expected_selected != selected):
            raise ValueError(ident + ": gated editor differs from its sampled inputs, proposal or selected components")
    elif (initial != selected or profile["editor"].get("edits") != [] or
          profile["editor"].get("retained_unusual") != [] or list(folder.glob("editor*.json"))):
        raise ValueError(ident + ": skipped editor must leave sampled components unchanged and have no editor calls")


def _practice_library(run, manifest):
    """Load only the declared frozen library; disabled runs cannot carry it."""
    contract = manifest.get("generation_contract", {})
    enabled = isinstance(contract, dict) and "everyday_practices" in contract
    if not enabled:
        if "everyday_practices" in manifest or (Path(run) / "inputs/practice_library.json").exists():
            raise ValueError("Undeclared everyday practice inputs")
        return None
    if manifest.get("recipe") not in PRACTICES_RECIPES or "life_material" not in contract:
        raise ValueError("Everyday practices require recipe 0.19–0.22 and concrete life material")
    from rich_practices import VERSION, INTERACTIONS_VERSION, load_frozen_library
    version = contract["everyday_practices"]
    if version not in (VERSION, INTERACTIONS_VERSION):
        raise ValueError("Unsupported everyday practice contract")
    if version == INTERACTIONS_VERSION and manifest["recipe"] not in INTERACTIONS_RECIPES:
        raise ValueError("Everyday practice interactions require recipe 0.20–0.22")
    library_contract = manifest.get("everyday_practices")
    if not isinstance(library_contract, dict) or library_contract.get("version") != version:
        raise ValueError("Everyday practice library and generation versions differ")
    if "src/rich_practices.py" not in manifest.get("source_code_hashes", {}):
        raise ValueError("Everyday practices lack their frozen implementation")
    return load_frozen_library(run, library_contract)


def _relationship_context(profile, folder, manifest, life_payload):
    """Reconstruct source-owned axes; never rewrite the saved life response."""
    contract = manifest.get("generation_contract", {})
    enabled = isinstance(contract, dict) and "relationship_context" in contract
    sidecar = Path(folder) / "relationship_context.json"
    if not enabled:
        if ("relationship_context" in profile or sidecar.exists() or
                "relationship_context" in life_payload or
                "relationship_interpretation" in profile.get("life_record", {})):
            raise ValueError(profile["id"] + ": undeclared relationship context or interpretation")
        return None
    from rich_relationships import VERSION, build_context, prompt_context, validate_interpretation
    if manifest.get("recipe") not in RELATIONSHIPS_RECIPES or contract["relationship_context"] != VERSION:
        raise ValueError(profile["id"] + ": unsupported relationship context contract")
    if "src/rich_relationships.py" not in manifest.get("source_code_hashes", {}):
        raise ValueError(profile["id"] + ": relationship context lacks its frozen implementation")
    context = build_context(profile["base"], profile["selected_components"])
    if (digest(profile.get("relationship_context")) != digest(context) or
            digest(read_json(sidecar)) != digest(context)):
        raise ValueError(profile["id"] + ": relationship context differs from source assignments")
    if context["applicable"]:
        if digest(life_payload.get("relationship_context")) != digest(prompt_context(context)):
            raise ValueError(profile["id"] + ": life relationship context differs from source assignments")
    elif "relationship_context" in life_payload:
        raise ValueError(profile["id"] + ": inactive relationship context leaked into life input")
    errors = validate_interpretation(profile["life_record"], context, require_schema=True)
    if errors:
        raise ValueError(profile["id"] + ": invalid relationship interpretation: " + "; ".join(errors))
    return context


def _swedish_generation_lineage(profile, folder, manifest, life_payload, prose_payload):
    """Verify known Swedish contracts and inputs without drawing selections again.

    This establishes receipt lineage, not semantic adequacy of a projection,
    coverage of the final prose, or acceptance of a synthetic population.
    """
    from rich_salience import SUPPORTED_PLAN_VERSIONS, prompt_selection

    ident = profile["id"]
    contract = manifest.get("generation_contract")
    legacy_keys = {"life_schema", "context", "narrative_selection", "writer_interface"}
    from rich_pipeline import generation_contract, writer_contract
    guide = isinstance(contract, dict) and "writer_style" in contract
    work_mode = isinstance(contract, dict) and "work" in contract
    material_mode = isinstance(contract, dict) and "life_material" in contract
    practice_mode = isinstance(contract, dict) and "everyday_practices" in contract
    relationship_mode = isinstance(contract, dict) and "relationship_context" in contract
    birth_mode = isinstance(contract, dict) and "birth_chronology" in contract
    state_mode = isinstance(contract, dict) and "personality_joint_state" in contract
    migration_mode = isinstance(contract, dict) and "regional_migration" in contract
    reconditioning_mode = isinstance(contract, dict) and "history_reconditioning" in contract
    reliable = manifest.get("recipe") in RELIABILITY_RECIPES
    integrated = work_mode or material_mode
    explicit_timeline = manifest.get("recipe") in SCOPED_RECIPES
    scope_clarifications = integrated and explicit_timeline
    brief = manifest.get("writer_brief", "full")
    if brief not in {"full", "canonical", "adjacent", "budget-canonical"} or profile.get("writer_brief", "full") != brief:
        raise ValueError(ident + ": writer brief mode differs across manifest and profile")
    canonical = brief == "canonical"
    budget_canonical = brief == "budget-canonical"
    adjacent = brief == "adjacent"
    if canonical and (manifest.get("recipe") not in {"rich-swedish-development-0.14", "rich-swedish-development-0.15", "rich-swedish-development-0.16", *COMPACT_REQUEST_RECIPES} or not guide):
        raise ValueError(ident + ": canonical writer brief requires its explicit 0.14–0.22 guide recipe")
    if adjacent and (manifest.get("recipe") not in {"rich-swedish-development-0.15", "rich-swedish-development-0.16", *COMPACT_REQUEST_RECIPES} or not guide):
        raise ValueError(ident + ": adjacent writer brief requires its explicit 0.15–0.22 guide recipe")
    if relationship_mode and (not guide or brief not in ("full", "budget-canonical")):
        raise ValueError(ident + ": relationship context requires the full Swedish guide writer")
    context_references = manifest.get("recipe") in {"rich-swedish-development-0.13", "rich-swedish-development-0.14",
                                                   "rich-swedish-development-0.15", "rich-swedish-development-0.16", *COMPACT_REQUEST_RECIPES}
    timeline_shape = manifest.get("recipe") in COMPACT_REQUEST_RECIPES
    if integrated and manifest.get("recipe") not in {"rich-swedish-development-0.12", "rich-swedish-development-0.13",
                                                     "rich-swedish-development-0.14", "rich-swedish-development-0.15", "rich-swedish-development-0.16", *COMPACT_REQUEST_RECIPES}:
        raise ValueError(ident + ": integrated work/material requires its explicit 0.12–0.22 recipe")
    allowed_keys = legacy_keys | ({"writer_style", "writer_contract"} if guide else set())
    allowed_keys |= {"work"} if work_mode else set()
    allowed_keys |= {"life_material", "entrypoint"} if material_mode else set()
    allowed_keys |= {"life_validation"} if context_references else set()
    allowed_keys |= {"life_prompt"} if explicit_timeline else set()
    allowed_keys |= {"everyday_practices"} if practice_mode and manifest.get("recipe") in PRACTICES_RECIPES else set()
    allowed_keys |= {"relationship_context"} if relationship_mode and manifest.get("recipe") in RELATIONSHIPS_RECIPES else set()
    allowed_keys |= {"life_references", "editor_policy"} if reliable else set()
    allowed_keys |= {"origin_repair"} if manifest.get("recipe") in ORIGIN_REPAIR_RECIPES else set()
    allowed_keys |= {"personality_model", "temperament"} if manifest.get("recipe") in PERSONALITY_RECIPES else set()
    allowed_keys |= {"aspect_model"} if manifest.get("recipe") in ASPECT_RECIPES else set()
    allowed_keys |= {"personality_joint", "personality_target"} if manifest.get("recipe") in JOINT_PERSONALITY_RECIPES else set()
    allowed_keys |= {"personality_history"} if manifest.get("recipe") in HISTORY_PERSONALITY_RECIPES else set()
    allowed_keys |= {"personality_joint_state"} if state_mode and manifest.get("recipe") in HISTORY_PERSONALITY_RECIPES else set()
    allowed_keys |= {"history_reconditioning"} if reconditioning_mode and state_mode and manifest.get("recipe") in HISTORY_PERSONALITY_RECIPES else set()
    allowed_keys |= {"religious_practice"} if manifest.get("recipe") == RELIGIOUS_PRACTICE_RECIPE else set()
    allowed_keys |= {"regional_migration"} if migration_mode and manifest.get("recipe") == RELIGIOUS_PRACTICE_RECIPE else set()
    allowed_keys |= {"birth_chronology"} if birth_mode and manifest.get("recipe") == RELIGIOUS_PRACTICE_RECIPE else set()
    allowed_keys |= {"dependent_names"} if manifest.get("name_model") == "dependent" else set()
    allowed_keys |= {"evidence_names"} if manifest.get("name_model") == "evidence" else set()
    allowed_keys |= {"name_family_birthplaces"} if manifest.get("name_model") == "family-birthplaces" else set()
    if (not isinstance(contract, dict) or
            set(contract) != allowed_keys or
            any(not isinstance(contract[key], str) or not contract[key] for key in legacy_keys) or
            contract["life_schema"] not in SUPPORTED_LIFE_SCHEMAS or
            contract["writer_interface"] != WRITER_INTERFACE_VERSION):
        raise ValueError(ident + ": unsupported or missing generation_contract")
    if reliable and "src/rich_reliability.py" not in manifest.get("source_code_hashes", {}):
        raise ValueError(ident + ": reliability policy lacks its frozen implementation")
    if (manifest.get("recipe") in ORIGIN_REPAIR_RECIPES and
            "src/rich_origin_repair.py" not in manifest.get("source_code_hashes", {})):
        raise ValueError(ident + ": origin repair lacks its frozen implementation")
    if birth_mode and "src/rich_birth_chronology.py" not in manifest.get("source_code_hashes", {}):
        raise ValueError(ident + ": birth chronology lacks its frozen implementation")
    if budget_canonical and (not guide or not {"src/rich_writer_budget.py", "src/rich_writer_brief.py",
            "src/rich_request_budget.py"} <= set(manifest.get("source_code_hashes", {}))):
        raise ValueError(ident + ": budget writer lacks its frozen implementation")
    if not budget_canonical and (folder / "writer_budget_selection.json").exists():
        raise ValueError(ident + ": undeclared writer budget selection")
    if manifest.get("recipe") in PERSONALITY_RECIPES:
        from rich_personality import MODEL_SHA256, VERSION as PERSONALITY_VERSION
        if manifest.get("recipe") in ASPECT_RECIPES:
            from rich_personality_aspects import MODEL_SHA256 as ASPECT_SHA, VERSION as ASPECT_VERSION
            from rich_temperament_aspects import VERSION as TEMPERAMENT_VERSION
            aspect_ok = (contract.get("aspect_model") == ASPECT_VERSION and
                         manifest.get("source_input_hashes", {}).get(
                             "research/rich_personas/personality/swiss_bfas_aspect_model.json") == ASPECT_SHA and
                         {"src/rich_personality_aspects.py", "src/rich_temperament_aspects.py"} <=
                         set(manifest.get("source_code_hashes", {})))
        else:
            from rich_temperament import VERSION as TEMPERAMENT_VERSION
            aspect_ok = True
        if (contract.get("personality_model") != PERSONALITY_VERSION or
                contract.get("temperament") != TEMPERAMENT_VERSION or
                not aspect_ok or
                manifest.get("source_input_hashes", {}).get(
                    "research/rich_personas/personality/piaac_big_five_moments.json") != MODEL_SHA256 or
                not {"src/rich_personality.py", "src/rich_temperament.py"} <=
                    set(manifest.get("source_code_hashes", {}))):
            raise ValueError(ident + ": personality model lacks frozen evidence or implementation")
        if manifest.get("recipe") in ASPECT_RECIPES:
            from rich_temperament_aspects import SYSTEM as TEMPERAMENT_SYSTEM, MAX_TOKENS as TEMPERAMENT_TOKENS
            from rich_temperament_aspects import TEMPERATURE as TEMPERAMENT_TEMPERATURE
            from rich_temperament_aspects import payload as temperament_payload, validate as validate_temperament
            personality_id = "personality_bfas_aspects"
        else:
            from rich_temperament import SYSTEM as TEMPERAMENT_SYSTEM, MAX_TOKENS as TEMPERAMENT_TOKENS
            from rich_temperament import TEMPERATURE as TEMPERAMENT_TEMPERATURE
            from rich_temperament import payload as temperament_payload, validate as validate_temperament
            personality_id = "personality_big_five"
        personality = next((a for a in profile["selected_components"] if a["id"] == personality_id), None)
        if manifest.get("recipe") in ASPECT_RECIPES:
            broad = next((a for a in profile["selected_components"] if a["id"] == "personality_big_five"), None)
            if (broad is None) != (personality is None):
                raise ValueError(ident + ": broad and aspect assignments must occur together")
        if personality is None:
            if (profile.get("temperament_tolkning") is not None or
                    "temperament_tolkning" in life_payload or (folder / "temperament.json").exists()):
                raise ValueError(ident + ": minor/unscored persona has adult temperament stage")
        else:
            result, payload = _stage(folder.parent.parent, ident, "temperament", manifest)
            final = read_json(folder / "temperament.json")
            attempt = final["validation_attempts"][-1]["attempt"]
            request = read_json(folder / ("temperament.attempt" + str(attempt) + ".json"))["receipt"]["request"]
            if (payload != temperament_payload(personality["value"]) or
                    validate_temperament(result) or profile.get("temperament_tolkning") != result or
                    life_payload.get("temperament_tolkning") != result["skiss"] or
                    request["messages"][0]["content"] != TEMPERAMENT_SYSTEM or
                    request["max_tokens"] != stage_tokens(manifest["model"], "temperament", TEMPERAMENT_TOKENS) or
                    request["temperature"] != TEMPERAMENT_TEMPERATURE):
                raise ValueError(ident + ": scores-only temperament sketch differs from its receipt or life input")
    elif "temperament_tolkning" in profile or "temperament_tolkning" in life_payload or (folder / "temperament.json").exists():
        raise ValueError(ident + ": undeclared temperament stage")
    style = contract["writer_style"] if guide else "legacy"
    from rich_practices import INTERACTIONS_VERSION
    practice_interactions = practice_mode and contract["everyday_practices"] == INTERACTIONS_VERSION
    if guide or integrated or context_references:
        expected_generation = generation_contract(style, work_before_life=work_mode, editorial_material=material_mode,
                                                  writer_brief=brief, recipe=manifest.get("recipe"),
                                                  everyday_practices=practice_mode,
                                                  practice_interactions=practice_interactions,
                                                  relationship_context=relationship_mode,
                                                  birth_chronology=birth_mode,
                                                  persist_joint_state=state_mode,
                                                  recondition_history=reconditioning_mode,
                                                  migration_scenario=manifest.get("migration_scenario"),
                                                  name_model=manifest.get("name_model", "independent"))
        if not context_references:
            expected_generation.pop("life_validation", None)
        elif not reliable:
            expected_generation["life_validation"] = ("context-references-timeline-0.2" if timeline_shape
                                                       else "context-references-0.1")
        expected_generation["narrative_selection"] = contract["narrative_selection"]
        if not context_references:
            expected_generation["life_schema"] = contract["life_schema"]
        if (contract != expected_generation or profile.get("generation_contract") != contract or
                contract["narrative_selection"] not in SUPPORTED_PLAN_VERSIONS):
            raise ValueError(ident + ": unsupported or changed writer contract / generation_contract")
    relationship_axes = _relationship_context(profile, folder, manifest, life_payload)
    if context_references:
        from rich_pipeline import validate_life
        errors = validate_life(profile["life_record"], {"id": ident, "base": profile["base"]},
                    profile["selected_components"], schema_version=contract["life_schema"],
                    context_references=True, established_work=profile.get("established_work") if work_mode else None,
                    require_timeline_shape=timeline_shape, require_source_origins=reliable)
        if errors:
            raise ValueError(ident + ": invalid declared life-reference contract: " + "; ".join(errors))
    if guide:
        known = writer_contract(style, integrated=integrated, brief=brief)
        # Read an explicitly supported archived selection without applying the
        # current selector policy. All other generation-contract fields stay exact.
        expected_generation["narrative_selection"] = contract["narrative_selection"]
        expected_generation["life_schema"] = contract["life_schema"]
        expected_payload_version = ("budget-canonical-writer-0.1" if budget_canonical else
                                    "canonical-writer-brief-1.0" if canonical else
                                    "adjacent-statistical-writer-0.1" if adjacent else
                                    "role-separated-writer-1.1" if integrated else "role-separated-writer-1.0")
        if (known.get("payload_version") != expected_payload_version or
                contract["narrative_selection"] not in SUPPORTED_PLAN_VERSIONS or
                contract != expected_generation or
                profile.get("generation_contract") != contract or
                any(record.get("writer_style") != style or record.get("writer_contract") != known
                    for record in (manifest, profile)) or
                read_json(folder / "writer_contract.json") != known):
            raise ValueError(ident + ": role-separated writer contract differs across run, profile or sidecar")
        final = read_json(folder / "prose.json")
        attempt = final["validation_attempts"][-1]["attempt"]
        writer_receipt = read_json(folder / ("prose.attempt" + str(attempt) + ".json"))["receipt"]
        request = writer_receipt["request"]
        # _stage has already authenticated these request bytes against the stage.
        # The known contract additionally binds the prompt and inference budget;
        # a self-consistent receipt for a different writer is not this recipe.
        if (hashlib.sha256(request["messages"][0]["content"].encode()).hexdigest() != known["prompt_sha256"] or
                request.get("temperature") != known["temperature"] or
                request.get("max_tokens") != stage_tokens(manifest["model"], "prose", known["max_tokens"])):
            raise ValueError(ident + ": role-separated writer request differs from its known prompt or budget")
    elif any(record.get("writer_style", "legacy") != "legacy" for record in (manifest, profile)):
        raise ValueError(ident + ": nonlegacy writer requires its explicit generation_contract")
    if integrated or explicit_timeline:
        from rich_pipeline import life_system
        for stage, system, budget, temperature in (
                ("life", life_system(work_before_life=work_mode, editorial_material=material_mode,
                                     explicit_timeline=explicit_timeline, relationship_context=relationship_axes,
                                     reliable_references=reliable,
                                     personality="aspects" if manifest.get("recipe") in ASPECT_RECIPES else
                                                 manifest.get("recipe") == PERSONALITY_RECIPE),
                 8192 if material_mode else 7500, 0.7),):
            final = read_json(folder / (stage + ".json"))
            attempt = final["validation_attempts"][-1]["attempt"]
            request = read_json(folder / (stage + ".attempt" + str(attempt) + ".json"))["receipt"]["request"]
            if (request["messages"][0]["content"] != system or request.get("max_tokens") != stage_tokens(manifest["model"], stage, budget) or
                    request.get("temperature") != temperature):
                raise ValueError(ident + ": integrated life prompt or budget differs from its known method")
        if integrated and not guide:
            known = writer_contract("legacy", integrated=True)
            if (any(record.get("writer_contract") != known for record in (manifest, profile)) or
                    read_json(folder / "writer_contract.json") != known):
                raise ValueError(ident + ": integrated legacy writer contract differs")
            final = read_json(folder / "prose.json")
            attempt = final["validation_attempts"][-1]["attempt"]
            request = read_json(folder / ("prose.attempt" + str(attempt) + ".json"))["receipt"]["request"]
            if (hashlib.sha256(request["messages"][0]["content"].encode()).hexdigest() != known["prompt_sha256"] or
                    request.get("temperature") != known["temperature"] or request.get("max_tokens") != stage_tokens(manifest["model"], "prose", known["max_tokens"])):
                raise ValueError(ident + ": integrated legacy writer request differs from its contract")
    entrypoint = None
    if material_mode:
        from rich_material import choose_entrypoint, material_contract
        entrypoint = choose_entrypoint(profile["life_record"], ident, manifest["narrative_seed"])
        if (profile.get("entrypoint_plan") != entrypoint or
                read_json(folder / "narrative_entrypoint.json") != entrypoint or
                life_payload.get("material_contract") != material_contract()):
            raise ValueError(ident + ": concrete material or entrypoint lineage differs")
    elif ("entrypoint_plan" in profile or (folder / "narrative_entrypoint.json").exists() or
          "material_contract" in life_payload):
        raise ValueError(ident + ": undeclared editorial material")
    library = _practice_library(folder.parent.parent, manifest)
    if practice_mode:
        from rich_practices import choose_practices, prompt_practices
        plan = choose_practices(profile["base"], profile["selected_components"], ident,
                                manifest["narrative_seed"], library, interactions=practice_interactions)
        if (digest(profile.get("practice_selection")) != digest(plan) or
                digest(read_json(folder / "practice_selection.json")) != digest(plan) or
                digest(life_payload.get("everyday_practices")) != digest(prompt_practices(plan))):
            raise ValueError(ident + ": everyday practice selection or life input differs from frozen inputs")
    elif ("practice_selection" in profile or (folder / "practice_selection.json").exists() or
          "everyday_practices" in life_payload):
        raise ValueError(ident + ": undeclared everyday practice selection or life input")
    if (profile.get("life_schema_version") != contract["life_schema"] or
            life_payload.get("life_schema_version") != contract["life_schema"] or
            profile.get("context_version") != contract["context"] or
            profile.get("writer_interface_version") != contract["writer_interface"] or
            prose_payload.get("writer_interface_version") != contract["writer_interface"]):
        raise ValueError(ident + ": generation contract versions differ across profile and requests")
    if contract["life_schema"] == "connected-life-1.1":
        from rich_family import validate_family
        family_errors = validate_family(profile["life_record"], profile["base"], profile["selected_components"],
                                        require_schema=True)
        if family_errors:
            raise ValueError(ident + ": invalid schema1.1 family accounting: " + "; ".join(family_errors))
    plans = profile.get("narrative_selection")
    if not isinstance(plans, dict) or set(plans) != {"anchors", "passages"}:
        raise ValueError(ident + ": missing narrative selection records")
    for kind, payload in (("anchors", life_payload), ("passages", prose_payload)):
        plan = read_json(folder / ("narrative_" + kind + ".json"))
        if (not isinstance(plan, dict) or plans[kind] != plan or
                plan.get("version") != contract["narrative_selection"] or plan.get("kind") != kind or
                plan.get("person_id") != ident or "narrative_seed" not in manifest or
                plan.get("variant_seed") != manifest["narrative_seed"]):
            raise ValueError(ident + ": narrative selection sidecar or version differs: " + kind)
        candidates = plan.get("candidates")
        if (not isinstance(candidates, list) or any(not isinstance(c, dict) for c in candidates) or
                plan.get("selected") != [c for c in candidates if c.get("selected") is True]):
            raise ValueError(ident + ": narrative selection is inconsistent with its archived candidates: " + kind)
        # Guide writers receive anchor priorities and all eligible detail drafts.
        # The complete role projection is compared below, using these saved plans.
        if (kind == "anchors" or not guide) and payload.get("narrative_priorities") != prompt_selection(plan):
            raise ValueError(ident + ": narrative priorities differ from archived selection: " + kind)
    if (plans["passages"].get("anchor_plan_sha256") != digest(plans["anchors"]) or
            plans["passages"].get("anchors_rerolled") is not False):
        raise ValueError(ident + ": passage selection lost its archived anchor-plan lineage")
    if guide:
        from rich_pipeline import base_context
        from rich_styleguide import build_payload
        expected = build_payload(profile["base"], profile["selected_components"], profile["life_record"],
                                 plans["anchors"], plans["passages"], precise=integrated,
                                 scope_clarifications=scope_clarifications,
                                 established_work=profile.get("established_work") if work_mode else None,
                                 entrypoint=entrypoint, relationship_context=relationship_axes)
        if canonical:
            from rich_writer_brief import build_brief
            expected = build_brief(expected)
        elif adjacent:
            from rich_statistical_brief import build_brief
            expected = build_brief(expected)
        elif budget_canonical:
            from types import SimpleNamespace
            from rich_writer_budget import choose
            writer_request = writer_receipt["request"]
            client = SimpleNamespace(model=manifest["model"], url=writer_receipt["endpoint"],
                reasoning_effort=writer_request.get("reasoning_effort"),
                enable_thinking=writer_request.get("chat_template_kwargs", {}).get("enable_thinking"))
            expected, selection = choose(client, writer_request["messages"][0]["content"], expected,
                                         temperature=writer_request["temperature"], max_tokens=writer_request["max_tokens"])
            if read_json(folder / "writer_budget_selection.json") != selection:
                raise ValueError(ident + ": writer budget selection differs from reconstructed request")
        # Adjacent frames are a lossless JSON presentation. Python equality
        # treats false/0 and 1/1.0 alike, which is insufficient for opaque source
        # values and metadata. Keep archived modes' existing comparison intact.
        payload_differs = (digest(prose_payload) != digest(expected)
                           if adjacent or relationship_mode or budget_canonical else prose_payload != expected)
        if payload_differs:
            raise ValueError(ident + ": role-separated prose differs from fixed facts, drafts, priorities or statistical constraints")
        if canonical or (budget_canonical and selection["selected"] == "canonical"):
            from rich_writer_brief import expand_statistics
            constraints = expand_statistics(prose_payload)
        elif adjacent:
            from rich_statistical_brief import expand_statistics
            constraints = expand_statistics(prose_payload)
        else:
            constraints = dict(prose_payload["statistiska_ramar"])
        content, silent = constraints.pop("innehall"), constraints.pop("endast_kontroll")
        constraints["items"] = content + silent
        original = life_payload.get("components")
        original_items = original.get("items") if isinstance(original, dict) else None
        if not isinstance(original_items, list) or any(not isinstance(item, dict) for item in original_items):
            raise ValueError(ident + ": malformed life projected component items")
        original_by_id = unique_by_id(original_items, label=ident + " life projected components")
        writer_by_id = unique_by_id(constraints["items"], label=ident + " writer projected components")
        # Role partitioning changes list order only. Every complete projected
        # item and every projection-level rule must be identical to the life input.
        if (life_payload.get("base") != base_context(profile["base"], precise=integrated) or not isinstance(original, dict) or
                {k: v for k, v in original.items() if k != "items"} !=
                {k: v for k, v in constraints.items() if k != "items"} or
                original_by_id != writer_by_id):
            raise ValueError(ident + ": life and role-separated prose used different factual inputs")
        projection = constraints
    else:
        if (life_payload.get("base") != prose_payload.get("base") or
                life_payload.get("components") != prose_payload.get("components")):
            raise ValueError(ident + ": life and prose used different factual inputs")
        projection = prose_payload.get("components")
    if not isinstance(projection, dict) or projection.get("version") != contract["context"]:
        raise ValueError(ident + ": projected context version differs from manifest")
    if integrated:
        from rich_context import project_components
        from rich_pipeline import base_context
        expected_projection = project_components(profile["selected_components"],
            profile["base"]["grounded_dossier"]["population_reference_year"], precise=True,
            scope_clarifications=scope_clarifications)
        # Guide partitioning deliberately reorders the items.
        if (life_payload.get("base") != base_context(profile["base"], precise=True) or
                life_payload.get("components") != expected_projection):
            raise ValueError(ident + ": integrated context differs from its exact measurement projection")
        if not guide and entrypoint is not None:
            from rich_material import prompt_entrypoint
            if prose_payload.get("redaktionell_ingang") != prompt_entrypoint(entrypoint):
                raise ValueError(ident + ": legacy writer entrypoint differs from its saved plan")
    items = projection.get("items")
    if not isinstance(items, list) or any(not isinstance(item, dict) for item in items):
        raise ValueError(ident + ": malformed projected component items")
    projected = unique_by_id(items, label=ident + " projected components")
    selected = {item["id"]: item for item in profile["selected_components"]}
    if set(projected) != set(selected):
        raise ValueError(ident + ": projected context omitted or added selected components")
    reference_year = profile["base"]["grounded_dossier"]["population_reference_year"]
    if projection.get("persona_reference_year") != reference_year:
        raise ValueError(ident + ": projected context changed population reference year")
    for key, original in selected.items():
        item = projected[key]
        preserved = ("id", "value", "origin", "unit", "reference_period")
        temporal = ("reference_year", "source_reference_periods", "event_age_window")
        if (any(field not in item or field not in original or item[field] != original[field] for field in preserved) or
                any(original.get(field) is not None and item.get(field) != original[field] for field in temporal)):
            raise ValueError(ident + ": projected context changed a fact or measurement scope: " + key)
        if item.get("projection") == "full_assignment_fallback" and any(
                field not in item or item[field] != value for field, value in original.items()):
            raise ValueError(ident + ": full-assignment fallback lost source fields: " + key)
    if guide:
        # Canonical verification view only: archived requests are never rewritten.
        # All editable drafts and fixed non-detail life fields were checked above.
        return {"base": prose_payload["givna_forhallanden"]["base"],
                "components": projection, "life_record": profile["life_record"]}
    return prose_payload


def _prelife_work_lineage(profile, folder, manifest, assets, life_payload, prose_payload):
    """Verify all work attempts and the same immutable commitment at both writers."""
    from rich_context import project_components
    from rich_pipeline import base_context, parse_json, completion_failure
    from rich_request_representation import payload_text, assistant_text
    representation = _request_representation(manifest)
    ident = profile["id"]
    required_code = {"src/rich_work.py", "src/prose_generate.py", "src/rich_pipeline.py", "src/rich_context.py"}
    if not required_code <= set(manifest.get("source_code_hashes", {})):
        raise ValueError(ident + ": pre-life work lacks its frozen implementation")
    factual = {"base": base_context(profile["base"], precise=True),
               "components": project_components(profile["selected_components"],
                    profile["base"]["grounded_dossier"]["population_reference_year"], precise=True,
                    scope_clarifications=manifest.get("recipe") in SCOPED_RECIPES)}
    row, selected = {"id": ident, "base": profile["base"]}, profile["selected_components"]
    raw = None
    if prelife_work._preflight(row, assets)[0] == "ready":
        raw, payload = _stage(folder.parent.parent, ident, "work", manifest)
        expected = prelife_work.request_payload(row, selected, assets, factual)
        if payload != expected:
            raise ValueError(ident + ": work used different fixed facts or original task catalogue")
        final = read_json(folder / "work.json")
        attempts = final["validation_attempts"]
        if (not 1 <= len(attempts) <= prelife_work.MAX_ATTEMPTS or
                [a.get("attempt") for a in attempts] != list(range(1, len(attempts) + 1)) or
                {p.name for p in folder.glob("work.attempt*.json")} !=
                {"work.attempt%d.json" % n for n in range(1, len(attempts) + 1)}):
            raise ValueError(ident + ": work attempt inventory or retry budget differs")
        initial = [{"role": "system", "content": prelife_work.SYSTEM},
                   {"role": "user", "content": payload_text(expected, version=representation)}]
        messages = initial
        for n, summary in enumerate(attempts, 1):
            envelope = read_json(folder / ("work.attempt%d.json" % n))
            receipt, request = envelope["receipt"], envelope["receipt"]["request"]
            if (envelope.get("input_sha256") != final["input_sha256"] or
                    envelope.get("messages_sha256") != digest(messages) or request.get("messages") != messages or
                    request.get("model") != manifest["model"] or
                    request.get("temperature") != prelife_work.TEMPERATURE or
                    request.get("max_tokens") != stage_tokens(manifest["model"], "work", prelife_work.MAX_TOKENS) or
                    receipt.get("request_sha256") != hashlib.sha256(json.dumps(request, ensure_ascii=False).encode()).hexdigest() or
                    completion_failure(receipt)):
                raise ValueError(ident + ": work attempt lost its known request or receipt: " + str(n))
            try:
                value = parse_json(receipt["text"])
                errors = prelife_work.validate_result(value, row, selected, assets, factual)
            except (ValueError, TypeError, KeyError, AttributeError, IndexError) as error:
                errors = [str(error)]
            if summary != {"attempt": n, "errors": errors} or (not errors) != (n == len(attempts)):
                raise ValueError(ident + ": work validation history differs from raw responses")
            messages = initial + [{"role": "assistant", "content": assistant_text(receipt["text"], version=representation)},
                        {"role": "user", "content": "Rätta JSON-resultatet. Behåll fungerande innehåll. Fel: " +
                         json.dumps(errors, ensure_ascii=False)}]
    elif (folder / "work.json").exists() or list(folder.glob("work.attempt*.json")):
        raise ValueError(ident + ": work inference exists for an ineligible catalogue lookup")
    record = prelife_work.canonical_record(row, selected, assets, factual, raw)
    if profile.get("work_record") != record or read_json(folder / "work_record.json") != record:
        raise ValueError(ident + ": canonical work record differs from fixed inputs and raw response")
    context = prelife_work.work_context(record, assets)
    writer_context = (prose_payload.get("givna_forhallanden", {}).get("etablerat_arbete")
                      if "givna_forhallanden" in prose_payload else prose_payload.get("established_work"))
    if profile.get("established_work") != context or life_payload.get("established_work") != context or writer_context != context:
        raise ValueError(ident + ": life or writer lost the identical established work context")


def load_run(run):
    """Require every sampled person, regardless of export acceptance mode."""
    run = Path(run)
    manifest, sampled, registry = (read_json(run / f) for f in ("manifest.json", "sampled.json", "registry.json"))
    if manifest.get("recipe") in GUARDED_RECIPES:
        from rich_run_inputs import validate_request_inputs, validate_source_inputs
        validate_request_inputs(run, manifest)
        validate_source_inputs(run, manifest, registry)
    profiles = read_jsonl(run / "profiles.jsonl")
    samples = unique_by_id(sampled, label="sampled cohort")
    people = unique_by_id(profiles, label="rich profiles")
    if set(samples) != set(people) or manifest.get("n") != len(samples):
        raise ValueError("Export requires the complete sampled cohort: missing or foreign profiles")
    if manifest.get("sample_sha256") != digest(sampled) or manifest.get("registry_sha256") != digest(registry):
        raise ValueError("Run sample or registry hash mismatch")
    issues = []
    work_mode = isinstance(manifest.get("generation_contract"), dict) and "work" in manifest["generation_contract"]
    work_assets = prelife_work.load_frozen_assets(run, manifest.get("prelife_work")) if work_mode else None
    if not work_mode and ("prelife_work" in manifest or (run / "prelife_work_inputs").exists()):
        raise ValueError("Undeclared pre-life work inputs")
    _practice_library(run, manifest)
    if manifest.get("reuse_run") or manifest.get("fresh_inference") is False:
        issues.append("Development request replay is not a fresh evaluation cohort")
    if "development_selection" in manifest:
        issues.append("targeted-development-selection: selected cases are not a population or validation cohort")
    code = manifest.get("source_code_hashes")
    if not code:
        issues.append("Run predates frozen code snapshots")
    else:
        for name, expected in code.items():
            source = (run / "code_snapshot" / name).resolve()
            if not source.is_relative_to((run / "code_snapshot").resolve()) or file_hash(source) != expected:
                raise ValueError("Frozen source hash mismatch: " + name)
    if (run / "profiles").exists():
        saved = {p.stem: p for p in (run / "profiles").glob("*.json")}
        if set(saved) != set(people) or any(read_json(saved[i]) != people[i] for i in people):
            raise ValueError("Individual profile files differ from the complete JSONL cohort")
    failures = read_json(run / "failures.json") if (run / "failures.json").exists() else None
    if failures is None:
        issues.append("Missing final failure ledger")
    elif not isinstance(failures, list) or any(f.get("id") not in samples for f in failures):
        raise ValueError("Invalid failure ledger")
    elif failures:
        issues.append("Run retains failed stages: " + ", ".join(f["id"] for f in failures))
    joint_sampler = joint_aspects = None
    attendance_model = None
    if manifest.get("recipe") == RELIGIOUS_PRACTICE_RECIPE:
        from rich_religious_practice import AttendanceModel
        attendance_model = AttendanceModel(run / "source_inputs")
        if registry.get("religious_practice_module") != attendance_model.metadata():
            raise ValueError("Religious attendance source policy differs from the frozen registry")
    if manifest.get("recipe") in JOINT_PERSONALITY_RECIPES:
        if manifest.get("recipe") in HISTORY_PERSONALITY_RECIPES:
            from rich_personality_history_integration import reconstruct
        else:
            from rich_personality_integration import reconstruct
        joint_sampler, joint_aspects = reconstruct(run, manifest, registry)
    from rich_personality_state_integration import reconstruct as reconstruct_state, validate_row as validate_state_row
    state_api = reconstruct_state(manifest, registry, joint_sampler, joint_aspects)
    from rich_recondition_integration import reconstruct as reconstruct_reconditioning, KEY as RECONDITION_KEY
    reconditioning = reconstruct_reconditioning(run, manifest, registry, joint_sampler, joint_aspects)
    from rich_migration_integration import reconstruct as reconstruct_migration, validate_row as validate_migration_row
    migration_households = reconstruct_migration(run, manifest, registry)
    from rich_name_dependencies import reconstruct as reconstruct_names, validate_row as validate_names_row
    naming_model = reconstruct_names(run, manifest, registry)
    from rich_name_evidence_sampler import reconstruct as reconstruct_evidence_names, validate_row as validate_evidence_names
    evidence_names = reconstruct_evidence_names(run, manifest, registry)
    from rich_identity import reconstruct as reconstruct_identity, validate_row as validate_identity
    identity = reconstruct_identity(run, manifest, registry)
    for ident, p in people.items():
        row = samples[ident]
        if (p.get("base") != row["base"] or p["base"].get("uuid") != ident or
                p.get("initial_components") != row["components"]["assignments"] or
                p.get("registry_sha256") != manifest["registry_sha256"] or
                row.get("registry_sha256") != manifest["registry_sha256"] or
                p.get("recipe") != manifest["recipe"]):
            raise ValueError(ident + ": profile changed sampled facts or provenance")
        if joint_sampler is not None:
            if manifest.get("recipe") in HISTORY_PERSONALITY_RECIPES:
                from rich_personality_history_integration import validate_row
            else:
                from rich_personality_integration import validate_row
            original_profile = copy.deepcopy(p) if reconditioning is not None else p
            if reconditioning is not None:
                # Original receipts authenticate the sampled state; selected
                # post-edit values are reconstructed by the transaction below.
                original_profile['selected_components'] = copy.deepcopy(p['initial_components'])
            validate_row(row, original_profile, joint_sampler, joint_aspects)
        validate_state_row(row, p, state_api)
        validate_migration_row(row, p, migration_households)
        validate_names_row(row, p, naming_model)
        validate_evidence_names(row, p, evidence_names)
        validate_identity(row, p, identity)
        if attendance_model is not None:
            from rich_religious_practice import validate_row as validate_attendance_row
            validate_attendance_row(row, p, attendance_model)
        if "failed" in p:
            raise ValueError(ident + ": failed portrait cannot be exported")
        texts = p.get("texts", {})
        if set(texts) != set(FIELDS) or any(not isinstance(v, str) or len(v.split()) < 8 for v in texts.values()):
            raise ValueError(ident + ": exactly eleven substantive text fields required")
        if any(not isinstance(p.get(k), list) or not p[k] or
               not all(isinstance(v, str) and v.strip() for v in p[k]) for k in LISTS):
            raise ValueError(ident + ": missing concrete lists")
        selected = unique_by_id(p["selected_components"], label="selected components")
        if set(selected) != {a["id"] for a in p["initial_components"]}:
            raise ValueError(ident + ": components silently added or dropped")
        folder = run / "stages" / ident
        candidates = read_json(folder / "candidates.json")
        if (candidates.get("original") != p["initial_components"] or candidates.get("edited") != p["selected_components"] or
                candidates.get("proposal") != p["editor"]):
            raise ValueError(ident + ": component candidate receipt differs")
        _revision_route(run, p, candidates, manifest, row=row, reconditioning=reconditioning)
        if reconditioning is not None:
            reconditioning.validate(run, row, p)
        elif RECONDITION_KEY in p or (folder / (RECONDITION_KEY + '.json')).exists():
            raise ValueError(ident + ': undeclared history reconditioning receipt')
        life_stage = "life_repair" if (folder / "life_repair.json").exists() else "life"
        life, life_payload = _stage(run, ident, life_stage, manifest)
        prose, payload = _stage(run, ident, "prose", manifest)
        if work_mode:
            _prelife_work_lineage(p, folder, manifest, work_assets, life_payload, payload)
        elif "work_record" in p or "established_work" in p or (folder / "work_record.json").exists():
            raise ValueError(ident + ": undeclared pre-life work record")
        if manifest["recipe"] in SWEDISH_WRITER_RECIPES:
            # _stage verifies the unmodified Swedish result against its raw
            # receipt first. Only then map keys for the canonical profile check.
            if p.get("writer_interface_version") != WRITER_INTERFACE_VERSION:
                raise ValueError(ident + ": unsupported or missing writer_interface_version")
            prose = normalize_prose(prose)
            payload = _swedish_generation_lineage(p, folder, manifest, life_payload, payload)
        review_stage = "independent_review"
        if p.get("prose_refinement"):
            from rich_refine import (VERSION as REFINE_VERSION, REPAIR_STAGE, REVIEW_STAGE, fixed_state,
                                     feedback_targets, validate_refinement)
            marker = p["prose_refinement"]
            old_prose = [h for h in p.get("prose_history", []) if h.get("stage") == "prose"]
            old_reviews = [h for h in p.get("review_history", []) if h.get("stage") == "independent_review"]
            if (len(old_prose) != 1 or len(old_reviews) != 1 or old_prose[0].get("prose") != prose or
                    old_prose[0].get("sha256") != digest(prose) or old_reviews[0].get("prose_sha256") != digest(prose)):
                raise ValueError(ident + ": refinement must preserve the original prose and review history")
            old_review, old_review_payload = _stage(run, ident, "independent_review", manifest)
            if ({k: v for k, v in old_reviews[0]["review"].items() if k not in REVIEW_ADDITIONS} != old_review or
                    old_review_payload.get("texts") != prose["texts"] or old_review_payload.get("life_record") != life):
                raise ValueError(ident + ": original review history differs from its stage")
            previous = {**p, **prose, "review": old_reviews[0]["review"]}
            expected_targets = feedback_targets(previous)
            repaired, repaired_payload = _stage(run, ident, REPAIR_STAGE, manifest)
            if (marker.get("version") != REFINE_VERSION or marker.get("stage") != REPAIR_STAGE or marker.get("review_stage") != REVIEW_STAGE or
                    marker.get("before_prose_sha256") != digest(prose) or marker.get("fixed_state_sha256") != digest(fixed_state(p)) or
                    marker.get("targets") != expected_targets or repaired_payload.get("feedback_targets") != expected_targets or
                    repaired_payload.get("current_prose") != prose or marker.get("adjudications") != repaired.get("adjudications") or
                    validate_refinement(repaired, expected_targets, life)):
                raise ValueError(ident + ": refinement lineage or adjudications differ from the fixed life and original review")
            prose = {k: repaired[k] for k in ("texts",) + LISTS}
            if marker.get("after_prose_sha256") != digest(prose):
                raise ValueError(ident + ": refined prose hash mismatch")
            if marker.get("status") == "reviewed" and marker.get("review_sha256") != digest(p.get("review")):
                raise ValueError(ident + ": refined review hash mismatch")
            payload, review_stage = repaired_payload, REVIEW_STAGE
        if life != p["life_record"] or prose != {k: p[k] for k in ("texts",) + LISTS}:
            raise ValueError(ident + ": life or prose differs from validated stage")
        if payload.get("life_record") != life:
            raise ValueError(ident + ": prose used a different life record")
        for key, value in payload.get("base", {}).items():
            if key in p["base"] and value != p["base"][key]:
                raise ValueError(ident + ": prose used different structured base facts")
        # Compare fields present in the original request, independent of later prompt revisions.
        compact = payload.get("components", {})
        items = compact if isinstance(compact, list) else compact.get("items", [])
        if {a.get("id") for a in items} != set(selected):
            raise ValueError(ident + ": prose input omitted selected components")
        for item in items:
            if item.get("id") not in selected or any(item[k] != selected[item["id"]].get(k)
                                                     for k in ("value", "origin") if k in item):
                raise ValueError(ident + ": prose used different selected components")
        review = p.get("review")
        if not review:
            issues.append(ident + ": missing independent review")
        else:
            raw_review, review_payload = _stage(run, ident, review_stage, manifest)
            if {k: v for k, v in review.items() if k not in REVIEW_ADDITIONS} != raw_review:
                raise ValueError(ident + ": review differs from its receipt")
            if review_payload.get("texts") != texts or review_payload.get("life_record") != life:
                raise ValueError(ident + ": review evaluated different portrait content")
            scores = review.get("scores", {})
            dimensions = {"richness", "individuality", "continuity", "plausibility", "swedish", "emotional_framing"}
            passed = (set(scores) == dimensions and all(type(v) is int and 4 <= v <= 5 for v in scores.values())
                      and isinstance(review.get("issues"), list) and not any(x.get("severity") == "major" for x in review["issues"])
                      and review.get("new_major_attributes") == [])
            if not passed or review.get("provisional_pass") is not True or p.get("assessment_status") != "model_reviewed":
                issues.append(ident + ": portrait review has not passed")
        audit_name = "life_audit_after_repair" if (folder / "life_audit_after_repair.json").exists() else "life_audit"
        if p.get("life_audit") is None:
            issues.append(ident + ": missing life audit")
        else:
            audit, audit_payload = _stage(run, ident, audit_name, manifest)
            if audit != p["life_audit"] or audit_payload.get("life_record") != life:
                raise ValueError(ident + ": life audit differs from its reviewed content")
            if any(x.get("severity") == "major" for x in audit.get("issues", [])):
                issues.append(ident + ": unresolved major life-audit issue")
    return {"run": run, "manifest": manifest, "sampled": sampled, "registry": registry,
            "profiles": [people[r["id"]] for r in sampled], "acceptance_issues": issues,
            "prelife_assets": work_assets}








def _label(assignment, key=None):
    value = assignment["value"] if key is None else assignment["value"][key]
    labels = assignment.get("value_labels", {})
    label = (labels if key is None else labels.get(key, {})).get(value)
    if not isinstance(label, str) or not label:
        raise ValueError("Missing source label for structured component: " + assignment["id"])
    return label


def structured_row(profile):
    """Map supported components; all other population attributes remain in the ledger."""
    base = profile["base"]
    established_occupation(profile)
    row = {key: base.get(key) for key in SCHEMA.names}
    origins = {k: {"origin": "base_assignment", "base_key": k} for k in STRUCTURED}
    assignments = {a["id"]: a for a in profile["selected_components"]}
    for ident, field, key, unknown in (("foreign_birth_country", "country_of_birth", None, {"ÖOF"}),
                                        ("household_person_position", "household_type", "household_type", {"SAKNAS"})):
        if ident in assignments:
            a = assignments[ident]
            value = a["value"] if key is None else a["value"][key]
            mapped = None if value in unknown else _label(a, key)
            if field == "country_of_birth" and base.get("background") != "utrikes född":
                raise ValueError("Foreign birthplace component conflicts with base background")
            row[field] = mapped
            origins[field] = {"origin": a["origin"], "component_id": ident, "value": value,
                              "source_ids": a["source_ids"], "reference_period": a["reference_period"],
                              "unknown_category": value in unknown}
    # The legacy sex column is registered sex; neither pronouns nor identity overwrite it.
    origins["sex"]["meaning"] = "registered_sex; not gender identity or pronouns"
    row.update(profile["texts"])
    row.update({k: repr(profile[k]) for k in LISTS})
    seed = {k: base.get(k) for k in SEED_SCHEMA.names}
    personality = assignments.get("personality_big_five")
    if personality is not None:
        from rich_personality import TRAITS
        scores = personality["value"]
        if (not isinstance(scores, dict) or set(scores) != set(TRAITS) or
                any(type(v) is not int or not 20 <= v <= 80 for v in scores.values()) or
                personality.get("origin") != "model_prior_assignment"):
            raise ValueError("Invalid modeled Swedish Big Five scores")
        for trait in TRAITS:
            seed[trait] = scores[trait]
            origins[trait] = {"origin": personality["origin"], "component_id": personality["id"],
                              "source_ids": personality["source_ids"],
                              "model": "PIAAC 2023 weighted joint moments; age/sex-cell approximation",
                              "transport": personality.get("distribution", {}).get("conditioning", {}).get("age_transport")}
        joint = personality.get("distribution", {}).get("conditioning", {}).get("joint_relationship")
        if joint is not None:
            for trait in TRAITS:
                origins[trait]["joint_relationship"] = joint
                if joint["status"] == "linked":
                    origins[trait]["model"] = "Generator-calibrated PIAAC education/occupation association with individual residual variation"
        history = personality.get("distribution", {}).get("conditioning", {}).get("history_relationship")
        if history is not None:
            for trait in TRAITS:
                origins[trait]["history_relationship"] = history
                origins[trait]["model"] = "Research occupation/personality distribution conditioned on fixed history using explicitly transported effect and measurement assumptions"
    if seed.get("birth_year") is None and not base.get("age_is_lower_bound"):
        year = base.get("grounded_dossier", {}).get("population_reference_year")
        if type(year) is int and type(base.get("age")) is int:
            seed["birth_year"] = year - base["age"]
            origins["birth_year"] = {"origin": "derived", "inputs": ["base:age", "population_reference_year"],
                                     "note": "Age in the SCB end-of-year population, not today's age"}
    return row, seed, origins


def hub_schema():
    task_type = pa.list_(pa.struct([("task_id", pa.string()), ("share_percent", pa.int32()),
                                    ("task", pa.string()), ("computer_based", pa.string()), ("detail", pa.string())]))
    return pa.schema([("uuid", pa.string()), ("first_name", pa.string()), ("last_name", pa.string())]
                     + [(k, pa.int32() if k in INTS else pa.string()) for k in STRUCTURED + SEED]
                     + [("conditions", pa.list_(pa.string()))]
                     + [(k, pa.list_(pa.string()) if k in LISTS else pa.string()) for k in TEXT]
                     + [("job_title", pa.string()), ("workplace", pa.string()), ("seniority", pa.string()),
                        ("work_tools", pa.list_(pa.string())), ("work_tasks", task_type)])


def validate_work_records(bundle, records, catalogue):
    people = {p["id"]: p for p in bundle["profiles"]}
    work = unique_by_id(records, "uuid", "work-profile cohort")
    if set(work) != set(people):
        raise ValueError("Work records require the complete cohort, including explicit unknown-occupation rows")
    marker = read_json(bundle["run"] / "work_manifest.json")
    if marker.get("profiles_sha256") != digest(bundle["profiles"]) or marker.get("catalogue_sha256") != catalogue["sha256"]:
        raise ValueError("Work manifest differs from the cohort or task catalogue")
    for relative, expected in marker.get("source_code_hashes", {}).items():
        source = (bundle["run"] / "work_code_snapshot" / relative).resolve()
        if not source.is_relative_to((bundle["run"] / "work_code_snapshot").resolve()) or file_hash(source) != expected:
            raise ValueError("Work code snapshot hash mismatch")
    if not marker.get("source_code_hashes"):
        raise ValueError("Work generation lacks its code snapshot")
    tether = marker.get("work_prompt_contract")
    if marker.get("version") in {"rich-export-0.5.0", "rich-export-0.6.0"} and tether is None:
        raise ValueError("Work generation lacks its required prompt contract")
    if tether is not None and tether != work_prompt_contract():
        raise ValueError("Unsupported work prompt contract")
    for name, expected in marker.get("input_sha256", {}).items():
        if Path(name).name != name or file_hash(bundle["run"] / "work_inputs" / name) != expected:
            raise ValueError("Work input snapshot hash mismatch")
    if set(marker.get("input_sha256", {})) != {"taxonomy.json", "catalogue" + Path(catalogue["path"]).suffix}:
        raise ValueError("Work generation lacks its taxonomy/catalogue snapshot")
    for ident, record in work.items():
        profile = people[ident]
        code = established_occupation(profile)
        if record.get("profile_sha256") != digest(profile) or record.get("occupation_code") != code:
            raise ValueError(ident + ": work belongs to a different biography or occupation")
        if code:
            mismatch = record.get("status") == "catalogue_role_mismatch"
            expected_origin = "model_catalogue_fit_assessment" if mismatch else "model_prior_assignment"
            if ((record.get("status") != "validated" and not (mismatch and tether)) or
                    record.get("catalogue_sha256") != catalogue["sha256"] or record.get("origin") != expected_origin or
                    tether is not None and record.get("work_prompt_contract") != tether):
                raise ValueError(ident + ": missing work provenance or successful validation")
            if mismatch:
                if record.get("work") is not None:
                    raise ValueError(ident + ": catalogue mismatch cannot invent a work profile")
                validate_work_mismatch(record.get("mismatch"), profile, catalogue)
            else:
                validate_work(record.get("work"), code, catalogue)
            folder = bundle["run"] / "work_stages" / ident
            if read_json(folder / "result.json") != record:
                raise ValueError(ident + ": work differs from its saved result")
            attempts = sorted(folder.glob("attempt*.json"), key=lambda p: int(re.search(r"attempt(\d+)", p.name).group(1)))
            receipts = [read_json(path) for path in attempts]
            if not receipts or digest(receipts) != record.get("receipts_sha256"):
                raise ValueError(ident + ": work inference receipts changed")
            for receipt in receipts:
                request = receipt["request"]
                if request.get("model") != marker.get("model") or receipt.get("request_sha256") != hashlib.sha256(
                        json.dumps(request, ensure_ascii=False).encode()).hexdigest():
                    raise ValueError(ident + ": invalid work request receipt")
                if tether and (request.get("messages", [])[:2] != work_request_messages(profile, catalogue) or
                               request.get("max_tokens") != tether["max_tokens"] or
                               request.get("temperature") != tether["temperature"]):
                    raise ValueError(ident + ": work request lost its exact established-role or catalogue input")
            generated = parse_result(receipts[-1]["text"])
            if mismatch:
                if generated != record["mismatch"] or read_json(folder / "failure.json") != {
                        "uuid": ident, "mismatch": generated, "profile_sha256": digest(profile)}:
                    raise ValueError(ident + ": work mismatch differs from its response or failure record")
                continue
            # Match the original writer's explicit rounding/normalisation exactly.
            total = sum(t["share_percent"] for t in generated["tasks"])
            for task in generated["tasks"]:
                task["share_percent"] = round(100 * task["share_percent"] / total)
            generated["tasks"].sort(key=lambda t: -t["share_percent"])
            generated["tasks"][0]["share_percent"] += 100 - sum(t["share_percent"] for t in generated["tasks"])
            if generated != record["work"]:
                raise ValueError(ident + ": work differs from model response and original share normalization")
        elif record.get("work") is not None or record.get("status") != "occupation_not_established":
            raise ValueError(ident + ": work was invented without an established occupation")
    return work


def _acceptance(bundle, acceptance, work_required):
    """Verify recorded audit evidence, without requiring a human approval flow."""
    if acceptance is None:
        raise ValueError("Accepted export requires a hash-bound cohort acceptance record; use --allow-development for a development export")
    path = Path(acceptance)
    record = read_json(path)
    expected = {p["id"] for p in bundle["profiles"]}
    if (record.get("status") != "accepted" or record.get("manifest_sha256") != digest(bundle["manifest"]) or
            record.get("profiles_sha256") != digest(bundle["profiles"]) or
            len(record.get("ids", [])) != len(expected) or set(record.get("ids", [])) != expected):
        raise ValueError("Acceptance record does not match this exact complete cohort")
    checks = record.get("checks", {})
    required = {"richness_and_style", "population_and_dependencies"} | ({"work_coherence"} if work_required else set())
    if not required <= set(checks):
        raise ValueError("Missing acceptance audit domains: " + ", ".join(sorted(required - set(checks))))
    evidence_files = {}
    for key in required:
        check = checks[key]
        evidence = path.parent / check.get("evidence_path", "")
        if check.get("status") != "passed" or not evidence.is_file() or file_hash(evidence) != check.get("evidence_sha256"):
            raise ValueError("Missing or failed acceptance evidence: " + key)
        audit = read_json(evidence)
        if (audit.get("status") != "passed" or audit.get("scope") != key or
                audit.get("manifest_sha256") != record["manifest_sha256"] or
                audit.get("profiles_sha256") != record["profiles_sha256"] or
                not isinstance(audit.get("results"), dict) or not audit["results"] or
                not isinstance(audit.get("method"), str) or not audit["method"].strip()):
            raise ValueError("Acceptance evidence is not a passing, cohort-bound audit: " + key)
        evidence_files[key] = evidence
    return record, evidence_files


def export_run(run, output, *, allow_development=False, acceptance=None, work_path=None, catalogue_path=DEFAULT_CATALOGUE):
    bundle = load_run(run)
    people = bundle["profiles"]
    output = Path(output)
    catalogue = load_catalogue(catalogue_path)
    if bundle["prelife_assets"] is not None:
        if work_path is not None or (Path(run) / "work_profiles.jsonl").exists():
            raise ValueError("Pre-life work cannot be replaced by a downstream work ledger")
        if catalogue["sha256"] != bundle["prelife_assets"]["catalogue"]["sha256"]:
            raise ValueError("Export catalogue differs from the frozen pre-life catalogue")
        work = {p["id"]: {**p["work_record"], "profile_sha256": digest(p)} for p in people}
    else:
        work_path = Path(work_path) if work_path else Path(run) / "work_profiles.jsonl"
        work = validate_work_records(bundle, read_jsonl(work_path), catalogue) if work_path.exists() else {}
    eligible = [p["id"] for p in people if established_occupation(p)]
    issues = list(bundle["acceptance_issues"])
    if eligible and not work:
        issues.append("Established occupations lack work profiles: " + ", ".join(eligible))
    for ident in eligible:
        if work.get(ident, {}).get("status") == "catalogue_role_mismatch":
            issues.append(ident + ": established work lacks four compatible catalogue tasks (model assessment)")
        elif work.get(ident, {}).get("status") == "catalogue_unavailable":
            issues.append(ident + ": original catalogue has no eligible four-task group")
    accepted, evidence_files = None, {}
    if not allow_development:
        if issues:
            raise ValueError("Accepted export has missing or failed stages: " + "; ".join(issues))
        accepted, evidence_files = _acceptance(bundle, acceptance, bool(eligible))
    elif acceptance is not None:
        raise ValueError("Choose accepted export or explicit development export, not both")
    status = "development_unaccepted" if allow_development else "accepted_local_export"
    suffixes = ("_seeds.parquet", "_conditions.parquet", "_hub.parquet", "_task_catalogue.parquet",
                "_rich_profiles.jsonl", "_rich_registry.json", "_work.jsonl", "_rich_run", "_provenance.json")
    targets = [output] + [output.with_name(output.stem + s) for s in suffixes]
    if any(p.exists() for p in targets):
        raise ValueError("Refusing to overwrite an existing rich export or provenance sidecar")
    rows, seeds, hubs, ledgers, work_rows = [], [], [], [], []
    for p in people:
        ident = p["id"]
        row, seed, origins = structured_row(p)
        rows.append(row)
        seeds.append(seed)
        hub = {"uuid": ident, "first_name": seed["first_name"], "last_name": seed["last_name"],
               **{k: row[k] for k in STRUCTURED}, **{k: seed[k] for k in SEED},
               "conditions": None, **p["texts"], **{k: p[k] for k in LISTS},
               **{k: None for k in ("job_title", "workplace", "seniority", "work_tools", "work_tasks")}}
        work_record = work.get(ident, {"uuid": ident, "profile_sha256": digest(p), "work": None,
                                     "occupation_code": established_occupation(p),
                                     "status": "missing" if ident in eligible else "occupation_not_established"})
        if work_record.get("work"):
            w = work_record["work"]
            tasks = {t["task_id"]: t for t in catalogue["groups"][row["occupation_code"]]["tasks"]}
            hub.update({k: w[k] for k in ("job_title", "workplace", "seniority")})
            hub["work_tools"] = w["tools"]
            hub["work_tasks"] = [{**t, "task": tasks[t["task_id"]]["task"],
                                   "computer_based": tasks[t["task_id"]]["computer_based"]} for t in w["tasks"]]
        hubs.append(hub)
        work_rows.append(work_record)
        ledgers.append({"uuid": ident, "export_status": status, "structured_origins": origins,
                        "profile": p, "sample": bundle["sampled"][len(rows) - 1],
                        "work": work_record, "conditions_export_note":
                        "Legacy clinical-condition rows are not inferred from self-reports, impairment or fictional treatment. See the full component and life ledgers; null is not absence."})
    metadata = {b"rich_export_version": VERSION.encode(), b"export_status": status.encode(),
                b"population_certified": b"false", b"publication_authorized": b"false"}
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="rich-export-", dir=output.parent) as tmp:
        staging = Path(tmp)
        def target(suffix=""):
            return staging / (output.name if not suffix else output.stem + suffix)
        pq.write_table(pa.Table.from_pylist(rows, schema=SCHEMA.with_metadata(metadata)), target())
        pq.write_table(pa.Table.from_pylist(seeds, schema=SEED_SCHEMA.with_metadata(metadata)), target("_seeds.parquet"))
        pq.write_table(pa.Table.from_pylist([], schema=CONDITION_SCHEMA.with_metadata(metadata)), target("_conditions.parquet"))
        pq.write_table(pa.Table.from_pylist(hubs, schema=hub_schema().with_metadata(metadata)), target("_hub.parquet"))
        tasks = [{"occupation_code": code, "occupation": g["occupation"], **t}
                 for code, g in catalogue["groups"].items() for t in g["tasks"]]
        pq.write_table(pa.Table.from_pylist(tasks), target("_task_catalogue.parquet"))
        for suffix, records in (("_rich_profiles.jsonl", ledgers), ("_work.jsonl", work_rows)):
            target(suffix).write_text("".join(json.dumps(p, ensure_ascii=False) + "\n" for p in records), encoding="utf-8")
        write_json(target("_rich_registry.json"), bundle["registry"])
        archive = target("_rich_run")
        archive.mkdir()
        for name in ("manifest.json", "sampled.json", "registry.json", "profiles.jsonl", "failures.json", "summary.json", "work_manifest.json"):
            source = Path(run) / name
            if source.exists():
                shutil.copy2(source, archive / name)
        for name in ("stages", "code_snapshot", "work_stages", "work_code_snapshot", "work_inputs", "prelife_work_inputs", "request_budget_inputs", "source_inputs", "inputs"):
            if (Path(run) / name).exists():
                shutil.copytree(Path(run) / name, archive / name)
        write_json(archive / "catalogue_source.json", catalogue["source"])
        if accepted:
            write_json(archive / "acceptance.json", accepted)
            for key, path in evidence_files.items():
                shutil.copy2(path, archive / ("acceptance_" + key + path.suffix))
        # Round-trip the delivery before making any destination visible.
        reread = pq.read_table(target()).to_pylist()
        if reread != rows or any(ast.literal_eval(r[k]) != p[k] for r, p in zip(reread, people) for k in LISTS):
            raise ValueError("Parquet/list compatibility round-trip failed")
        if pq.read_table(target("_hub.parquet")).to_pylist() != hubs:
            raise ValueError("Hub schema round-trip failed")
        hashes = {str(p.relative_to(staging)): file_hash(p) for p in staging.rglob("*") if p.is_file()}
        manifest = {"version": VERSION, "mode": "rich", "export_status": status, "rows": len(rows),
                    "ids": [p["id"] for p in people], "dropped_records": 0, "work_profile_count": sum(bool(w["work"]) for w in work_rows),
                    "established_occupation_count": len(eligible), "acceptance_issues": issues,
                    "source_manifest_sha256": digest(bundle["manifest"]), "profiles_sha256": digest(people),
                    "export_code_sha256": file_hash(__file__), "catalogue_sha256": catalogue["sha256"],
                    "catalogue_source": catalogue["source"], "output_sha256": hashes,
                    "population_certified": False, "publication_authorized": False,
                    "note": "Accepted local export means its recorded cohort checks passed; no population certification or publication is inferred."}
        write_json(target("_provenance.json"), manifest)
        # Provenance is installed last and acts as the complete-export marker.
        for destination in targets:
            target_path = staging / destination.name
            if destination.exists():
                raise ValueError("Destination appeared during export; refusing overwrite")
            target_path.rename(destination)
    return manifest


def extract_rich_seeds(data, output, n=None):
    """Recover original rich sampled records, without invoking legacy enrichment."""
    data = Path(data)
    provenance = read_json(data.with_name(data.stem + "_provenance.json"))
    ledger_path = data.with_name(data.stem + "_rich_profiles.jsonl")
    for path in (data, ledger_path):
        if provenance.get("output_sha256", {}).get(path.name) != file_hash(path):
            raise ValueError("Rich export changed since its provenance was written")
    rows = read_jsonl(ledger_path)
    by_id = unique_by_id(rows, "uuid", "rich export ledger")
    ids = pq.read_table(data, columns=["uuid"])["uuid"].to_pylist()
    if len(ids) != len(by_id) or set(ids) != set(by_id) or ids != provenance.get("ids"):
        raise ValueError("Rich export and source ledger identities differ")
    if n is not None and (type(n) is not int or not 1 <= n <= len(ids)):
        raise ValueError("--n must be between 1 and the exported cohort size")
    sampled = [by_id[i]["sample"] for i in ids[:n]]
    output = Path(output)
    if output.exists():
        raise ValueError("Refusing to overwrite an existing seed extract")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in sampled), encoding="utf-8")
    return sampled


def work_prompt_contract():
    return {"version": WORK_PROMPT_VERSION, "system_sha256": hashlib.sha256(WORK_TETHER_SYSTEM.encode()).hexdigest(),
            "max_tokens": 3000, "temperature": 0.7}


def work_request_messages(profile, catalogue):
    """A fixed-job prompt, without the legacy menu of alternative job titles."""
    code = established_occupation(profile)
    entry = catalogue["groups"][code]
    schema = profile_schema([t["task_id"] for t in entry["tasks"]], [])
    mismatch = {"type": "object", "additionalProperties": False,
                "required": ["status", "reason", "role_quote", "compatible_task_ids"],
                "properties": {"status": {"const": "catalogue_role_mismatch"},
                               "reason": {"type": "string"}, "role_quote": {"type": "string"},
                               "compatible_task_ids": {"type": "array", "maxItems": 3, "uniqueItems": True,
                                   "items": {"type": "string", "enum": [t["task_id"] for t in entry["tasks"]]}}}}
    base = profile["base"]
    payload = {
        "etablerat_arbete": {"current_activity": profile["life_record"].get("current_activity"),
                            "professional_persona": profile["texts"]["professional_persona"],
                            "skills_and_expertise": profile["texts"]["skills_and_expertise"],
                            "occupation_code": code, "occupation": base["occupation"],
                            "industry": base.get("industry"), "kommun": base.get("kommun")},
        "person": {k: base.get(k) for k in ("name", "age", "education_level", "employment_status")},
        "livsunderlag": profile["life_record"],
        "uppgiftskatalog": [{"task_id": t["task_id"], "task": t["task"]} for t in entry["tasks"]],
        "utdataschema": {"oneOf": [schema, mismatch]}}
    return [{"role": "system", "content": WORK_TETHER_SYSTEM},
            {"role": "user", "content": json.dumps(payload, ensure_ascii=False)}]


def validate_work_mismatch(value, profile, catalogue):
    """Validate a reported coverage gap, not the model's semantic judgment."""
    if (not isinstance(value, dict) or set(value) != {"status", "reason", "role_quote", "compatible_task_ids"} or
            value.get("status") != "catalogue_role_mismatch" or
            not isinstance(value.get("reason"), str) or len(value["reason"].strip()) < 20 or
            not isinstance(value.get("role_quote"), str) or len(value["role_quote"].strip()) < 8):
        raise ValueError("Malformed work catalogue mismatch")
    role_sources = (profile["life_record"].get("current_activity", ""), profile["texts"]["professional_persona"])
    if not any(value["role_quote"] in text for text in role_sources if isinstance(text, str)):
        raise ValueError("Work mismatch role quote is not from the established work")
    ids = value["compatible_task_ids"]
    allowed = {t["task_id"] for t in catalogue["groups"][established_occupation(profile)]["tasks"]}
    if (not isinstance(ids, list) or len(ids) > 3 or any(not isinstance(i, str) for i in ids) or
            len(set(ids)) != len(ids) or not set(ids) <= allowed):
        raise ValueError("Work mismatch must list zero to three unique original catalogue IDs")


class WorkClientAdapter:
    """Use the existing work_profile routine with authenticated, receipted inference."""
    def __init__(self, client, profile, folder, catalogue):
        self.client, self.profile, self.folder = client, profile, Path(folder)
        self.catalogue = catalogue
        self.receipts = []
        self.mismatch = None

    def attempt(self, system, user, schema, seed, check, attempts=4, temperature=None):
        messages = work_request_messages(self.profile, self.catalogue)
        total, errors = 0, []
        self.folder.mkdir(parents=True, exist_ok=True)
        for n in range(attempts):
            attempt_path = self.folder / ("attempt" + str(n + 1) + ".json")
            if attempt_path.exists():
                receipt = read_json(attempt_path)
                expected = {"model": self.client.model, "messages": messages,
                            "temperature": 0.7 if temperature is None else temperature,
                            "max_tokens": 3000, "stream": False}
                if receipt.get("request") != expected:
                    raise ValueError("Existing work attempt has different inputs; preserve this run")
            else:
                receipt = self.client.chat(messages, temperature=0.7 if temperature is None else temperature, max_tokens=3000)
                write_json(attempt_path, receipt)
            self.receipts.append(receipt)
            total += receipt.get("usage", {}).get("completion_tokens", 0)
            try:
                result = parse_result(receipt["text"])
                if isinstance(result, dict) and result.get("status") == "catalogue_role_mismatch":
                    validate_work_mismatch(result, self.profile, self.catalogue)
                    self.mismatch = result
                    return None, total, n, ["catalogue_role_mismatch"]
                errors = check(result)
                # The original routine will subsequently normalize shares to exactly 100.
                if not isinstance(result.get("tasks"), list) or not 4 <= len(result["tasks"]) <= 7:
                    errors.append("Expected 4–7 weekly tasks")
                if not errors:
                    candidate = json.loads(json.dumps(result))
                    total_share = sum(t["share_percent"] for t in candidate["tasks"])
                    for task in candidate["tasks"]:
                        if type(task["share_percent"]) is not int or not 5 <= task["share_percent"] <= 70:
                            raise ValueError("Generated shares must follow the original integer 5–70 schema")
                        task["share_percent"] = round(100 * task["share_percent"] / total_share)
                    candidate["tasks"].sort(key=lambda t: -t["share_percent"])
                    candidate["tasks"][0]["share_percent"] += 100 - sum(t["share_percent"] for t in candidate["tasks"])
                    validate_work(candidate, established_occupation(self.profile), self.catalogue)
                if not errors:
                    return result, total, n, []
            except (ValueError, KeyError, TypeError) as error:
                errors = [str(error)]
            messages = messages[:2] + [{"role": "assistant", "content": receipt["text"]},
                                       {"role": "user", "content": "Rätta dessa fel: " + json.dumps(errors, ensure_ascii=False)}]
        return None, total, attempts, errors


def generate_work(run, client, *, catalogue_path=DEFAULT_CATALOGUE, taxonomy_path=DEFAULT_TAXONOMY):
    """Explicit inference stage; never called implicitly by export_run."""
    bundle, catalogue = load_run(run), load_catalogue(catalogue_path)
    if bundle["prelife_assets"] is not None:
        raise ValueError("This cohort already constructed immutable work before life; export it directly")
    taxonomy = read_json(taxonomy_path)
    output = Path(run) / "work_profiles.jsonl"
    signature = {"version": VERSION, "profiles_sha256": digest(bundle["profiles"]), "model": client.model,
                 "work_prompt_contract": work_prompt_contract(),
                 "catalogue_sha256": catalogue["sha256"], "taxonomy_sha256": file_hash(taxonomy_path),
                 "export_code_sha256": file_hash(__file__), "legacy_work_code_sha256": file_hash(ROOT / "src/prose_generate.py"),
                 "source_code_hashes": {relative: file_hash(ROOT / relative) for relative in
                                        ("src/rich_export.py", "src/prose_generate.py", "src/work_contracts.py",
                                         "src/dataset_schema.py", "src/inference_client.py")},
                 "input_sha256": {"taxonomy.json": file_hash(taxonomy_path),
                                  "catalogue" + Path(catalogue_path).suffix: catalogue["sha256"]}}
    marker = Path(run) / "work_manifest.json"
    if marker.exists():
        if read_json(marker) != signature:
            raise ValueError("Work inputs changed; preserve this run and use a new directory")
    elif output.exists():
        raise ValueError("Work records have no matching manifest")
    else:
        write_json(marker, signature)
        for relative, expected in signature["source_code_hashes"].items():
            source = ROOT / relative
            if file_hash(source) != expected:
                raise ValueError("Work code changed while freezing the run")
            snapshot = Path(run) / "work_code_snapshot" / relative
            snapshot.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, snapshot)
        inputs = Path(run) / "work_inputs"
        inputs.mkdir(exist_ok=True)
        shutil.copy2(taxonomy_path, inputs / "taxonomy.json")
        shutil.copy2(catalogue_path, inputs / ("catalogue" + Path(catalogue_path).suffix))
    previous = read_jsonl(output) if output.exists() else []
    done = unique_by_id(previous, "uuid", "existing work") if previous else {}
    expected = {p["id"] for p in bundle["profiles"]}
    if not set(done) <= expected:
        raise ValueError("Foreign work-profile IDs")
    records = []
    for profile in bundle["profiles"]:
        ident = profile["id"]
        code = established_occupation(profile)
        if ident in done:
            record = done[ident]
        else:
            record = {"uuid": ident, "occupation_code": code, "work": None,
                      "status": "occupation_not_established", "origin": "not_established", **signature}
            # Singular per-person binding must not be confused with cohort hash.
            record["profile_sha256"] = digest(profile)
            if code:
                if code not in catalogue["groups"]:
                    raise ValueError("Original catalogue lacks occupation " + code)
                folder = Path(run) / "work_stages" / ident
                adapter = WorkClientAdapter(client, profile, folder, catalogue)
                seed = {**profile["base"], "uuid": ident}
                work, tokens, retries, problems = work_profile(adapter, seed, catalogue["groups"], taxonomy, int(digest(ident)[:8], 16))
                if problems and adapter.mismatch is None:
                    write_json(folder / "failure.json", {"uuid": ident, "problems": problems, "profile_sha256": digest(profile)})
                    raise ValueError(ident + ": work generation failed: " + str(problems))
                if adapter.mismatch is not None:
                    record.update(status="catalogue_role_mismatch", origin="model_catalogue_fit_assessment",
                                  mismatch=adapter.mismatch, completion_tokens=tokens, retries=retries,
                                  receipts_sha256=digest(adapter.receipts),
                                  note="Model reported insufficient compatible catalogue tasks; no replacement role or work schedule was invented.")
                    write_json(folder / "failure.json", {"uuid": ident, "mismatch": adapter.mismatch,
                                                          "profile_sha256": digest(profile)})
                else:
                    validate_work(work, code, catalogue)
                    record.update(work=work, status="validated", origin="model_prior_assignment", completion_tokens=tokens, retries=retries,
                                  receipts_sha256=digest(adapter.receipts),
                                  note="Fictional weekly work allocation from the original v3 model-written JobTech catalogue; not a measured schedule.")
                write_json(folder / "result.json", record)
            with output.open("a", encoding="utf-8") as handle:
                handle.write(json.dumps(record, ensure_ascii=False) + "\n")
        records.append(record)
    validate_work_records(bundle, records, catalogue)
    return records


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    export = commands.add_parser("export", help="Local complete-cohort export; no inference or publication")
    export.add_argument("--run", type=Path, required=True)
    export.add_argument("--out", type=Path, required=True)
    export.add_argument("--allow-development", action="store_true")
    export.add_argument("--acceptance", type=Path)
    export.add_argument("--work", type=Path)
    export.add_argument("--catalogue", type=Path, default=DEFAULT_CATALOGUE)
    work = commands.add_parser("work", help="Explicit inference for established occupations only")
    work.add_argument("--run", type=Path, required=True)
    work.add_argument("--model", required=True)
    work.add_argument("--key-file")
    work.add_argument("--catalogue", type=Path, default=DEFAULT_CATALOGUE)
    work.add_argument("--taxonomy", type=Path, default=DEFAULT_TAXONOMY)
    args = parser.parse_args()
    if args.command == "export":
        result = export_run(args.run, args.out, allow_development=args.allow_development,
                            acceptance=args.acceptance, work_path=args.work, catalogue_path=args.catalogue)
        print(json.dumps({k: result[k] for k in ("rows", "work_profile_count", "export_status", "dropped_records")}))
    else:
        from inference_client import GroundedClient
        rows = generate_work(args.run, GroundedClient(args.model, key_file=args.key_file, timeout=240),
                             catalogue_path=args.catalogue, taxonomy_path=args.taxonomy)
        print(json.dumps({"people": len(rows), "work_profiles": sum(r["work"] is not None for r in rows)}))


if __name__ == "__main__":
    main()
