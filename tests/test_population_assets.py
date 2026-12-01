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


    def test_archived_release_routes_are_not_served_even_when_restored_locally(self):
        for name in ("hub_v3/README.md", "experiments/archive/migration.json",
                     "reports/pipeline-anatomy-2026-11-30/report.html",
                     "reports/name-family-birthplaces-2026-12-01/report.html",
                     "reports/pipeline-anatomy-2026-11-30/exact-requests/life/request.json"):
            with self.subTest(name=name):
                path = self.root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text("Archived historical content")
                self.assertIsNone(resolve_public_asset("/" + name, self.frontend, self.root))
                self.assertIsNone(read_public_asset("/" + name, self.frontend, self.root))


if __name__ == "__main__":
    unittest.main()
