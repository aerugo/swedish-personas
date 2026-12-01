"""Public report links work without turning the repository into a web root."""
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from report_assets import resolve_public_asset, read_public_asset


NEW_READER_ROUTES = (
    'docs/EVIDENCE.md',
    'evidence/index.html',
    'evidence/properties.json',
    'docs/CODE_STRUCTURE.md',
    'docs/RELEASE_FINALIZATION.md',
    'docs/REVIEWING_V4.md',
    'config/release-v4.json',
    'config/population-api-evidence.schema.json',
    'experiments/archive/migration.json',
    'reports/release-v4/historical-findings-inputs/biography-review-at-assessment.json',
    'research/rich_personas/methods/writer_styleguide_sv_v1.txt',
    'scripts/render_pipeline_report.py',
    'src/rich_birth_chronology.py',
    'src/rich_identity.py',
    'src/rich_migration_joint.py',
    'src/rich_reliability.py',
    'src/rich_religious_practice.py',
)


class PopulationAssetTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name).resolve()
        self.frontend = self.root / "report_v4"
        self.frontend.mkdir()
        (self.frontend / "index.html").write_text("Public report")
        (self.root / "docs").mkdir()
        (self.root / "docs/RELEASE_NOTES_V4.md").write_text("Release notes")
        (self.root / "private.txt").write_text("Never public")

    def tearDown(self):
        self.temp.cleanup()

    def test_explicit_report_and_document_paths(self):
        for route in ("/", "/index.html", "/report_v4/index.html"):
            self.assertEqual(read_public_asset(route, self.frontend, self.root)[0], b"Public report")
        self.assertEqual(read_public_asset("/docs/RELEASE_NOTES_V4.md", self.frontend, self.root),
                         (b"Release notes", "text/plain; charset=utf-8"))
        self.assertIsNone(resolve_public_asset("/private.txt", self.frontend, self.root))

    def test_encoded_traversal_and_symlinks_fail_closed(self):
        for route in ("/../private.txt", "/%2e%2e/private.txt", "/%252e%252e/private.txt",
                      "/docs/../private.txt", "/docs%2f..%2fprivate.txt", "/docs\\..\\private.txt"):
            self.assertIsNone(resolve_public_asset(route, self.frontend, self.root))
        (self.frontend / "leak.txt").symlink_to(self.root / "private.txt")
        self.assertIsNone(resolve_public_asset("/leak.txt", self.frontend, self.root))
        (self.root / "docs/RELEASE_NOTES_V4.md").unlink()
        (self.root / "docs/RELEASE_NOTES_V4.md").symlink_to(self.root / "private.txt")
        self.assertIsNone(resolve_public_asset("/docs/RELEASE_NOTES_V4.md", self.frontend, self.root))

    def test_only_named_nested_release_evidence_is_public(self):
        for folder in ("ui-fixture", "browser-acceptance"):
            directory = self.root / "reports/release-v4" / folder
            directory.mkdir(parents=True)
            (directory / "checks.json").write_text('{"passed": true}')
            (directory / "private.json").write_text('{"secret": true}')
            route = "/reports/release-v4/" + folder + "/"
            self.assertEqual(read_public_asset(route + "checks.json", self.frontend, self.root)[0], b'{"passed": true}')
            self.assertIsNone(resolve_public_asset(route + "private.json", self.frontend, self.root))
            (directory / "checks.json").unlink()
            (directory / "checks.json").symlink_to(self.root / "private.txt")
            self.assertIsNone(resolve_public_asset(route + "checks.json", self.frontend, self.root))
        forbidden = self.root / "reports/release-v4/unlisted/checks.json"
        forbidden.parent.mkdir()
        forbidden.write_text("Never public")
        self.assertIsNone(resolve_public_asset("/reports/release-v4/unlisted/checks.json", self.frontend, self.root))


    def test_exact_new_reader_files_return_their_bytes_without_exposing_siblings(self):
        for name in NEW_READER_ROUTES:
            with self.subTest(name=name):
                path = self.root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                content = ("Reader fixture: " + name).encode()
                path.write_bytes(content)
                sibling = path.with_name(path.stem + ".private" + path.suffix)
                sibling.write_text("Not public")
                self.assertEqual(read_public_asset("/" + name, self.frontend, self.root)[0], content)
                self.assertIsNone(resolve_public_asset("/" + str(sibling.relative_to(self.root)), self.frontend, self.root))
                self.assertIsNone(resolve_public_asset("/" + str(path.parent.relative_to(self.root)) + "/", self.frontend, self.root))

    def test_new_named_evidence_rejects_file_and_parent_symlinks(self):
        config = self.root / "config/release-v4.json"
        config.parent.mkdir()
        config.symlink_to(self.root / "private.txt")
        self.assertIsNone(resolve_public_asset("/config/release-v4.json", self.frontend, self.root))
        actual = self.root / "private-research/rich_personas/methods"
        actual.mkdir(parents=True)
        (actual / "writer_styleguide_sv_v1.txt").write_text("Not public through a symlink")
        (self.root / "research").symlink_to(self.root / "private-research", target_is_directory=True)
        self.assertIsNone(resolve_public_asset("/research/rich_personas/methods/writer_styleguide_sv_v1.txt", self.frontend, self.root))

    def test_historical_transport_envelope_exposes_public_fields_only(self):
        relative = "artifacts/rich/gemma_current30_fresh20_verified/stages/person/prose.attempt1.json"
        path = self.root / relative
        path.parent.mkdir(parents=True)
        path.write_text(json.dumps({"receipt": {"text": "Final answer", "authorization": "secret",
            "request": {"messages": [], "private_transport_secret": "hidden"},
            "response": {"reasoning_content": "private reasoning"}}}))
        report = self.root / "reports/pipeline-anatomy-2026-11-30/report-data.json"
        report.parent.mkdir(parents=True)
        report.write_text(json.dumps({"documents": {"source": {"source": relative}}}))
        content, _ = read_public_asset("/" + relative, self.frontend, self.root)
        self.assertIn(b"Final answer", content)
        for secret in (b"secret", b"hidden", b"private reasoning"):
            self.assertNotIn(secret, content)

    def test_uncited_historical_replay_and_unrendered_template_stay_local(self):
        excluded = ["reports/pipeline-anatomy-2026-11-30/report-template.html"]
        for folder in ("pipeline-anatomy-2026-11-30", "name-family-birthplaces-2026-12-01", "review-2026-11-30"):
            excluded.extend((f"reports/{folder}/frozen-replay/src/rich_pipeline.py",
                f"reports/{folder}/frozen-replay/research/tokenizer/tokenizer.json",
                f"reports/{folder}/nested/frozen-replay/manifest.json"))
        for name in excluded:
            with self.subTest(name=name):
                path = self.root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text("Retained local reconstruction input")
                for route in ("/" + name, "/report_v4/" + name, "/" + name.replace("frozen-replay", "frozen%2dreplay")):
                    self.assertIsNone(resolve_public_asset(route, self.frontend, self.root))
                    self.assertIsNone(read_public_asset(route, self.frontend, self.root))
                self.assertEqual(path.read_text(), "Retained local reconstruction input")

    def test_only_cited_non_tokenizer_replay_files_are_public(self):
        directory = self.root / "reports/pipeline-anatomy-2026-11-30"
        directory.mkdir(parents=True)
        source = "reports/pipeline-anatomy-2026-11-30/frozen-replay/src/rich_pipeline.py"
        data = "frozen-replay/research/statistics.json"
        tokenizer = "frozen-replay/research/tokenizer/gemma4/tokenizer.json"
        (directory / "report-data.json").write_text(json.dumps({
            "documents": {"code/pipeline": {"source": source}},
            "source_files": [{"href": data}], "extra_input_files": [{"href": tokenizer}]}))
        for relative in (source, str(directory.relative_to(self.root)) + "/" + data,
                         str(directory.relative_to(self.root)) + "/" + tokenizer):
            path = self.root / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("Historical fixture")
        for relative in (source, str(directory.relative_to(self.root)) + "/" + data):
            self.assertEqual(read_public_asset("/" + relative, self.frontend, self.root)[0], b"Historical fixture")
        self.assertIsNone(resolve_public_asset("/reports/pipeline-anatomy-2026-11-30/" + tokenizer, self.frontend, self.root))
        (self.root / source).unlink()
        (self.root / source).symlink_to(self.root / "private.txt")
        self.assertIsNone(resolve_public_asset("/" + source, self.frontend, self.root))

    def test_historical_rendered_reports_and_exact_requests_remain_public(self):
        routes = ("reports/pipeline-anatomy-2026-11-30/report.html",
            "reports/pipeline-anatomy-2026-11-30/report-data.json",
            "reports/pipeline-anatomy-2026-11-30/frozen-input-verification.json",
            "reports/pipeline-anatomy-2026-11-30/exact-requests/life/request.json",
            "reports/pipeline-anatomy-2026-11-30/exact-requests/life/raw-response.txt",
            "reports/name-family-birthplaces-2026-12-01/report.html",
            "reports/review-2026-11-30/report.html")
        for name in routes:
            with self.subTest(name=name):
                path = self.root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                content = ("Public historical fixture: " + name).encode()
                path.write_bytes(content)
                if name.endswith("pipeline-anatomy-2026-11-30/report.html"):
                    self.assertEqual(resolve_public_asset("/" + name, self.frontend, self.root), path)
                elif name.endswith("pipeline-anatomy-2026-11-30/report-data.json"):
                    path.write_text('{"documents": {}}')
                    self.assertEqual(json.loads(read_public_asset("/" + name, self.frontend, self.root)[0]), {"documents": {}})
                else:
                    self.assertEqual(read_public_asset("/" + name, self.frontend, self.root)[0], content)

    def test_historical_tokenizer_rows_are_explicit_local_only_in_both_served_copies(self):
        directory = self.root / "reports/pipeline-anatomy-2026-11-30"
        directory.mkdir(parents=True)
        public_item = {"path": "src/rich_pipeline.py", "href": "frozen-replay/src/rich_pipeline.py"}
        private_items = [{"path": "tokenizer/" + name, "href": "frozen-replay/research/tokenizer/gemma4/" + name}
                         for name in ("tokenizer.json", "tokenizer_config.json", "chat_template.jinja", "receipt.json", "calibration.json")]
        data = {"documents": {"example": {"value": "Historical content"}}, "extra_input_files": [public_item] + private_items}
        data_path = directory / "report-data.json"
        data_path.write_text(json.dumps(data))
        html_path = directory / "report.html"
        html_path.write_text('<script id="report-data" type="application/json">' + json.dumps(data) + '</script>'
            "<script>a=E('a',f.path);a.href=f.href;td.append(a);</script>")
        original_data, original_html = data_path.read_bytes(), html_path.read_bytes()
        served_data = json.loads(read_public_asset("/reports/pipeline-anatomy-2026-11-30/report-data.json", self.frontend, self.root)[0])
        served_html = read_public_asset("/reports/pipeline-anatomy-2026-11-30/report.html", self.frontend, self.root)[0]
        inline = json.loads(re.search(rb'<script id="report-data" type="application/json">(.*?)</script>', served_html)[1])
        self.assertEqual(inline, served_data)
        self.assertEqual(served_data["documents"], data["documents"])
        self.assertEqual(served_data["extra_input_files"][0], public_item)
        for original, projected in zip(private_items, served_data["extra_input_files"][1:]):
            self.assertIsNone(projected["href"])
            self.assertEqual(projected["availability"], "repository_only")
            self.assertEqual(projected["repository_path"], "reports/pipeline-anatomy-2026-11-30/" + original["href"])
            self.assertIn("repository only", projected["availability_label"])
        self.assertIn(b"E(f.href?'a':'span'", served_html)
        self.assertIn(b"if(f.href){a.href=f.href}else", served_html)
        self.assertEqual(data_path.read_bytes(), original_data)
        self.assertEqual(html_path.read_bytes(), original_html)
        html_path.write_text("Changed template")
        with self.assertRaisesRegex(ValueError, "projection no longer matches"):
            read_public_asset("/reports/pipeline-anatomy-2026-11-30/report.html", self.frontend, self.root)


if __name__ == "__main__":
    unittest.main()
