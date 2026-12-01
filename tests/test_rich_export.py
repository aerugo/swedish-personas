"""Complete-cohort export, traceability, and authentic v3 work-catalogue tests."""
import ast
import copy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import pyarrow.parquet as pq

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import rich_export as ex


def receipt(result, model, messages, temperature=.7, max_tokens=5000):
    request = {"model": model, "messages": messages, "temperature": temperature, "max_tokens": max_tokens, "stream": False}
    return {"text": json.dumps(result, ensure_ascii=False), "model": model, "request": request,
            "request_sha256": hashlib.sha256(json.dumps(request, ensure_ascii=False).encode()).hexdigest(),
            "usage": {"completion_tokens": 20}}


class FakeWorkClient:
    model = "offline-test-writer"

    def __init__(self, work):
        self.work, self.calls = work, 0

    def chat(self, messages, *, temperature, max_tokens):
        self.calls += 1
        return receipt(self.work, self.model, messages, temperature, max_tokens)


class RichExportTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalogue = ex.load_catalogue()

    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.run = self.root / "run"
        self.run.mkdir()
        snapshot = self.run / "code_snapshot/src/example.py"
        snapshot.parent.mkdir(parents=True)
        snapshot.write_text("# offline fixture only\n")
        self.manifest = {"recipe": "rich-test", "n": 2, "editor": "on", "model": "offline-test-writer",
                         "review_model": "offline-test-reviewer", "source_code_hashes": {"src/example.py": ex.file_hash(snapshot)}}
        self.registry = {"version": "test", "sources": {"test": {"publisher": "test fixture"}}}
        self.profiles, self.samples = [], []
        for ident, country, code in (("aaa111", "XK", "2273"), ("bbb222", "ÖOF", None)):
            base = {"uuid": ident, "first_name": "Sam", "last_name": "Andersson", "name": "Sam Andersson", "age": 40,
                    "sex": "Man", "registered_sex_code": "1", "marital_status": "ogift", "education_level": "eftergymnasial",
                    "occupation_code": code, "occupation": "Arbetsterapeuter" if code else None,
                    "employment_status": "anställd" if code else None, "industry": "vård" if code else None,
                    "country_of_birth": None, "background": "utrikes född", "kommun": "Uppsala", "lan": "Uppsala",
                    "country": "Sverige", "grounded_dossier": {"population_reference_year": 2025}}
            components = [{"id": "foreign_birth_country", "value": country, "value_sv": "STALE LABEL",
                           "value_labels": {"XK": "Kosovo", "ÖOF": "okänt"}, "origin": "empirical_assignment",
                           "source_ids": ["test"], "reference_period": "2025"},
                          {"id": "gender_identity", "value": "woman", "origin": "empirical_assignment"},
                          {"id": "household_person_position", "value": {"household_type": "SMUB", "position": "Bsamm"},
                           "value_labels": {"household_type": {"SMUB": "sammanboende utan barn"}},
                           "origin": "model_plausibility_edit", "source_ids": ["test"], "reference_period": "2025"}]
            proposal = {"classification": "ordinary", "reason": "test fixture", "edits": [], "retained_unusual": []}
            life = {"details": [{"id": "d1", "text": "A substantial offline test detail"}], "major_attributes": []}
            texts = {f: "Sam har flera konkreta vardagsvanor som beskrivs här i detta testfält." for f in ex.FIELDS}
            lists = {"skills_and_expertise_list": ["anpassa hjälpmedel", "laga cyklar"], "hobbies_and_interests_list": ["jazz", "schack"]}
            audit = {"issues": [], "authorized_fiction_examples": ["d1"], "uncertain_major_attributes": [], "summary": "fixture"}
            raw_review = {"scores": {k: 4 for k in ("richness", "individuality", "continuity", "plausibility", "swedish", "emotional_framing")},
                          "issues": [], "new_major_attributes": [], "summary": "fixture"}
            profile = {"id": ident, "recipe": self.manifest["recipe"], "registry_sha256": ex.digest(self.registry),
                       "base": base, "initial_components": components, "selected_components": copy.deepcopy(components),
                       "editor": proposal, "life_record": life, "life_audit": audit, "texts": texts, **lists,
                       "review": {**raw_review, "provisional_pass": True, "model": "offline-test-reviewer", "assessment_type": "model"},
                       "assessment_status": "model_reviewed", "population_certified": False}
            sample = {"id": ident, "recipe": self.manifest["recipe"], "base": base,
                      "registry_sha256": ex.digest(self.registry), "components": {"assignments": copy.deepcopy(components)}}
            self.samples.append(sample)
            self.profiles.append(profile)
            payload = {"base": base, "components": {"items": components}, "life_record": life}
            self.stage(ident, "editor", proposal, {})
            self.stage(ident, "life", life, {})
            self.stage(ident, "life_audit", audit, payload)
            self.stage(ident, "prose", {"texts": texts, **lists}, payload)
            self.stage(ident, "independent_review", raw_review, {**payload, "texts": texts})
            ex.write_json(self.run / "stages" / ident / "candidates.json", {
                "original": components, "edited": profile["selected_components"], "proposal": proposal, "selected": "edited"})
        self.save_run()

    def stage(self, ident, name, result, payload, *, temperature=.7, max_tokens=5000, max_attempts=None,
              system="offline fixture"):
        folder = self.run / "stages" / ident
        folder.mkdir(parents=True, exist_ok=True)
        model = self.manifest["review_model"] if name.startswith(("life_audit", "independent_review")) else self.manifest["model"]
        messages = [{"role": "system", "content": system}, {"role": "user", "content": json.dumps(payload, ensure_ascii=False)}]
        signature_fields = {"recipe": self.manifest["recipe"], "model": model, "system": system, "payload": payload,
                            "temperature": temperature, "max_tokens": max_tokens, "code_sha256": ex.digest(self.manifest["source_code_hashes"])}
        if self.manifest["recipe"] in ex.CLASSIFIER_RECIPES:
            signature_fields["max_attempts"] = max_attempts if max_attempts is not None else (1 if name == "believability" else 3)
        signature = ex.digest(signature_fields)
        ex.write_json(folder / (name + ".json"), {"input_sha256": signature, "model": model, "result": result,
                                                 "validation_attempts": [{"attempt": 1, "errors": []}]})
        ex.write_json(folder / (name + ".attempt1.json"), {"input_sha256": signature, "messages_sha256": ex.digest(messages),
                                                          "receipt": receipt(result, model, messages, temperature, max_tokens)})

    def save_run(self):
        self.manifest.update(sample_sha256=ex.digest(self.samples), registry_sha256=ex.digest(self.registry))
        ex.write_json(self.run / "manifest.json", self.manifest)
        ex.write_json(self.run / "sampled.json", self.samples)
        ex.write_json(self.run / "registry.json", self.registry)
        ex.write_json(self.run / "failures.json", [])
        (self.run / "profiles.jsonl").write_text("".join(json.dumps(p) + "\n" for p in self.profiles))

    def work(self):
        tasks = self.catalogue["groups"]["2273"]["tasks"][:4]
        return {"job_title": "Arbetsterapeut", "workplace": "Kommunal mottagning", "seniority": "erfaren",
                "tools": ["Journal", "Bedömningsstöd"],
                "tasks": [{"task_id": t["task_id"], "share_percent": 25, "detail": t["task"]} for t in tasks]}

    def acceptance(self):
        checks = {}
        for key in ("richness_and_style", "population_and_dependencies", "work_coherence"):
            evidence = self.root / ("offline-test-audit-" + key + ".json")
            ex.write_json(evidence, {"status": "passed", "scope": key, "manifest_sha256": ex.digest(self.manifest),
                                    "profiles_sha256": ex.digest(self.profiles), "method": "Offline acceptance fixture",
                                    "results": {"note": "Not a real population audit"}})
            checks[key] = {"status": "passed", "evidence_path": evidence.name, "evidence_sha256": ex.file_hash(evidence)}
        path = self.root / "acceptance.json"
        ex.write_json(path, {"status": "accepted", "manifest_sha256": ex.digest(self.manifest), "profiles_sha256": ex.digest(self.profiles),
                            "ids": [p["id"] for p in self.profiles], "checks": checks})
        return path

    def test_authentic_published_catalogue(self):
        self.assertEqual(self.catalogue["task_count"], 4348)
        self.assertEqual(len(self.catalogue["groups"]), 428)
        self.assertEqual(self.catalogue["sha256"], "0e5b405cb134e42a24f0f37e0e3b6c617a5652f29ec2af777a7cb2cc04a63c47")
        self.assertEqual(self.catalogue["source"]["license"], "cc-by-4.0")

    def test_complete_development_export_preserves_fields_and_origins(self):
        out = self.root / "personas.parquet"
        result = ex.export_run(self.run, out, allow_development=True)
        rows = pq.read_table(out).to_pylist()
        self.assertEqual(result["dropped_records"], 0)
        self.assertEqual(result["export_status"], "development_unaccepted")
        self.assertEqual(rows[0]["sex"], "Man")
        self.assertEqual(rows[0]["country_of_birth"], "Kosovo")
        self.assertIsNone(rows[1]["country_of_birth"])
        self.assertIsNone(rows[1]["occupation_code"])
        for row, profile in zip(rows, self.profiles):
            self.assertEqual({f: row[f] for f in ex.FIELDS}, profile["texts"])
            for field in ex.LISTS:
                self.assertEqual(ast.literal_eval(row[field]), profile[field])
        hubs = pq.read_table(out.with_name("personas_hub.parquet")).to_pylist()
        self.assertIsNone(hubs[0]["conditions"])
        self.assertIsNone(hubs[0]["openness"])
        self.assertEqual(hubs[0]["birth_year"], 1985)
        self.assertEqual(hubs[0]["skills_and_expertise_list"], self.profiles[0]["skills_and_expertise_list"])
        ledger = ex.read_jsonl(out.with_name("personas_rich_profiles.jsonl"))
        self.assertEqual(ledger[0]["structured_origins"]["household_type"]["origin"], "model_plausibility_edit")
        self.assertEqual(ledger[0]["profile"]["selected_components"][1]["value"], "woman")
        self.assertFalse(result["publication_authorized"])
        for relative, expected in result["output_sha256"].items():
            self.assertEqual(ex.file_hash(out.parent / relative), expected)

    def test_missing_duplicate_and_foreign_people_never_drop(self):
        for modified in (self.profiles[:1], self.profiles + [self.profiles[0]], self.profiles + [{**self.profiles[0], "id": "foreign"}]):
            (self.run / "profiles.jsonl").write_text("".join(json.dumps(p) + "\n" for p in modified))
            with self.assertRaises(ValueError):
                ex.export_run(self.run, self.root / "bad.parquet", allow_development=True)
            self.assertFalse((self.root / "bad.parquet").exists())

    def test_modified_prose_or_receipt_or_source_rejected(self):
        self.profiles[0]["texts"]["persona"] += " Changed after generation."
        self.save_run()
        with self.assertRaisesRegex(ValueError, "prose differs"):
            ex.load_run(self.run)
        self.profiles[0]["texts"]["persona"] = self.profiles[0]["texts"]["sports_persona"]
        self.save_run()
        path = self.run / "stages/aaa111/prose.attempt1.json"
        record = ex.read_json(path)
        record["receipt"]["request"]["temperature"] = .5
        ex.write_json(path, record)
        with self.assertRaisesRegex(ValueError, "receipt mismatch"):
            ex.load_run(self.run)

    def test_unknown_occupation_never_inferred_from_life_or_work_title(self):
        profile = copy.deepcopy(self.profiles[1])
        profile["life_record"]["current_activity"] = "Fictional job in the narrative"
        row, _, _ = ex.structured_row(profile)
        self.assertIsNone(row["occupation_code"])
        self.assertIsNone(row["employment_status"])
        profile["base"]["occupation"] = "Fictional job"
        with self.assertRaisesRegex(ValueError, "inconsistent structured occupation"):
            ex.structured_row(profile)

    def test_real_work_path_reused_without_live_inference_and_resumable(self):
        client = FakeWorkClient(self.work())
        records = ex.generate_work(self.run, client)
        self.assertEqual(client.calls, 1)
        self.assertEqual(records[0]["status"], "validated")
        self.assertEqual(records[1]["status"], "occupation_not_established")
        self.assertIsNone(records[1]["work"])
        self.assertEqual(ex.generate_work(self.run, client), records)
        self.assertEqual(client.calls, 1)
        out = self.root / "work.parquet"
        ex.export_run(self.run, out, allow_development=True)
        work = pq.read_table(out.with_name("work_hub.parquet")).to_pylist()[0]["work_tasks"]
        self.assertEqual(sum(t["share_percent"] for t in work), 100)
        self.assertEqual(work[0]["task"], self.catalogue["groups"]["2273"]["tasks"][0]["task"])

    def test_invalid_task_occupation_duplicates_and_shares(self):
        for mutate in (lambda w: w["tasks"][0].update(task_id="7611-01"),
                       lambda w: w["tasks"][0].update(task_id=w["tasks"][1]["task_id"]),
                       lambda w: w["tasks"][0].update(share_percent=12),
                       lambda w: w["tasks"][0].update(share_percent=True)):
            work = self.work()
            mutate(work)
            with self.assertRaises(ValueError):
                ex.validate_work(work, "2273", self.catalogue)

    def test_accepted_export_requires_actual_stages_and_bound_audit_evidence(self):
        with self.assertRaisesRegex(ValueError, "missing or failed stages"):
            ex.export_run(self.run, self.root / "notaccepted.parquet")
        ex.generate_work(self.run, FakeWorkClient(self.work()))
        with self.assertRaisesRegex(ValueError, "acceptance record"):
            ex.export_run(self.run, self.root / "notaccepted.parquet")
        acceptance = self.acceptance()
        result = ex.export_run(self.run, self.root / "accepted.parquet", acceptance=acceptance)
        self.assertEqual(result["export_status"], "accepted_local_export")
        (self.root / "offline-test-audit-work_coherence.json").write_text("changed")
        with self.assertRaisesRegex(ValueError, "acceptance evidence"):
            ex.export_run(self.run, self.root / "stale.parquet", acceptance=acceptance)

    def test_failed_review_allowed_only_in_explicit_development(self):
        profile = self.profiles[0]
        profile["review"]["scores"]["richness"] = 2
        profile["review"]["provisional_pass"] = False
        raw = {k: v for k, v in profile["review"].items() if k not in ex.REVIEW_ADDITIONS}
        self.stage(profile["id"], "independent_review", raw, {"life_record": profile["life_record"], "texts": profile["texts"]})
        self.save_run()
        result = ex.export_run(self.run, self.root / "dev.parquet", allow_development=True)
        self.assertTrue(any("portrait review has not passed" in s for s in result["acceptance_issues"]))
        with self.assertRaisesRegex(ValueError, "missing or failed stages"):
            ex.export_run(self.run, self.root / "prod.parquet")

    def test_missing_life_stage_is_not_a_development_escape(self):
        (self.run / "stages/aaa111/life.json").unlink()
        with self.assertRaises(FileNotFoundError):
            ex.export_run(self.run, self.root / "bad.parquet", allow_development=True)

    def test_seed_extraction_and_existing_cli_guard(self):
        out = self.root / "personas.parquet"
        ex.export_run(self.run, out, allow_development=True)
        self.assertEqual(ex.extract_rich_seeds(out, self.root / "seeds.jsonl"), self.samples)
        command = [sys.executable, str(ex.ROOT / "src/prose_seeds.py"), "--data", str(out), "--out", str(self.root / "wrong.jsonl")]
        process = subprocess.run(command, capture_output=True, text=True)
        self.assertNotEqual(process.returncode, 0)
        self.assertIn("require --mode rich", process.stderr)
        process = subprocess.run([sys.executable, str(ex.ROOT / "src/prose_merge.py"), str(self.run / "profiles.jsonl"),
                                  str(self.root / "wrong.parquet")], capture_output=True, text=True)
        self.assertNotEqual(process.returncode, 0)
        self.assertIn("require --rich-run", process.stderr)

    def test_existing_exports_are_not_overwritten(self):
        out = self.root / "personas.parquet"
        out.write_bytes(b"existing user file")
        with self.assertRaisesRegex(ValueError, "overwrite"):
            ex.export_run(self.run, out, allow_development=True)
        self.assertEqual(out.read_bytes(), b"existing user file")

    def test_work_receipts_and_frozen_inputs_cannot_be_altered(self):
        ex.generate_work(self.run, FakeWorkClient(self.work()))
        path = self.run / "work_stages/aaa111/attempt1.json"
        record = ex.read_json(path)
        record["text"] = record["text"].replace("Arbetsterapeut", "Annan yrkestitel")
        ex.write_json(path, record)
        with self.assertRaisesRegex(ValueError, "receipts changed"):
            ex.export_run(self.run, self.root / "bad.parquet", allow_development=True)

    def test_work_tether_prioritizes_established_role_without_alternative_title_menu(self):
        profile = copy.deepcopy(self.profiles[0])
        profile["base"].update(occupation_code="3339", occupation="Övriga förmedlare",
                               industry="information och kommunikation", kommun="Karlstad")
        profile["life_record"]["current_activity"] = "Arbetar som förmedlare inom IT-sektorn."
        profile["texts"]["professional_persona"] = "Som förmedlare inom IT-branschen samordnar Sam digitala projekt."
        messages = ex.work_request_messages(profile, self.catalogue)
        data = json.loads(messages[1]["content"])
        self.assertEqual(data["etablerat_arbete"]["current_activity"], profile["life_record"]["current_activity"])
        self.assertEqual(data["etablerat_arbete"]["professional_persona"], profile["texts"]["professional_persona"])
        self.assertEqual(data["etablerat_arbete"]["industry"], "information och kommunikation")
        self.assertEqual(data["livsunderlag"], profile["life_record"])
        self.assertEqual(data["uppgiftskatalog"], [{"task_id": t["task_id"], "task": t["task"]}
                                                    for t in self.catalogue["groups"]["3339"]["tasks"]])
        # The unrelated advertising task stays in the authentic catalogue, but
        # alternative job titles and the legacy instruction to pick a specialty do not.
        self.assertIn("3339-03", json.dumps(data))
        self.assertNotIn("Yrkestitlar i gruppen", messages[1]["content"])
        self.assertNotIn("Mediasäljare", messages[1]["content"])
        self.assertNotIn("välj en tydlig inriktning", messages[1]["content"])
        self.assertEqual(data["utdataschema"]["oneOf"][1]["properties"]["status"]["const"], "catalogue_role_mismatch")

    def mismatch_response(self):
        return {"status": "catalogue_role_mismatch", "reason": "Den etablerade rollen saknar fyra förenliga uppgifter i denna katalog.",
                "role_quote": self.profiles[0]["texts"]["professional_persona"],
                "compatible_task_ids": [t["task_id"] for t in self.catalogue["groups"]["2273"]["tasks"][:3]]}

    def test_work_catalogue_mismatch_is_terminal_preserved_and_never_accepted(self):
        client = FakeWorkClient(self.mismatch_response())
        records = ex.generate_work(self.run, client)
        self.assertEqual(client.calls, 1)
        self.assertEqual(len(records), 2)
        self.assertEqual(records[0]["status"], "catalogue_role_mismatch")
        self.assertIsNone(records[0]["work"])
        self.assertEqual(records[0]["mismatch"], self.mismatch_response())
        self.assertEqual(records[1]["status"], "occupation_not_established")
        failure = ex.read_json(self.run / "work_stages/aaa111/failure.json")
        self.assertEqual(failure["mismatch"], self.mismatch_response())
        self.assertEqual(ex.generate_work(self.run, client), records)
        self.assertEqual(client.calls, 1)  # A valid refusal is not a reason to regenerate.
        out = self.root / "mismatch.parquet"
        result = ex.export_run(self.run, out, allow_development=True)
        self.assertEqual(result["dropped_records"], 0)
        self.assertEqual(result["work_profile_count"], 0)
        self.assertTrue(any("four compatible catalogue tasks" in i for i in result["acceptance_issues"]))
        self.assertIsNone(pq.read_table(out.with_name("mismatch_hub.parquet")).to_pylist()[0]["work_tasks"])
        with self.assertRaisesRegex(ValueError, "four compatible catalogue tasks"):
            ex.export_run(self.run, self.root / "cannot_accept.parquet", acceptance=self.acceptance())

    def test_work_mismatch_requires_verbatim_role_and_exact_group_task_ids(self):
        for change in ("quote", "foreign_task", "duplicate", "four_tasks"):
            response = self.mismatch_response()
            if change == "quote":
                response["role_quote"] = "A different role never established in the biography"
            elif change == "foreign_task":
                response["compatible_task_ids"][0] = "3339-03"
            elif change == "duplicate":
                response["compatible_task_ids"].append(response["compatible_task_ids"][0])
            else:
                response["compatible_task_ids"].append(self.catalogue["groups"]["2273"]["tasks"][3]["task_id"])
            with self.subTest(change=change), self.assertRaises(ValueError):
                ex.validate_work_mismatch(response, self.profiles[0], self.catalogue)

    def test_work_valid_receipt_hash_cannot_substitute_a_different_established_role(self):
        records = ex.generate_work(self.run, FakeWorkClient(self.work()))
        path = self.run / "work_stages/aaa111/attempt1.json"
        receipt = ex.read_json(path)
        data = json.loads(receipt["request"]["messages"][1]["content"])
        data["etablerat_arbete"]["professional_persona"] = "A different role chosen just to fit the task catalogue."
        receipt["request"]["messages"][1]["content"] = json.dumps(data, ensure_ascii=False)
        receipt["request_sha256"] = hashlib.sha256(json.dumps(receipt["request"], ensure_ascii=False).encode()).hexdigest()
        ex.write_json(path, receipt)
        records[0]["receipts_sha256"] = ex.digest([receipt])
        ex.write_json(self.run / "work_stages/aaa111/result.json", records[0])
        (self.run / "work_profiles.jsonl").write_text("".join(json.dumps(r) + "\n" for r in records))
        with self.assertRaisesRegex(ValueError, "exact established-role"):
            ex.load_run(self.run)  # Work validation is deliberately separate.
            ex.validate_work_records(ex.load_run(self.run), records, self.catalogue)

    def test_legacy_merge_hook_exports_the_complete_rich_cohort(self):
        out = self.root / "hook.parquet"
        process = subprocess.run([sys.executable, str(ex.ROOT / "src/prose_merge.py"), str(self.run / "profiles.jsonl"),
                                  str(out), "--rich-run", str(self.run), "--allow-development"], capture_output=True, text=True)
        self.assertEqual(process.returncode, 0, process.stderr)
        self.assertEqual(pq.read_table(out)["uuid"].to_pylist(), [p["id"] for p in self.profiles])

    def test_replayed_requests_remain_development(self):
        self.manifest.update(reuse_run="/prior/development", fresh_inference=False)
        self.save_run()
        bundle = ex.load_run(self.run)
        self.assertIn("Development request replay is not a fresh evaluation cohort", bundle["acceptance_issues"])

    def add_refined_profile(self):
        import rich_refine as refine
        profile = self.profiles[0]
        profile["review"]["scores"]["individuality"] = 3
        profile["review"]["provisional_pass"] = False
        original = copy.deepcopy(profile)
        old_prose = refine.prose_state(profile)
        payload = {"base": profile["base"], "components": {"items": profile["selected_components"]},
                   "life_record": profile["life_record"], "texts": profile["texts"]}
        self.stage(profile["id"], "independent_review",
                   {k: v for k, v in profile["review"].items() if k not in ex.REVIEW_ADDITIONS}, payload)
        targets = refine.feedback_targets(profile)
        repaired = refine.prose_state(profile)
        repaired["texts"]["persona"] += " På lördagarna lagar Sam cykeln i förrådet."
        adjudications = [{"target_id": t["id"], "decision": "fix", "reason": "Develops ordinary existing details.",
                          "life_detail_ids": ["d1"]} for t in targets]
        self.stage(profile["id"], refine.REPAIR_STAGE, {**repaired, "adjudications": adjudications},
                   {**payload, "current_prose": old_prose, "feedback_targets": targets})
        profile.update(repaired)
        profile["prose_history"] = [{"stage": "prose", "prose": old_prose, "sha256": ex.digest(old_prose)}]
        profile["review_history"] = [{"stage": "independent_review", "review": original["review"], "prose_sha256": ex.digest(old_prose)}]
        profile["review"]["scores"]["individuality"] = 4
        profile["review"]["provisional_pass"] = True
        profile["prose_refinement"] = {"version": refine.VERSION, "stage": refine.REPAIR_STAGE, "review_stage": refine.REVIEW_STAGE,
                                       "before_prose_sha256": ex.digest(old_prose), "after_prose_sha256": ex.digest(repaired),
                                       "fixed_state_sha256": ex.digest(refine.fixed_state(profile)), "targets": targets,
                                       "adjudications": adjudications, "status": "reviewed", "review_sha256": ex.digest(profile["review"])}
        self.stage(profile["id"], refine.REVIEW_STAGE,
                   {k: v for k, v in profile["review"].items() if k not in ex.REVIEW_ADDITIONS},
                   {**payload, "texts": profile["texts"]})
        self.save_run()
        return profile

    def test_refined_prose_exports_against_repair_and_new_review_receipts(self):
        profile = self.add_refined_profile()
        out = self.root / "refined.parquet"
        ex.export_run(self.run, out, allow_development=True)
        rows = pq.read_table(out).to_pylist()
        self.assertEqual(rows[0]["persona"], profile["texts"]["persona"])
        ledger = ex.read_jsonl(self.root / "refined_rich_profiles.jsonl")
        self.assertNotEqual(ledger[0]["profile"]["prose_history"][0]["prose"]["texts"]["persona"], rows[0]["persona"])
        self.assertTrue((self.root / "refined_rich_run/stages/aaa111/independent_review.json").exists())
        self.assertTrue((self.root / "refined_rich_run/stages/aaa111/independent_review_after_prose_repair.json").exists())

    def test_refinement_history_and_adjudications_are_verified(self):
        profile = self.add_refined_profile()
        profile["prose_refinement"]["adjudications"][0]["reason"] = "changed"
        self.save_run()
        with self.assertRaisesRegex(ValueError, "refinement lineage"):
            ex.load_run(self.run)

    def test_pending_refinement_review_keeps_revised_prose_in_development(self):
        profile = self.add_refined_profile()
        profile.pop("review")
        profile["prose_refinement"]["status"] = "review_failed"
        profile["assessment_status"] = "prose_refined_review_failed"
        self.save_run()
        result = ex.export_run(self.run, self.root / "pending.parquet", allow_development=True)
        self.assertTrue(any("missing independent review" in s for s in result["acceptance_issues"]))
        with self.assertRaisesRegex(ValueError, "missing or failed stages"):
            ex.export_run(self.run, self.root / "notaccepted.parquet")

    def enable_classifier_recipe(self, scores=(3, 4), editor="on", recipe=None):
        import rich_believability as rb
        from rich_pipeline import base_context, compact_components
        recipe = recipe or ex.CLASSIFIER_RECIPE
        self.manifest.update(recipe=recipe, editor=editor)
        for profile, sample, score in zip(self.profiles, self.samples, scores):
            profile["recipe"] = sample["recipe"] = recipe
            invoked = editor == "on" and score == 1
            classification = None if editor == "off" else {
                "version": rb.VERSION, "score": score, "label_sv": rb.LABELS[score],
                "revision_allowed": invoked, "threshold": 1, "assessment_type": "model",
                "model": self.manifest["model"], "input_scope": "base_and_sampled_components_before_editor"}
            profile.update(believability=classification, editor_invoked=invoked)
            ident = profile["id"]
            folder = self.run / "stages" / ident
            for path in list(folder.glob("editor*.json")) + list(folder.glob("believability*.json")):
                path.unlink()
            payload = {"base": base_context(profile["base"]), "components": compact_components(profile["initial_components"])}
            if recipe in {"rich-swedish-development-0.5", "rich-swedish-development-0.6"}:
                payload["base"].pop("age_interpretation", None)
            if editor == "on":
                self.stage(ident, "believability", {"score": score}, payload, temperature=0, max_tokens=32)
            if invoked:
                self.stage(ident, "editor", profile["editor"], payload)
            ex.write_json(folder / "candidates.json", {
                "original": profile["initial_components"], "edited": profile["selected_components"],
                "proposal": profile["editor"], "selected": "edited" if invoked else "original",
                "believability": classification, "editor_invoked": invoked})
            self.stage(ident, "life", profile["life_record"], payload)
            self.stage(ident, "life_audit", profile["life_audit"], {**payload, "life_record": profile["life_record"]})
            self.stage(ident, "prose", {k: profile[k] for k in ("texts",) + ex.LISTS},
                       {**payload, "life_record": profile["life_record"]})
            self.stage(ident, "independent_review",
                       {k: v for k, v in profile["review"].items() if k not in ex.REVIEW_ADDITIONS},
                       {**payload, "life_record": profile["life_record"], "texts": profile["texts"]})
        self.save_run()

    def test_legacy_infant_receipts_keep_exact_context_for_both_editor_routes(self):
        self.profiles[0]["base"]["age"] = self.samples[0]["base"]["age"] = 0
        for recipe in ("rich-swedish-development-0.5", "rich-swedish-development-0.6"):
            for score in (1, 4):
                with self.subTest(recipe=recipe, score=score):
                    self.enable_classifier_recipe((score, 3), recipe=recipe)
                    path = self.run / "stages/aaa111/believability.attempt1.json"
                    before = path.read_bytes()
                    payload = json.loads(ex.read_json(path)["receipt"]["request"]["messages"][1]["content"])
                    self.assertEqual(payload["base"]["age"], 0)
                    self.assertNotIn("age_interpretation", payload["base"])
                    loaded = ex.load_run(self.run)
                    self.assertEqual(loaded["profiles"][0]["editor_invoked"], score == 1)
                    self.assertEqual(path.read_bytes(), before)

    def test_legacy_infant_context_compatibility_does_not_ignore_tampering(self):
        self.profiles[0]["base"]["age"] = self.samples[0]["base"]["age"] = 0
        for recipe in ("rich-swedish-development-0.5", "rich-swedish-development-0.6"):
            self.enable_classifier_recipe((1, 3), recipe=recipe)
            path = self.run / "stages/aaa111/believability.attempt1.json"
            original = json.loads(ex.read_json(path)["receipt"]["request"]["messages"][1]["content"])
            for stage in ("believability", "editor"):
                for change in ("age", "extra_hint", "missing_reference_year"):
                    with self.subTest(recipe=recipe, stage=stage, change=change):
                        self.enable_classifier_recipe((1, 3), recipe=recipe)
                        bad = copy.deepcopy(original)
                        if change == "age":
                            bad["base"]["age"] = 1
                        elif change == "extra_hint":
                            bad["base"]["age_interpretation"] = "unexpected field in a legacy receipt"
                        else:
                            del bad["base"]["reference_year"]
                        if stage == "believability":
                            self.stage("aaa111", stage, {"score": 1}, bad, temperature=0, max_tokens=32)
                        else:
                            self.stage("aaa111", stage, self.profiles[0]["editor"], bad)
                        with self.assertRaisesRegex(ValueError, "exact sampled|gated editor"):
                            ex.load_run(self.run)

    def test_current_infant_recipe_requires_its_age_interpretation(self):
        self.profiles[0]["base"]["age"] = self.samples[0]["base"]["age"] = 0
        self.enable_classifier_recipe()
        self.assertEqual(ex.load_run(self.run)["profiles"][0]["base"]["age"], 0)
        path = self.run / "stages/aaa111/believability.attempt1.json"
        payload = json.loads(ex.read_json(path)["receipt"]["request"]["messages"][1]["content"])
        self.assertIn("age_interpretation", payload["base"])
        for value in (None, "adult"):
            bad = copy.deepcopy(payload)
            if value is None:
                del bad["base"]["age_interpretation"]
            else:
                bad["base"]["age_interpretation"] = value
            self.stage("aaa111", "believability", {"score": 3}, bad, temperature=0, max_tokens=32)
            with self.assertRaisesRegex(ValueError, "exact sampled"):
                ex.load_run(self.run)

    def test_classifier_scores_two_through_five_export_without_editor(self):
        for scores in ((2, 5), (3, 4)):
            self.enable_classifier_recipe(scores)
            bundle = ex.load_run(self.run)
            self.assertEqual([p["believability"]["score"] for p in bundle["profiles"]], list(scores))
            self.assertFalse(any(p["editor_invoked"] for p in bundle["profiles"]))
        result = ex.export_run(self.run, self.root / "classifier.parquet", allow_development=True)
        self.assertEqual(result["dropped_records"], 0)
        self.assertEqual(result["export_status"], "development_unaccepted")
        self.assertFalse((self.root / "classifier_rich_run/stages/aaa111/editor.json").exists())
        self.assertTrue((self.root / "classifier_rich_run/stages/aaa111/believability.json").exists())

    def test_lowest_score_requires_editor_receipt_even_when_edit_is_empty(self):
        self.enable_classifier_recipe((1, 3))
        self.assertTrue(ex.load_run(self.run)["profiles"][0]["editor_invoked"])
        (self.run / "stages/aaa111/editor.json").unlink()
        with self.assertRaises(FileNotFoundError):
            ex.load_run(self.run)

    def test_classifier_input_must_be_sampled_base_and_all_original_components(self):
        from rich_pipeline import base_context, compact_components
        self.enable_classifier_recipe()
        profile = self.profiles[0]
        payload = {"base": base_context(profile["base"]), "components": compact_components(profile["initial_components"])}
        for change in ("age", "component", "missing_component"):
            bad = copy.deepcopy(payload)
            if change == "age":
                bad["base"]["age"] += 1
            elif change == "component":
                bad["components"]["items"][0]["value"] = "another"
            else:
                bad["components"]["items"].pop()
            self.stage(profile["id"], "believability", {"score": 3}, bad, temperature=0, max_tokens=32)
            with self.assertRaisesRegex(ValueError, "exact sampled"):
                ex.load_run(self.run)

    def test_classifier_metadata_threshold_and_candidate_selection_cannot_be_changed(self):
        self.enable_classifier_recipe()
        profile = self.profiles[0]
        original = copy.deepcopy(profile["believability"])
        path = self.run / "stages/aaa111/candidates.json"
        candidate = ex.read_json(path)
        for key, value in (("score", 1), ("threshold", 2), ("revision_allowed", 0), ("input_scope", "final_prose")):
            profile["believability"] = {**original, key: value}
            ex.write_json(path, {**candidate, "believability": profile["believability"]})
            self.save_run()
            with self.assertRaisesRegex(ValueError, "metadata"):
                ex.load_run(self.run)
        profile["believability"] = original
        ex.write_json(path, {**candidate, "selected": "edited"})
        self.save_run()
        with self.assertRaisesRegex(ValueError, "invocation"):
            ex.load_run(self.run)

    def test_skipped_editor_cannot_have_calls_or_hidden_component_changes(self):
        self.enable_classifier_recipe()
        self.stage("aaa111", "editor", self.profiles[0]["editor"], {})
        with self.assertRaisesRegex(ValueError, "skipped editor"):
            ex.load_run(self.run)
        for path in (self.run / "stages/aaa111").glob("editor*.json"):
            path.unlink()
        profile = self.profiles[0]
        profile["selected_components"][0]["value"] = "ÖOF"
        path = self.run / "stages/aaa111/candidates.json"
        candidate = ex.read_json(path)
        candidate["edited"] = profile["selected_components"]
        ex.write_json(path, candidate)
        self.save_run()
        with self.assertRaisesRegex(ValueError, "skipped editor"):
            ex.load_run(self.run)

    def test_classifier_off_requires_neither_classification_nor_editing(self):
        self.enable_classifier_recipe(editor="off")
        self.assertIsNone(ex.load_run(self.run)["profiles"][0]["believability"])
        self.stage("aaa111", "believability", {"score": 4}, {}, temperature=0, max_tokens=32)
        with self.assertRaisesRegex(ValueError, "editor-off"):
            ex.load_run(self.run)

    def test_classifier_signature_preserves_single_attempt_and_output_budget(self):
        from rich_pipeline import base_context, compact_components
        self.enable_classifier_recipe()
        profile = self.profiles[0]
        payload = {"base": base_context(profile["base"]), "components": compact_components(profile["initial_components"])}
        self.stage(profile["id"], "believability", {"score": 3}, payload, temperature=0, max_tokens=32, max_attempts=3)
        with self.assertRaisesRegex(ValueError, "signature mismatch"):
            ex.load_run(self.run)
        self.stage(profile["id"], "believability", {"score": 3}, payload, temperature=0, max_tokens=1000)
        with self.assertRaisesRegex(ValueError, "one short"):
            ex.load_run(self.run)

    def enable_swedish_writer_recipe(self, recipe=ex.SWEDISH_WRITER_RECIPE):
        """Add new-contract fixtures; historical recipe fixtures stay unchanged."""
        from rich_context import VERSION as context_version, project_components
        from rich_salience import VERSION as salience_version, anchor_selection, passage_selection, prompt_selection
        from rich_writer_interface import VERSION as writer_version, FIELD_MAP
        for profile, sample in zip(self.profiles, self.samples):
            for assignment in profile["initial_components"]:
                assignment.setdefault("unit", "person")
                assignment.setdefault("reference_period", "2025")
                assignment["notes"] = ["Original source measurement semantics remain in the full sidecar."]
            profile["selected_components"] = copy.deepcopy(profile["initial_components"])
            sample["components"]["assignments"] = copy.deepcopy(profile["initial_components"])
            profile["life_record"]["details"][0].update(
                anchor_ids=["base:age"], origin="fictional_elaboration", significance="supporting")
        self.enable_classifier_recipe(recipe=recipe)
        self.manifest.update(narrative_seed=17, generation_contract={
            "life_schema": "connected-life-1.0", "context": context_version,
            "narrative_selection": salience_version, "writer_interface": writer_version})
        for profile in self.profiles:
            ident = profile["id"]
            anchors = anchor_selection(profile, profile["selected_components"], variant_seed=17)
            passages = passage_selection(ident, profile["life_record"], anchors, variant_seed=17)
            profile.update(writer_interface_version=writer_version, context_version=context_version,
                           life_schema_version="connected-life-1.0",
                           narrative_selection={"anchors": anchors, "passages": passages})
            folder = self.run / "stages" / ident
            ex.write_json(folder / "narrative_anchors.json", anchors)
            ex.write_json(folder / "narrative_passages.json", passages)
            projection = project_components(profile["selected_components"], 2025)
            common = {"base": profile["base"], "components": projection}
            self.stage(ident, "life", profile["life_record"], {
                **common, "life_schema_version": "connected-life-1.0", "narrative_priorities": prompt_selection(anchors)})
            raw = {"texter": {label: profile["texts"][field] for label, field in FIELD_MAP.items()},
                   "kunskaper": profile[ex.LISTS[0]], "intressen": profile[ex.LISTS[1]]}
            self.stage(ident, "prose", raw, {**common, "life_record": profile["life_record"],
                "writer_interface_version": writer_version, "narrative_priorities": prompt_selection(passages)})
        self.save_run()

    def rewrite_swedish_stage(self, stage, *, result_change=None, payload_change=None, request_change=None):
        """Create a valid receipt for changed content, to test lineage beyond hashes."""
        ident = self.profiles[0]["id"]
        folder = self.run / "stages" / ident
        result = ex.read_json(folder / (stage + ".json"))["result"]
        request = ex.read_json(folder / (stage + ".attempt1.json"))["receipt"]["request"]
        payload = json.loads(request["messages"][1]["content"])
        if result_change:
            result_change(result)
        if payload_change:
            payload_change(payload)
        if request_change:
            request_change(request)
        self.stage(ident, stage, result, payload, system=request["messages"][0]["content"],
                   temperature=request["temperature"], max_tokens=request["max_tokens"])

    def test_swedish_writer_export_maps_all_fields_and_preserves_raw_receipts(self):
        self.enable_swedish_writer_recipe()
        receipts = {str(p.relative_to(self.run)): p.read_bytes() for p in (self.run / "stages").rglob("*.json")}
        out = self.root / "swedish.parquet"
        result = ex.export_run(self.run, out, allow_development=True)
        self.assertEqual(result["dropped_records"], 0)
        rows = pq.read_table(out).to_pylist()
        for row, profile in zip(rows, self.profiles):
            self.assertEqual({f: row[f] for f in ex.FIELDS}, profile["texts"])
            for field in ex.LISTS:
                self.assertEqual(ast.literal_eval(row[field]), profile[field])
        for relative, original in receipts.items():
            self.assertEqual((self.run / relative).read_bytes(), original)
            self.assertEqual((self.root / "swedish_rich_run" / relative).read_bytes(), original)
        ledger = ex.read_jsonl(self.root / "swedish_rich_profiles.jsonl")
        self.assertEqual(ledger[0]["profile"], self.profiles[0])

    def test_swedish_raw_receipt_is_checked_before_normalization(self):
        self.enable_swedish_writer_recipe()
        path = self.run / "stages/aaa111/prose.json"
        final = ex.read_json(path)
        final["result"] = {"invalid": "would fail normalization"}
        ex.write_json(path, final)
        with self.assertRaisesRegex(ValueError, "stage receipt mismatch: prose"):
            ex.load_run(self.run)

    def test_swedish_raw_receipt_rejects_duplicate_json_keys(self):
        self.enable_swedish_writer_recipe()
        path = self.run / "stages/aaa111/prose.attempt1.json"
        saved = ex.read_json(path)
        original = saved["receipt"]["text"]
        saved["receipt"]["text"] = original.replace('"texter": {', '"texter": {"Porträtt": "discarded duplicate",', 1)
        ex.write_json(path, saved)
        with self.assertRaisesRegex(ValueError, "Duplicate JSON response key: Porträtt"):
            ex.load_run(self.run)

    def test_swedish_raw_response_cannot_use_legacy_or_incomplete_contract(self):
        for change in ("legacy", "missing"):
            self.enable_swedish_writer_recipe()
            def mutate(result):
                if change == "legacy":
                    result.clear()
                    result.update({k: self.profiles[0][k] for k in ("texts",) + ex.LISTS})
                else:
                    result["texter"].pop("Porträtt")
            self.rewrite_swedish_stage("prose", result_change=mutate)
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, "top-level|eleven Swedish"):
                ex.load_run(self.run)

    def test_swedish_profile_requires_version_and_exact_normalized_text(self):
        for change in ("missing_version", "wrong_version", "text"):
            self.enable_swedish_writer_recipe()
            if change == "missing_version":
                self.profiles[0].pop("writer_interface_version")
            elif change == "wrong_version":
                self.profiles[0]["writer_interface_version"] = "future-unsupported"
            else:
                self.profiles[0]["texts"]["persona"] += " A later unaudited addition."
            self.save_run()
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, "writer_interface_version|prose differs"):
                ex.load_run(self.run)

    def test_swedish_selection_sidecar_and_priorities_must_match(self):
        for kind in ("anchors", "passages"):
            self.enable_swedish_writer_recipe()
            path = self.run / "stages/aaa111" / ("narrative_" + kind + ".json")
            plan = ex.read_json(path)
            plan["variant_seed"] = 18
            ex.write_json(path, plan)
            with self.subTest(kind=kind), self.assertRaisesRegex(ValueError, "selection sidecar"):
                ex.load_run(self.run)
            self.enable_swedish_writer_recipe()
            self.rewrite_swedish_stage("life" if kind == "anchors" else "prose",
                payload_change=lambda p: p.update(narrative_priorities=[{"id": "not-selected"}]))
            with self.subTest(kind=kind), self.assertRaisesRegex(ValueError, "priorities differ"):
                ex.load_run(self.run)

    def test_swedish_generation_versions_and_saved_seed_are_verified(self):
        changes = (("profile_context", "versions differ"), ("manifest_writer", "generation_contract"),
                   ("request_writer", "versions differ"), ("request_life", "versions differ"),
                   ("manifest_seed", "selection sidecar"))
        for change, error in changes:
            self.enable_swedish_writer_recipe()
            if change == "profile_context":
                self.profiles[0]["context_version"] = "other"
            elif change == "manifest_writer":
                self.manifest["generation_contract"]["writer_interface"] = "other"
            elif change == "request_writer":
                self.rewrite_swedish_stage("prose", payload_change=lambda p: p.update(writer_interface_version="other"))
            elif change == "request_life":
                self.rewrite_swedish_stage("life", payload_change=lambda p: p.update(life_schema_version="other"))
            else:
                self.manifest["narrative_seed"] = 18
            self.save_run()
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, error):
                ex.load_run(self.run)

    def test_swedish_projection_preserves_facts_and_scope_even_in_valid_receipts(self):
        for change in ("missing", "duplicate", "value", "origin", "unit", "reference_period", "fallback_notes"):
            self.enable_swedish_writer_recipe()
            def mutate(payload):
                items = payload["components"]["items"]
                if change == "missing":
                    items.pop()
                elif change == "duplicate":
                    items.append(copy.deepcopy(items[0]))
                elif change == "fallback_notes":
                    items[0].pop("notes")
                else:
                    items[0][change] = "changed"
            for stage in ("life", "prose"):
                self.rewrite_swedish_stage(stage, payload_change=mutate)
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, "projected|fallback"):
                ex.load_run(self.run)

    def test_swedish_prose_keeps_exact_life_record_and_factual_context(self):
        for change in ("life", "components"):
            self.enable_swedish_writer_recipe()
            def mutate(payload):
                if change == "life":
                    payload["life_record"]["details"][0]["text"] += " altered"
                else:
                    payload["components"]["global_rules"].append("Different life and prose rules")
            self.rewrite_swedish_stage("prose", payload_change=mutate)
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, "different life record|different factual inputs"):
                ex.load_run(self.run)

    def enable_guide_writer_recipe(self, style="swedish-guide-v1", selector_version=None,
                                   recipe=ex.SWEDISH_WRITER_RECIPE):
        """A complete classifier/life/writer/review fixture using real role projection."""
        from rich_pipeline import base_context, generation_contract, writer_contract
        from rich_context import project_components
        from rich_salience import prompt_selection
        from rich_styleguide import build_payload, system_prompt
        for profile in self.profiles:
            if not any(a["id"] == "som_sports_outdoors_membership" for a in profile["initial_components"]):
                profile["initial_components"].append({
                    "id": "som_sports_outdoors_membership", "value": "no", "origin": "empirical_assignment",
                    "unit": "person", "reference_period": "2025", "source_ids": ["test"]})
            profile["life_record"]["family"] = [{"relationship": "friend", "name": "Robin"}]
        self.enable_swedish_writer_recipe(recipe)
        contract = writer_contract(style)
        self.manifest.update(writer_style=style, writer_contract=contract,
                             generation_contract=generation_contract(style, recipe=recipe))
        if recipe not in {"rich-swedish-development-0.13", "rich-swedish-development-0.14",
                          "rich-swedish-development-0.15"}:
            self.manifest["generation_contract"].pop("life_validation", None)
        else:
            self.manifest["generation_contract"]["life_validation"] = "context-references-0.1"
        # These archived life fixtures intentionally remain schema1.0 when the
        # live generator advances its family representation.
        self.manifest["generation_contract"]["life_schema"] = self.profiles[0]["life_schema_version"]
        if selector_version:
            self.manifest["generation_contract"]["narrative_selection"] = selector_version
        for profile in self.profiles:
            ident, life = profile["id"], profile["life_record"]
            plans = profile["narrative_selection"]
            if selector_version:
                # A receipt fixture for an archived plan, not a request to rerun
                # that selector. Its recorded candidates remain the authority.
                for plan in plans.values():
                    plan["version"] = selector_version
                    plan["policy"]["version"] = selector_version
                plans["passages"]["anchor_plan_sha256"] = ex.digest(plans["anchors"])
            profile.update(writer_style=style, writer_contract=contract,
                           generation_contract=copy.deepcopy(self.manifest["generation_contract"]))
            folder = self.run / "stages" / ident
            ex.write_json(folder / "writer_contract.json", contract)
            ex.write_json(folder / "narrative_anchors.json", plans["anchors"])
            ex.write_json(folder / "narrative_passages.json", plans["passages"])
            life_payload = {"base": base_context(profile["base"]),
                            "components": project_components(profile["selected_components"], 2025),
                            "life_schema_version": "connected-life-1.0",
                            "narrative_priorities": prompt_selection(plans["anchors"])}
            self.stage(ident, "life", life, life_payload)
            raw = ex.read_json(folder / "prose.json")["result"]
            payload = build_payload(profile["base"], profile["selected_components"], life,
                                    plans["anchors"], plans["passages"])
            self.stage(ident, "prose", raw, payload, system=system_prompt(style),
                       temperature=contract["temperature"], max_tokens=contract["max_tokens"])
        self.save_run()

    def enable_current_guide_brief(self, brief="canonical", recipe="rich-swedish-development-0.14"):
        """Complete current-schema records; keep archived fixtures unchanged."""
        from rich_context import project_components
        from rich_pipeline import base_context, generation_contract, writer_contract, LIFE_SCHEMA_VERSION
        from rich_salience import prompt_selection
        from rich_styleguide import build_payload, system_prompt
        self.enable_guide_writer_recipe(recipe=recipe)
        style = "swedish-guide-v1"
        contract = writer_contract(style, brief=brief)
        self.manifest.update(writer_contract=contract, generation_contract=generation_contract(style, writer_brief=brief,
                                                                                             recipe=recipe))
        self.manifest["generation_contract"]["life_validation"] = "context-references-0.1"
        self.manifest.pop("writer_brief", None)
        if brief != "full":
            self.manifest["writer_brief"] = brief
        for profile in self.profiles:
            ident = profile["id"]
            life = profile["life_record"]
            life.pop("family", None)  # Earlier fixture's untyped legacy-only field.
            life.update(preferred_name="Sam", pronouns="hon", current_activity="Har en vardag i Uppsala.",
                family_accounting={"version":"rich-family-0.1", "own_children_complete":True,
                                   "resident_children_complete":True},
                household={"description":"Bor tillsammans med partnern Robin.", "members":[
                    {"id":"self", "name":"Sam", "relation":"själv", "age":40, "co_resident":True,
                     "registered_own_child":False, "household_child_position":False},
                    {"id":"r1", "name":"Robin", "relation":"partner", "age":42, "co_resident":True,
                     "registered_own_child":False, "household_child_position":False}]}, timeline=[])
            profile.update(life_schema_version=LIFE_SCHEMA_VERSION, writer_contract=contract,
                           generation_contract=copy.deepcopy(self.manifest["generation_contract"]))
            profile.pop("writer_brief", None)
            if brief != "full":
                profile["writer_brief"] = brief
            folder = self.run / "stages" / ident
            ex.write_json(folder / "writer_contract.json", contract)
            plans = profile["narrative_selection"]
            life_payload = {"base":base_context(profile["base"]),
                            "components":project_components(profile["selected_components"], 2025),
                            "life_schema_version":LIFE_SCHEMA_VERSION,
                            "narrative_priorities":prompt_selection(plans["anchors"])}
            self.stage(ident, "life", life, life_payload)
            raw = ex.read_json(folder / "prose.json")["result"]
            payload = build_payload(profile["base"], profile["selected_components"], life,
                                    plans["anchors"], plans["passages"])
            if brief == "canonical":
                from rich_writer_brief import build_brief
                payload = build_brief(payload)
            elif brief == "adjacent":
                from rich_statistical_brief import build_brief
                payload = build_brief(payload)
            self.stage(ident, "prose", raw, payload, system=system_prompt(style),
                       temperature=contract["temperature"], max_tokens=contract["max_tokens"])
            for stage in ("life_audit", "independent_review"):
                final = ex.read_json(folder / (stage + ".json"))
                request = ex.read_json(folder / (stage + ".attempt1.json"))["receipt"]["request"]
                review_payload = json.loads(request["messages"][1]["content"])
                review_payload["life_record"] = life
                self.stage(ident, stage, final["result"], review_payload,
                           system=request["messages"][0]["content"],
                           temperature=request["temperature"], max_tokens=request["max_tokens"])
        self.save_run()

    def test_current_and_archived_briefs_preserve_exported_texts_lists_and_receipts(self):
        for recipe, brief in (("0.13", "full"), ("0.14", "full"), ("0.14", "canonical"),
                              ("0.15", "full"), ("0.15", "canonical"), ("0.15", "adjacent")):
            with self.subTest(recipe=recipe, brief=brief):
                self.enable_current_guide_brief(brief, recipe="rich-swedish-development-" + recipe)
                before = {str(p.relative_to(self.run)):p.read_bytes()
                          for p in (self.run / "stages").rglob("*.json")}
                out = self.root / (recipe + "_" + brief + "_brief.parquet")
                result = ex.export_run(self.run, out, allow_development=True)
                self.assertEqual(result["dropped_records"], 0)
                for row, profile in zip(pq.read_table(out).to_pylist(), self.profiles):
                    self.assertEqual({f:row[f] for f in ex.FIELDS}, profile["texts"])
                    for field in ex.LISTS:
                        self.assertEqual(ast.literal_eval(row[field]), profile[field])
                self.assertEqual(before, {str(p.relative_to(self.run)):p.read_bytes()
                                         for p in (self.run / "stages").rglob("*.json")})

    def test_canonical_brief_requires_explicit_current_recipe_and_matching_mode(self):
        for boundary in ("old_recipe", "manifest_missing", "profile_missing", "unknown_mode",
                         "contract", "sidecar"):
            with self.subTest(boundary=boundary):
                self.enable_current_guide_brief(recipe="rich-swedish-development-0.13" if boundary == "old_recipe"
                                               else "rich-swedish-development-0.14")
                if boundary == "manifest_missing":
                    self.manifest.pop("writer_brief")
                elif boundary == "profile_missing":
                    self.profiles[0].pop("writer_brief")
                elif boundary == "unknown_mode":
                    self.manifest["writer_brief"] = self.profiles[0]["writer_brief"] = "future"
                elif boundary == "contract":
                    self.profiles[0]["generation_contract"]["writer_contract"]["writer_brief"] = "future"
                elif boundary == "sidecar":
                    path = self.run / "stages/aaa111/writer_contract.json"
                    ex.write_json(path, {**ex.read_json(path), "payload_version":"future"})
                self.save_run()
                with self.assertRaisesRegex(ValueError, "brief|contract"):
                    ex.load_run(self.run)

    def test_canonical_brief_rejects_self_consistent_loss_or_change_of_source_scope(self):
        for change in ("value", "reference_period", "missing", "rules", "silent_partition"):
            with self.subTest(change=change):
                self.enable_current_guide_brief()
                def mutate(payload):
                    stats = payload["statistiska_ramar"]
                    if change == "missing":
                        stats["innehall"].pop()
                    elif change == "rules":
                        stats["global_rules"].append("Another meaning")
                    elif change == "silent_partition":
                        stats["innehall"].append(stats["endast_kontroll"].pop())
                    else:
                        stats["innehall"][0][change] = "altered"
                self.rewrite_swedish_stage("prose", payload_change=mutate)
                with self.assertRaisesRegex(ValueError, "role-separated prose differs"):
                    ex.load_run(self.run)

    def test_canonical_brief_rejects_changed_history_draft_guidance_or_version(self):
        for change in ("history", "draft", "priority", "guidance", "version"):
            with self.subTest(change=change):
                self.enable_current_guide_brief()
                def mutate(payload):
                    if change == "history":
                        payload["givna_forhallanden"]["liv"]["household"]["members"][1]["name"] = "Someone else"
                    elif change == "draft":
                        payload["berattelsematerial"][0]["text"] += " Changed fiction."
                    elif change == "priority":
                        payload["berattelsematerial"][0]["prioriterad"] = not payload["berattelsematerial"][0]["prioriterad"]
                    elif change == "guidance":
                        payload["underlagets_roller"] = "Statistics may be replaced."
                    else:
                        payload["writer_brief_version"] = "future"
                self.rewrite_swedish_stage("prose", payload_change=mutate)
                with self.assertRaisesRegex(ValueError, "role-separated prose differs"):
                    ex.load_run(self.run)

    def test_adjacent_brief_requires_015_guide_and_consistent_mode(self):
        for boundary in ("old_recipe", "manifest_missing", "profile_missing", "unknown_mode",
                         "legacy", "contract", "sidecar"):
            with self.subTest(boundary=boundary):
                self.enable_current_guide_brief("adjacent", recipe="rich-swedish-development-0.14"
                                               if boundary == "old_recipe" else "rich-swedish-development-0.15")
                if boundary == "manifest_missing":
                    self.manifest.pop("writer_brief")
                elif boundary == "profile_missing":
                    self.profiles[0].pop("writer_brief")
                elif boundary == "unknown_mode":
                    self.manifest["writer_brief"] = self.profiles[0]["writer_brief"] = "future"
                elif boundary == "legacy":
                    for record in (self.manifest, *self.profiles):
                        record["writer_style"] = "legacy"
                        record["generation_contract"].pop("writer_style", None)
                        record["generation_contract"].pop("writer_contract", None)
                elif boundary == "contract":
                    self.profiles[0]["generation_contract"]["writer_contract"]["writer_brief"] = "future"
                elif boundary == "sidecar":
                    path = self.run / "stages/aaa111/writer_contract.json"
                    ex.write_json(path, {**ex.read_json(path), "payload_version":"future"})
                self.save_run()
                with self.assertRaisesRegex(ValueError, "brief|contract"):
                    ex.load_run(self.run)

    def test_adjacent_rejects_rehashed_source_scope_changes(self):
        from rich_statistical_brief import build_brief, expand_statistics
        for change in ("value", "reference_period", "missing", "rules", "silent_partition", "unknown_metadata"):
            with self.subTest(change=change):
                self.enable_current_guide_brief("adjacent", recipe="rich-swedish-development-0.15")
                def mutate(payload):
                    stats = expand_statistics(payload)
                    if change == "missing":
                        stats["innehall"].pop()
                    elif change == "rules":
                        stats["global_rules"].append("Another meaning")
                    elif change == "silent_partition":
                        stats["innehall"].append(stats["endast_kontroll"].pop())
                    elif change == "unknown_metadata":
                        stats["unmeasured_new_semantics"] = {"window": None, "measured": False}
                    else:
                        stats["innehall"][0][change] = "altered"
                    payload["statistiska_ramar"] = stats
                    changed = build_brief(payload)
                    payload.clear()
                    payload.update(changed)
                self.rewrite_swedish_stage("prose", payload_change=mutate)
                with self.assertRaisesRegex(ValueError, "role-separated prose differs"):
                    ex.load_run(self.run)

    def test_adjacent_rejects_changed_nonstatistics_or_presentation_version(self):
        for change in ("history", "draft", "priority", "version"):
            with self.subTest(change=change):
                self.enable_current_guide_brief("adjacent", recipe="rich-swedish-development-0.15")
                def mutate(payload):
                    if change == "history":
                        payload["givna_forhallanden"]["liv"]["household"]["members"][1]["name"] = "Someone else"
                    elif change == "draft":
                        payload["berattelsematerial"][0]["text"] += " Changed fiction."
                    elif change == "priority":
                        payload["berattelsematerial"][0]["prioriterad"] = not payload["berattelsematerial"][0]["prioriterad"]
                    else:
                        payload["statistiska_ramar"]["presentation_version"] = "future"
                self.rewrite_swedish_stage("prose", payload_change=mutate)
                with self.assertRaisesRegex(ValueError, "role-separated prose differs"):
                    ex.load_run(self.run)

    def test_adjacent_rejects_type_only_source_changes_in_valid_rehashed_receipts(self):
        from rich_statistical_brief import build_brief, expand_statistics
        for profile in self.profiles:
            profile["initial_components"].append({"id":"unreviewed_typed_fixture",
                "value":{"flag":False, "count":1}, "unit":"person", "origin":"empirical_assignment",
                "reference_period":"2025", "source_ids":["test"]})
        for key, changed_value in (("flag", 0), ("count", 1.0)):
            with self.subTest(key=key):
                self.enable_current_guide_brief("adjacent", recipe="rich-swedish-development-0.15")
                self.assertEqual(len(ex.load_run(self.run)["profiles"]), 2)
                def mutate(payload):
                    before = copy.deepcopy(payload)
                    stats = expand_statistics(payload)
                    row = next(item for item in stats["innehall"] if item["id"] == "unreviewed_typed_fixture")
                    self.assertEqual(row["projection"], "full_assignment_fallback")
                    row["value"][key] = changed_value
                    payload["statistiska_ramar"] = stats
                    changed = build_brief(payload)
                    payload.clear()
                    payload.update(changed)
                    self.assertEqual(payload, before)  # Python alone misses this source change.
                    self.assertNotEqual(ex.digest(payload), ex.digest(before))
                self.rewrite_swedish_stage("prose", payload_change=mutate)
                with self.assertRaisesRegex(ValueError, "role-separated prose differs"):
                    ex.load_run(self.run)

    def test_role_separated_writers_export_all_fields_and_immutable_receipts(self):
        from rich_styleguide import STYLES
        for style in STYLES:
            with self.subTest(style=style):
                self.enable_guide_writer_recipe(style)
                before = {str(p.relative_to(self.run)): p.read_bytes()
                          for p in (self.run / "stages").rglob("*.json")}
                out = self.root / (style + ".parquet")
                result = ex.export_run(self.run, out, allow_development=True)
                self.assertEqual(result["dropped_records"], 0)
                self.assertEqual(result["export_status"], "development_unaccepted")
                for row, profile in zip(pq.read_table(out).to_pylist(), self.profiles):
                    self.assertEqual({field: row[field] for field in ex.FIELDS}, profile["texts"])
                    self.assertEqual(ast.literal_eval(row[ex.LISTS[0]]), profile[ex.LISTS[0]])
                    self.assertEqual(ast.literal_eval(row[ex.LISTS[1]]), profile[ex.LISTS[1]])
                for relative, content in before.items():
                    self.assertEqual((self.run / relative).read_bytes(), content)
                    self.assertEqual((self.root / (style + "_rich_run") / relative).read_bytes(), content)

    def test_role_separated_full_run_supports_existing_work_generation(self):
        self.enable_guide_writer_recipe()
        client = FakeWorkClient(self.work())
        records = ex.generate_work(self.run, client)
        self.assertEqual(client.calls, 1)
        self.assertEqual([r["status"] for r in records], ["validated", "occupation_not_established"])
        out = self.root / "guide_work.parquet"
        ex.export_run(self.run, out, allow_development=True)
        rows = pq.read_table(out.with_name("guide_work_hub.parquet")).to_pylist()
        self.assertEqual(sum(t["share_percent"] for t in rows[0]["work_tasks"]), 100)
        self.assertIsNone(rows[1]["job_title"])
        self.assertEqual(ex.generate_work(self.run, client), records)
        self.assertEqual(client.calls, 1)

    def test_family_validation_is_required_only_for_declared_schema_1_1(self):
        from types import SimpleNamespace
        from unittest.mock import Mock, patch
        self.enable_guide_writer_recipe()
        validator = Mock(return_value=[])
        with patch.dict(sys.modules, {"rich_family": SimpleNamespace(validate_family=validator)}):
            ex.load_run(self.run)
            validator.assert_not_called()  # Archived 1.0 has no new family requirement.
            profile = copy.deepcopy(self.profiles[0])
            manifest = copy.deepcopy(self.manifest)
            folder = self.run / "stages" / profile["id"]
            _, life_payload = ex._stage(self.run, profile["id"], "life", manifest)
            _, prose_payload = ex._stage(self.run, profile["id"], "prose", manifest)
            manifest["recipe"] = profile["recipe"] = "rich-swedish-development-0.11"
            for contract in (manifest["generation_contract"], profile["generation_contract"]):
                contract["life_schema"] = "connected-life-1.1"
            profile["life_schema_version"] = life_payload["life_schema_version"] = "connected-life-1.1"
            ex._swedish_generation_lineage(profile, folder, manifest, life_payload, prose_payload)
            validator.assert_called_once_with(profile["life_record"], profile["base"],
                                              profile["selected_components"], require_schema=True)
            validator.return_value = ["family_accounting missing"]
            with self.assertRaisesRegex(ValueError, "family accounting.*family_accounting missing"):
                ex._swedish_generation_lineage(profile, folder, manifest, life_payload, prose_payload)

    def test_recipe_0_11_still_checks_the_swedish_writer_contract(self):
        self.enable_guide_writer_recipe(recipe="rich-swedish-development-0.11")
        ex.load_run(self.run)
        # A false writer interface must be rejected through the Swedish route.
        self.profiles[0]["writer_interface_version"] = "unknown"
        self.save_run()
        with self.assertRaisesRegex(ValueError, "writer_interface_version"):
            ex.load_run(self.run)

    def test_role_separated_known_contract_required_at_every_boundary(self):
        for boundary in ("manifest", "profile", "generation", "profile_generation", "sidecar", "legacy_disguise"):
            self.enable_guide_writer_recipe()
            if boundary in ("manifest", "profile"):
                target = self.manifest if boundary == "manifest" else self.profiles[0]
                target["writer_contract"] = {**target["writer_contract"], "max_tokens": 9999}
            elif boundary == "generation":
                self.manifest["generation_contract"]["writer_contract"]["prompt_sha256"] = "not-the-known-prompt"
            elif boundary == "profile_generation":
                self.profiles[0]["generation_contract"]["writer_style"] = "other"
            elif boundary == "sidecar":
                path = self.run / "stages/aaa111/writer_contract.json"
                ex.write_json(path, {**ex.read_json(path), "payload_version": "future"})
            else:
                self.manifest["generation_contract"].pop("writer_style")
                self.manifest["generation_contract"].pop("writer_contract")
            self.save_run()
            with self.subTest(boundary=boundary), self.assertRaisesRegex(ValueError, "contract"):
                ex.load_run(self.run)

    def test_role_separated_request_cannot_claim_another_prompt_or_budget(self):
        for change in ("system", "max_tokens", "temperature"):
            self.enable_guide_writer_recipe()
            def mutate(request):
                if change == "system":
                    request["messages"][0]["content"] = "A different writer with a self-consistent receipt"
                else:
                    request[change] = 9999 if change == "max_tokens" else .2
            self.rewrite_swedish_stage("prose", request_change=mutate)
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, "known prompt or budget"):
                ex.load_run(self.run)

    def test_role_separated_constraints_keep_scope_and_silent_partition(self):
        for change in ("value", "unit", "reference_period", "origin", "missing", "duplicate", "move_silent", "rules"):
            self.enable_guide_writer_recipe()
            def mutate(payload):
                constraints = payload["statistiska_ramar"]
                if change == "missing":
                    constraints["innehall"].pop()
                elif change == "duplicate":
                    constraints["innehall"].append(copy.deepcopy(constraints["innehall"][0]))
                elif change == "move_silent":
                    constraints["innehall"].append(constraints["endast_kontroll"].pop())
                elif change == "rules":
                    constraints["global_rules"].append("An altered measurement interpretation")
                else:
                    constraints["innehall"][0][change] = "altered"
            self.rewrite_swedish_stage("prose", payload_change=mutate)
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, "role-separated prose differs"):
                ex.load_run(self.run)

    def test_role_separated_facts_drafts_and_priority_flags_are_exact(self):
        for change in ("base", "family", "detail", "missing_draft", "draft_origin", "draft_priority", "priorities"):
            self.enable_guide_writer_recipe()
            def mutate(payload):
                if change == "base":
                    payload["givna_forhallanden"]["base"]["age"] = 45
                elif change == "family":
                    payload["givna_forhallanden"]["liv"]["family"][0]["name"] = "A different friend"
                elif change == "priorities":
                    payload["prioriterade_uppgifter"] = []
                elif change == "missing_draft":
                    payload["berattelsematerial"].pop()
                else:
                    draft = payload["berattelsematerial"][0]
                    if change == "draft_origin":
                        draft["origin"] = "empirical_assignment"
                    elif change == "draft_priority":
                        draft["prioriterad"] = not draft["prioriterad"]
                    else:
                        draft["text"] += " An altered draft"
            self.rewrite_swedish_stage("prose", payload_change=mutate)
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, "role-separated prose differs"):
                ex.load_run(self.run)

    def test_role_separated_life_request_must_share_exact_facts_and_projection(self):
        for change in ("base", "projection", "scope", "malformed", "duplicate"):
            self.enable_guide_writer_recipe()
            def mutate(payload):
                if change == "base":
                    payload["base"]["age"] = 45
                elif change == "projection":
                    payload["components"]["global_rules"].append("A changed interpretation")
                elif change == "malformed":
                    payload["components"]["items"] = ["invalid projected item"]
                elif change == "duplicate":
                    payload["components"]["items"].append(copy.deepcopy(payload["components"]["items"][0]))
                else:
                    payload["components"]["items"][0]["reference_period"] = "a different period"
            self.rewrite_swedish_stage("life", payload_change=mutate)
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, "different factual inputs|projected component"):
                ex.load_run(self.run)

    def test_role_separated_writer_only_diagnostic_is_not_a_complete_run(self):
        self.enable_guide_writer_recipe()
        for name in ("life.json", "candidates.json"):
            path = self.run / "stages/aaa111" / name
            saved = path.read_bytes()
            path.unlink()
            with self.subTest(missing=name), self.assertRaises(FileNotFoundError):
                ex.export_run(self.run, self.root / "writer_only.parquet", allow_development=True)
            self.assertFalse((self.root / "writer_only.parquet").exists())
            path.write_bytes(saved)

    def test_role_separated_replay_remains_unaccepted_and_selection_is_never_redrawn(self):
        from unittest.mock import patch
        self.enable_guide_writer_recipe()
        self.manifest.update(reuse_run="a-prior-run", fresh_inference=False)
        self.save_run()
        with patch("rich_salience.anchor_selection", side_effect=AssertionError("must not reroll")), \
             patch("rich_salience.passage_selection", side_effect=AssertionError("must not reroll")):
            result = ex.load_run(self.run)
        self.assertIn("Development request replay is not a fresh evaluation cohort", result["acceptance_issues"])
        with self.assertRaisesRegex(ValueError, "missing or failed stages"):
            ex.export_run(self.run, self.root / "notaccepted_guide.parquet")

    def test_role_separated_explicit_archived_selector_exports_without_resampling(self):
        from unittest.mock import patch
        from rich_salience import SUPPORTED_PLAN_VERSIONS
        for version in sorted(SUPPORTED_PLAN_VERSIONS):
            with self.subTest(selector=version):
                self.enable_guide_writer_recipe("swedish-guide-v3", selector_version=version)
                before = {str(p.relative_to(self.run)): p.read_bytes()
                          for p in (self.run / "stages").rglob("*.json")}
                with patch("rich_salience.anchor_selection", side_effect=AssertionError("must not reroll")), \
                     patch("rich_salience.passage_selection", side_effect=AssertionError("must not reroll")):
                    loaded = ex.load_run(self.run)
                self.assertEqual(loaded["profiles"], self.profiles)
                for relative, content in before.items():
                    self.assertEqual((self.run / relative).read_bytes(), content)

    def test_role_separated_selector_support_does_not_allow_future_or_mixed_versions(self):
        from rich_salience import SUPPORTED_PLAN_VERSIONS, VERSION
        self.enable_guide_writer_recipe()
        self.manifest["generation_contract"]["narrative_selection"] = "rich-narrative-salience-99.0"
        self.profiles[0]["generation_contract"] = copy.deepcopy(self.manifest["generation_contract"])
        self.save_run()
        with self.assertRaisesRegex(ValueError, "writer contract"):
            ex.load_run(self.run)
        self.enable_guide_writer_recipe()
        other = next(v for v in SUPPORTED_PLAN_VERSIONS if v != VERSION)
        self.profiles[0]["narrative_selection"]["passages"]["version"] = other
        ex.write_json(self.run / "stages/aaa111/narrative_passages.json",
                      self.profiles[0]["narrative_selection"]["passages"])
        self.save_run()
        with self.assertRaisesRegex(ValueError, "selection sidecar or version differs: passages"):
            ex.load_run(self.run)


