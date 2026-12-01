"""One catalogue-grounded fictional work record, constructed before life writing.

No population sampling and no inference at export. The caller supplies its
StageRunner; this module deliberately does not import the pipeline or exporter.
"""
import copy
import hashlib
import json
import re
from pathlib import Path

import pyarrow.parquet as pq

from work_contracts import COMPUTER, SENIORITY, group, profile_schema

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CATALOGUE = ROOT / "data/taxonomy/task_catalogue_v3.parquet"
DEFAULT_TAXONOMY = ROOT / "data/taxonomy/ssyk4.json"
VERSION = "prelife-work-1.0"
MAX_TOKENS = 3000
MAX_ATTEMPTS = 4
TEMPERATURE = 0.7
SYSTEM = """Bygg den fiktiva personens aktuella arbete innan livsberättelsen skrivs.
Grunduppgifter och statistiska tilldelningar är fasta. Behåll samplad yrkesgrupp,
bransch, ort, utbildning och anställningsstatus. Välj en förenlig, etablerad
yrkesbenämning och en vanlig arbetsplats inom dessa ramar. Arbetsplatsens
verksamhet måste passa branschen; ordet digital gör inte alla verksamheter lika.
Yrkesgruppens titeluppslag och uppgifter kan avse olika inriktningar. Välj en
sammanhängande roll, inte en blandning av alla inriktningar.

Välj 4–7 uppgifter som personen kan göra en vanlig arbetsvecka, enbart ur den
givna katalogen för samma SSYK-grupp. Behåll task_id och uppgiftens betydelse;
detail beskriver hur personen utför just den uppgiften. Andelarna är heltal
mellan 5 och 70 och ska summera till 100. Skriv sakligt om arbetsmoment,
arbetsplats och verktyg, utan beröm om empati, begåvning eller arbetsmoral.
Vanliga konkreta detaljer får uppfinnas; verkliga företagsnamn ska inte uppfinnas.
Katalogens verktyg är exempel, inte bevis för att ett visst verktyg används.

Tilldelningarnas betydelse och tidsperiod gäller. Härled inte diagnoser,
arbetsförmåga eller yrkesval från namn, ursprung, religion eller ett screeningmått.
Arbetets detaljer är modellantaganden, inte uppmätta fakta. De kommer att vara
fasta för just denna fiktiva person i senare skrivsteg.

Om färre än fyra uppgifter kan förenas i ett arbete inom de fasta ramarna,
returnera catalogue_role_mismatch enligt alternativschemat: förklara hindret,
hänvisa till relevanta constraint_refs och ange högst tre kompatibla task_id.
Ändra inte yrkesgrupp eller bransch och tänj inte på uppgifterna för att få fyra.
Returnera endast JSON enligt ett av de två schemaalternativen."""


def digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True,
                                    separators=(",", ":")).encode()).hexdigest()


