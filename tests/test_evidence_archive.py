"""Evidence recovery rejects substitutions and preserves original paths/bytes."""
import copy
import hashlib
import json
from pathlib import Path
import sys
import tarfile
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from evidence_archive import build, verify, safe_path


class EvidenceArchiveTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.source = self.root / "source"
        self.source.mkdir()
        path = self.source / "research/original.txt"
        path.parent.mkdir()
        path.write_bytes(b"original evidence\n")
        self.manifest = {"files": [{"path": "research/original.txt", "bytes": 18,
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "mode": 0o644}]}
        self.archive = self.root / "archive.tar.gz"
        self.manifest["archive"] = build(self.source, self.manifest, self.archive)

    def tearDown(self):
        self.temp.cleanup()

    def test_exact_restore_and_reproducible_archive(self):
        target = self.root / "restored"
        self.assertEqual(verify(self.manifest, self.archive, target), 1)
        self.assertEqual((target / "research/original.txt").read_bytes(), b"original evidence\n")
        self.assertEqual(build(target, self.manifest, self.root / "again.tar.gz"), self.manifest["archive"])

    def test_corruption_and_modified_destination_are_rejected(self):
        altered = copy.deepcopy(self.manifest)
        altered["files"][0]["sha256"] = "0" * 64
        target = self.root / "restored"
        with self.assertRaisesRegex(ValueError, "checksum"):
            verify(altered, self.archive, target)
        self.assertFalse(target.exists())
        verify(self.manifest, self.archive, target)
        (target / "research/original.txt").write_text("user changes")
        with self.assertRaisesRegex(ValueError, "overwrite"):
            verify(self.manifest, self.archive, target)

    def test_traversal_and_symlinks_are_rejected(self):
        for name in ("../escape", "/absolute", "a/../escape", "a\\escape"):
            with self.assertRaises(ValueError):
                safe_path(self.root, name)
        (self.root / "link").symlink_to(self.source)
        with self.assertRaises(ValueError):
            safe_path(self.root / "link", "../../escape")
        archive = self.root / "link.tar.gz"
        with tarfile.open(archive, "w:gz") as out:
            entry = tarfile.TarInfo("research/original.txt")
            entry.type, entry.linkname = tarfile.SYMTYPE, "../../outside"
            out.addfile(entry)
        altered = copy.deepcopy(self.manifest)
        altered["archive"] = {"bytes": archive.stat().st_size,
            "sha256": hashlib.sha256(archive.read_bytes()).hexdigest()}
        with self.assertRaisesRegex(ValueError, "unsafe"):
            verify(altered, archive)

    def test_published_manifests_and_property_chains_are_complete(self):
        index = json.loads((ROOT / "evidence/archives.json").read_text())
        files = {}
        for record in index["archives"].values():
            path = ROOT / record["manifest"]
            self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), record["manifest_sha256"])
            manifest = json.loads(path.read_text())
            self.assertEqual(len(manifest["files"]), record["files"])
            for entry in manifest["files"]:
                self.assertNotIn(entry["path"], files)
                files[entry["path"]] = entry
        evidence = json.loads((ROOT / "evidence/properties.json").read_text())
        self.assertEqual(evidence["statistical_properties"], 231)
        self.assertEqual(len(evidence["properties"]), 235)
        for prop in evidence["properties"]:
            self.assertTrue(prop["values"], prop["id"])
            self.assertTrue(prop["transformations"], prop["id"])
            for source_id in prop["source_ids"]:
                self.assertIn(source_id, evidence["sources"], prop["id"])
            for node in prop["values"]:
                self.assertIn(node["path"], files, prop["id"])
                path = ROOT / node["path"]
                if path.exists() and node["pointer"]:
                    value = json.loads(path.read_text())
                    for part in node["pointer"].split("/")[1:]:
                        part = part.replace("~1", "/").replace("~0", "~")
                        value = value[int(part)] if isinstance(value, list) else value[part]
            for path in prop["transformations"]:
                self.assertTrue((ROOT / path).is_file(), prop["id"])
        for source in evidence["sources"].values():
            for path in source["preserved_files"] + source.get("indirect_evidence", []):
                self.assertIn(path, files)


if __name__ == "__main__":
    unittest.main()