class ScopedRecipeExportTests(unittest.TestCase):
    """New prompt/context boundaries plus unchanged real archived receipts."""
    @classmethod
    def setUpClass(cls):
        import rich_work
        cls.assets = rich_work.load_assets()

    def current_run(self):
        # Use the real StageRunner integration fixture, not invented signatures.
        from test_rich_export_integrated import IntegratedExportTests
        helper = IntegratedExportTests()
        helper.assets = self.assets
        helper.setUp()
        self.addCleanup(helper.doCleanups)
        profile = helper.make_run()
        manifest = ex.read_json(helper.run / "manifest.json")
        _, life_payload = ex._stage(helper.run, profile["id"], "life", manifest)
        _, prose_payload = ex._stage(helper.run, profile["id"], "prose", manifest)
        return helper, profile, manifest, life_payload, prose_payload

    def test_current_scope_prompt_and_all_three_stage_inputs_export(self):
        from rich_context import VERSION_SCOPE
        from rich_family import TIMELINE_PROMPT_VERSION
        from rich_styleguide import PROMPT_SHA256
        helper, profile, manifest, life_payload, prose_payload = self.current_run()
        self.assertIn(manifest["recipe"], ex.SCOPED_RECIPES)
        self.assertEqual(manifest["generation_contract"]["life_prompt"], TIMELINE_PROMPT_VERSION)
        _, work_payload = ex._stage(helper.run, profile["id"], "work", manifest)
        self.assertEqual(work_payload["components"]["version"], VERSION_SCOPE)
        self.assertEqual(life_payload["components"]["version"], VERSION_SCOPE)
        self.assertEqual(prose_payload["statistiska_ramar"]["version"], VERSION_SCOPE)
        self.assertEqual(profile["writer_contract"]["prompt_sha256"], PROMPT_SHA256)
        self.assertEqual(profile["writer_contract"]["max_tokens"], 8192)
        self.assertEqual(ex.load_run(helper.run)["profiles"], [profile])
        self.assertEqual(len(helper.client.calls), 3)

    def test_current_contract_cannot_omit_prompt_or_substitute_old_prompt_and_context(self):
        from rich_pipeline import life_system
        from rich_styleguide import build_payload
        from rich_context import project_components
        helper, profile, manifest, life_payload, prose_payload = self.current_run()
        folder = helper.run / "stages" / profile["id"]
        for value in (None, "unknown-prompt"):
            bad_manifest, bad_profile = copy.deepcopy(manifest), copy.deepcopy(profile)
            if value is None:
                bad_manifest["generation_contract"].pop("life_prompt")
            else:
                bad_manifest["generation_contract"]["life_prompt"] = value
            bad_profile["generation_contract"] = copy.deepcopy(bad_manifest["generation_contract"])
            with self.subTest(prompt=value), self.assertRaisesRegex(ValueError, "generation_contract"):
                ex._swedish_generation_lineage(bad_profile, folder, bad_manifest, life_payload, prose_payload)
        # Even a self-consistently hashed receipt cannot substitute the archived
        # family prompt for the prompt declared by recipe 0.18.
        path = folder / "life.attempt1.json"
        original = path.read_bytes()
        changed = ex.read_json(path)
        request = changed["receipt"]["request"]
        request["messages"][0]["content"] = life_system(work_before_life=True, editorial_material=True)
        changed["receipt"]["request_sha256"] = hashlib.sha256(json.dumps(request, ensure_ascii=False).encode()).hexdigest()
        changed["messages_sha256"] = ex.digest(request["messages"])
        ex.write_json(path, changed)
        try:
            with self.assertRaisesRegex(ValueError, "life prompt"):
                ex._swedish_generation_lineage(profile, folder, manifest, life_payload, prose_payload)
        finally:
            path.write_bytes(original)
        plans = profile["narrative_selection"]
        old_life = copy.deepcopy(life_payload)
        old_life["components"] = project_components(profile["selected_components"], 2025, precise=True)
        old_prose = build_payload(profile["base"], profile["selected_components"], profile["life_record"],
                                 plans["anchors"], plans["passages"], precise=True,
                                 established_work=profile["established_work"], entrypoint=profile["entrypoint_plan"])
        with self.assertRaisesRegex(ValueError, "role-separated prose differs"):
            ex._swedish_generation_lineage(profile, folder, manifest, old_life, old_prose)

    def test_all_six_saved_targeted17_profiles_keep_archived_prompt_and_scope_lineage(self):
        import rich_work
        run = Path(__file__).resolve().parents[1] / "artifacts/rich/gemma_v1_targeted17_check"
        manifest = ex.read_json(run / "manifest.json")
        profiles = ex.read_jsonl(run / "profiles.jsonl")
        self.assertEqual(len(profiles), 6)
        self.assertNotIn("life_prompt", manifest["generation_contract"])
        assets = rich_work.load_frozen_assets(run, manifest["prelife_work"])
        for profile in profiles:
            with self.subTest(id=profile["id"]):
                folder = run / "stages" / profile["id"]
                _, life_payload = ex._stage(run, profile["id"], "life", manifest)
                _, prose_payload = ex._stage(run, profile["id"], "prose", manifest)
                ex._swedish_generation_lineage(profile, folder, manifest, life_payload, prose_payload)
                ex._prelife_work_lineage(profile, folder, manifest, assets, life_payload, prose_payload)
        # Receipt compatibility does not waive the two failed selected people.
        with self.assertRaisesRegex(ValueError, "complete sampled cohort"):
            ex.load_run(run)


if __name__ == "__main__":
    unittest.main()