def file_hash(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _write_fixed(path, value):
    path = Path(path)
    if path.exists():
        if read_json(path) != value:
            raise ValueError("Pre-life work inputs changed; preserve this run: " + str(path))
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temporary.replace(path)


def contract():
    return {"version": VERSION, "prompt_sha256": hashlib.sha256(SYSTEM.encode()).hexdigest(),
            "temperature": TEMPERATURE, "max_tokens": MAX_TOKENS,
            "max_attempts": MAX_ATTEMPTS, "normalization": "original-work-shares-1.0"}


def load_assets(catalogue_path=DEFAULT_CATALOGUE, taxonomy_path=DEFAULT_TAXONOMY):
    catalogue_path, taxonomy_path = Path(catalogue_path), Path(taxonomy_path)
    catalogue = load_catalogue(catalogue_path)
    paths = {"catalogue" + catalogue_path.suffix: catalogue_path, "taxonomy.json": taxonomy_path}
    source = catalogue_path.with_suffix(".source.json")
    if source.exists():
        paths["catalogue.source.json"] = source
    return {"catalogue": catalogue, "taxonomy": read_json(taxonomy_path), "paths": paths,
            "input_sha256": {name: file_hash(path) for name, path in paths.items()}}


def assets_contract(assets):
    return {"version": VERSION, "contract": contract(),
            "catalogue_file": "catalogue" + Path(assets["catalogue"]["path"]).suffix,
            "input_sha256": dict(assets["input_sha256"])}


def freeze_inputs(output, assets):
    folder = Path(output) / "prelife_work_inputs"
    folder.mkdir(parents=True, exist_ok=True)
    for name, source in assets["paths"].items():
        content = Path(source).read_bytes()
        expected = assets["input_sha256"][name]
        if hashlib.sha256(content).hexdigest() != expected:
            raise ValueError("Work input changed while freezing: " + name)
        target = folder / name
        if target.exists() and file_hash(target) != expected:
            raise ValueError("Frozen work input changed: " + name)
        if not target.exists():
            target.write_bytes(content)
    _write_fixed(folder / "manifest.json", assets_contract(assets))


def load_frozen_assets(output, declared):
    folder = Path(output) / "prelife_work_inputs"
    if (not isinstance(declared, dict) or declared.get("version") != VERSION or
            declared.get("contract") != contract() or read_json(folder / "manifest.json") != declared):
        raise ValueError("Unsupported or changed pre-life work contract")
    name = declared.get("catalogue_file")
    inputs = declared.get("input_sha256", {})
    if (name not in ("catalogue.parquet", "catalogue.jsonl") or
            set(inputs) not in ({name, "taxonomy.json"}, {name, "taxonomy.json", "catalogue.source.json"})):
        raise ValueError("Invalid pre-life work input inventory")
    for filename, expected in inputs.items():
        if file_hash(folder / filename) != expected:
            raise ValueError("Frozen pre-life work input hash mismatch: " + filename)
    assets = load_assets(folder / name, folder / "taxonomy.json")
    if assets_contract(assets) != declared:
        raise ValueError("Frozen work assets differ from the declared contract")
    return assets


def _preflight(row, assets):
    code = established_occupation(row)
    if not code:
        return "occupation_not_established", None
    entry = assets["catalogue"]["groups"].get(code)
    if entry is None:
        return "catalogue_unavailable", "missing_occupation_group"
    if len(entry["tasks"]) < 4:
        return "catalogue_unavailable", "fewer_than_four_catalogue_tasks"
    return "ready", None


def request_payload(row, selected, assets, factual_input):
    code = established_occupation(row)
    if _preflight(row, assets)[0] != "ready":
        raise ValueError("Cannot request work for an unresolved or unknown occupation")
    entry = assets["catalogue"]["groups"][code]
    refs = ["base:" + key for key in factual_input["base"]] + [a["id"] for a in selected]
    refs.append("catalogue:" + code)
    ids = [task["task_id"] for task in entry["tasks"]]
    mismatch = {"type": "object", "additionalProperties": False,
                "required": ["status", "reason", "constraint_refs", "compatible_task_ids"],
                "properties": {"status": {"const": "catalogue_role_mismatch"},
                    "reason": {"type": "string"},
                    "constraint_refs": {"type": "array", "minItems": 1, "uniqueItems": True,
                                        "items": {"type": "string", "enum": refs}},
                    "compatible_task_ids": {"type": "array", "maxItems": 3, "uniqueItems": True,
                                            "items": {"type": "string", "enum": ids}}}}
    taxonomy = group(assets["taxonomy"], code)
    return {"base": copy.deepcopy(factual_input["base"]),
            "components": copy.deepcopy(factual_input["components"]),
            "occupation_code": code,
            "occupation_definition": taxonomy.get("definition", ""),
            "title_examples": list(taxonomy.get("titles", []))[:40],
            "catalogue": copy.deepcopy(entry["tasks"]),
            "output_schema": {"oneOf": [profile_schema(ids, []), mismatch]}}


def normalize_work(raw, code, catalogue):
    result = copy.deepcopy(raw)
    tasks = result.get("tasks", []) if isinstance(result, dict) else []
    if (not isinstance(tasks, list) or not 4 <= len(tasks) <= 7 or
            any(not isinstance(t, dict) or type(t.get("share_percent")) is not int or
                not 5 <= t["share_percent"] <= 70 for t in tasks)):
        raise ValueError("Expected 4–7 task objects with original integer 5–70 shares")
    total = sum(t["share_percent"] for t in tasks)
    if not 60 <= total <= 140:
        raise ValueError("Raw work shares do not total approximately 100")
    for task in tasks:
        task["share_percent"] = round(100 * task["share_percent"] / total)
    tasks.sort(key=lambda t: -t["share_percent"])
    tasks[0]["share_percent"] += 100 - sum(t["share_percent"] for t in tasks)
    validate_work(result, code, catalogue)
    return result


def validate_result(raw, row, selected, assets, factual_input):
    try:
        code = established_occupation(row)
        if isinstance(raw, dict) and raw.get("status") == "catalogue_role_mismatch":
            if set(raw) != {"status", "reason", "constraint_refs", "compatible_task_ids"}:
                raise ValueError("Malformed pre-life catalogue mismatch")
            if not isinstance(raw["reason"], str) or len(raw["reason"].strip()) < 20:
                raise ValueError("Catalogue mismatch needs a concrete reason")
            allowed = set(request_payload(row, selected, assets, factual_input)["output_schema"]["oneOf"][1]
                          ["properties"]["constraint_refs"]["items"]["enum"])
            refs = raw["constraint_refs"]
            if (not isinstance(refs, list) or not refs or any(not isinstance(r, str) for r in refs) or
                    len(refs) != len(set(refs)) or not set(refs) <= allowed):
                raise ValueError("Catalogue mismatch must refer to existing input constraints")
            ids = raw["compatible_task_ids"]
            task_ids = {t["task_id"] for t in assets["catalogue"]["groups"][code]["tasks"]}
            if (not isinstance(ids, list) or len(ids) > 3 or any(not isinstance(i, str) for i in ids) or
                    len(ids) != len(set(ids)) or not set(ids) <= task_ids):
                raise ValueError("Mismatch needs zero to three unique original group task IDs")
        else:
            normalize_work(raw, code, assets["catalogue"])
        return []
    except (ValueError, TypeError, KeyError) as error:
        return [str(error)]


def canonical_record(row, selected, assets, factual_input, raw=None):
    status, problem = _preflight(row, assets)
    record = {"version": VERSION, "uuid": row["id"],
              "occupation_code": established_occupation(row), "status": status,
              "origin": "not_established", "work": None, "problem": problem,
              "source_input_sha256": digest({"base": row["base"], "selected_components": selected}),
              "factual_input_sha256": digest(factual_input),
              "assets_sha256": digest(assets_contract(assets)),
              "request_payload_sha256": None, "raw_result_sha256": None}
    if status != "ready":
        if raw is not None:
            raise ValueError("Work response supplied for a stage that must not call inference")
        return record
    errors = validate_result(raw, row, selected, assets, factual_input)
    if errors:
        raise ValueError("Invalid pre-life work result: " + "; ".join(errors))
    record.update(request_payload_sha256=digest(request_payload(row, selected, assets, factual_input)),
                  raw_result_sha256=digest(raw))
    if raw.get("status") == "catalogue_role_mismatch":
        record.update(status="catalogue_role_mismatch", origin="model_catalogue_fit_assessment", problem=copy.deepcopy(raw))
    else:
        record.update(status="validated", origin="model_prior_assignment",
                      work=normalize_work(raw, record["occupation_code"], assets["catalogue"]))
    return record


def run_work(row, selected, runner, assets, factual_input):
    raw = None
    if _preflight(row, assets)[0] == "ready":
        payload = request_payload(row, selected, assets, factual_input)
        raw = runner.run(row["id"], "work", SYSTEM, payload,
                         lambda value: validate_result(value, row, selected, assets, factual_input),
                         temperature=TEMPERATURE, max_tokens=MAX_TOKENS, max_attempts=MAX_ATTEMPTS)
    record = canonical_record(row, selected, assets, factual_input, raw)
    _write_fixed(Path(runner.output) / "stages" / row["id"] / "work_record.json", record)
    return record


def work_context(record, assets):
    work = copy.deepcopy(record["work"])
    if work:
        original = {t["task_id"]: t for t in assets["catalogue"]["groups"][record["occupation_code"]]["tasks"]}
        work["tasks"] = [{**task, "task": original[task["task_id"]]["task"],
                          "computer_based": original[task["task_id"]]["computer_based"]} for task in work["tasks"]]
    return {"version": VERSION, "status": record["status"], "origin": record["origin"],
            "occupation_code": record["occupation_code"], "work_record_sha256": digest(record), "work": work,
            "meaning": "Arbetsdetaljer är fasta modellantaganden för denna fiktiva person, inte SCB-observationer. "
                       "Behåll roll, verksamhet och uppgifternas betydelse. Alla uppgifter behöver inte berättas. "
                       "Null betyder att detaljerat arbete inte är fastställt, aldrig att personen är arbetslös."}


def load_catalogue(path=DEFAULT_CATALOGUE):
    path = Path(path)
    groups, task_ids = {}, set()
    if path.suffix == ".parquet":
        flat = pq.read_table(path).to_pylist()
        for row in flat:
            code = row["occupation_code"]
            entry = groups.setdefault(code, {"occupation_code": code, "occupation": row["occupation"], "tasks": []})
            if entry["occupation"] != row["occupation"]:
                raise ValueError("Conflicting catalogue occupation labels")
            entry["tasks"].append({k: row[k] for k in ("task_id", "task", "computer_based", "tools", "output")})
    else:
        rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
        groups = {}
        for row in rows:
            if row["occupation_code"] in groups:
                raise ValueError("Duplicate task catalogue occupation")
            groups[row["occupation_code"]] = row
    for code, entry in groups.items():
        if not re.fullmatch(r"\d{4}", code) or not entry.get("tasks"):
            raise ValueError("Invalid catalogue occupation")
        for task in entry["tasks"]:
            if (task.get("task_id") in task_ids or not str(task.get("task_id", "")).startswith(code + "-") or
                    task.get("computer_based") not in COMPUTER or not task.get("task") or
                    not task.get("output") or not isinstance(task.get("tools"), list)):
                raise ValueError("Invalid or duplicate catalogue task")
            task_ids.add(task["task_id"])
    source_path = path.with_suffix(".source.json")
    source = read_json(source_path) if source_path.exists() else None
    if source and source.get("sha256") != file_hash(path):
        raise ValueError("Task catalogue differs from its source receipt")
    return {"groups": groups, "sha256": file_hash(path), "source": source,
            "path": str(path), "task_count": len(task_ids)}


def established_occupation(profile):
    base = profile["base"]
    code, label = base.get("occupation_code"), base.get("occupation")
    if bool(code) != bool(label) or (code and (not isinstance(code, str) or not re.fullmatch(r"\d{4}", code))):
        raise ValueError(profile["id"] + ": inconsistent structured occupation")
    if code and base.get("employment_status") != "anställd":
        raise ValueError(profile["id"] + ": current occupation lacks established employee status")
    return code


def validate_work(work, code, catalogue):
    if code not in catalogue["groups"]:
        raise ValueError("Established occupation is absent from the original task catalogue: " + str(code))
    if not isinstance(work, dict) or set(work) != {"job_title", "workplace", "seniority", "tasks", "tools"}:
        raise ValueError("Invalid work-profile schema")
    if any(not isinstance(work[k], str) or len(work[k].strip()) < 3 for k in ("job_title", "workplace")):
        raise ValueError("Missing work-profile title or workplace")
    if work["seniority"] not in SENIORITY:
        raise ValueError("work.seniority must be one of: " + ", ".join(SENIORITY))
    if not isinstance(work["tools"], list):
        raise ValueError("work.tools must be a list of 2–8 nonempty strings")
    if not 2 <= len(work["tools"]) <= 8:
        raise ValueError(f"work.tools must contain 2–8 entries; received {len(work['tools'])}")
    if not all(isinstance(v, str) and v.strip() for v in work["tools"]):
        raise ValueError("Every work.tools entry must be a nonempty string")
    tasks = work["tasks"]
    allowed = {t["task_id"] for t in catalogue["groups"][code]["tasks"]}
    if not isinstance(tasks, list) or not 4 <= len(tasks) <= 7:
        raise ValueError("A work profile needs 4–7 original catalogue tasks")
    ids = []
    for task in tasks:
        if (set(task) != {"task_id", "share_percent", "detail"} or task["task_id"] not in allowed or
                type(task["share_percent"]) is not int or not 1 <= task["share_percent"] <= 100 or
                not isinstance(task["detail"], str) or not task["detail"].strip()):
            raise ValueError("Invalid work task, occupation mismatch or share")
        ids.append(task["task_id"])
    if len(ids) != len(set(ids)) or sum(t["share_percent"] for t in tasks) != 100:
        raise ValueError("Work tasks must be unique and weekly shares must total 100")
