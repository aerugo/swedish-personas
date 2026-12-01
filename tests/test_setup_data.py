"""Runtime bootstrap must be offline-verifiable, exact and safe to retry."""
import copy
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import tarfile
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("setup_data", ROOT / "scripts/setup_data.py")
setup = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(setup)


class SetupDataTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.asset = self.root / "input.tar.gz"
        self.content = b"exact fitted model parameters\n"
        self.record = {"path": "research/model/data.json", "bytes": len(self.content),
                       "sha256": hashlib.sha256(self.content).hexdigest(), "bundled": True}
        self.manifest = {"schema_version": 1, "files": [self.record]}
        self.archive([(self.record["path"], self.content)])

    def archive(self, files):
        with tarfile.open(self.asset, "w:gz") as archive:
            for name, data in files:
                entry = tarfile.TarInfo(name)
                entry.size = len(data)
                archive.addfile(entry, io.BytesIO(data))
        self.manifest["archive"] = {"bytes": self.asset.stat().st_size, "sha256": setup.sha256(self.asset)}

    def test_exact_offline_install_is_idempotent(self):
        self.assertEqual(len(setup.inspect(self.root, self.manifest)[0]), 1)
        self.assertEqual(setup.install(self.root, self.manifest, self.asset), 1)
        target = self.root / self.record["path"]
        self.assertEqual(target.read_bytes(), self.content)
        before = target.stat().st_mtime_ns
        self.assertEqual(setup.install(self.root, self.manifest, self.asset), 0)
        self.assertEqual(target.stat().st_mtime_ns, before)

    def test_corrupt_archive_never_installs(self):
        self.asset.write_bytes(self.asset.read_bytes()[:-3])
        with self.assertRaisesRegex(ValueError, "checksum/size"):
            setup.install(self.root, self.manifest, self.asset)
        self.assertFalse((self.root / self.record["path"]).exists())

    def test_wrong_member_checksum_never_installs(self):
        self.archive([(self.record["path"], b"X" * len(self.content))])
        with self.assertRaisesRegex(ValueError, "input checksum"):
            setup.install(self.root, self.manifest, self.asset)
        self.assertFalse((self.root / self.record["path"]).exists())

    def test_modified_input_requires_explicit_repair(self):
        setup.install(self.root, self.manifest, self.asset)
        target = self.root / self.record["path"]
        target.write_bytes(b"local edits")
        with self.assertRaisesRegex(ValueError, "--repair"):
            setup.install(self.root, self.manifest, self.asset)
        self.assertEqual(target.read_bytes(), b"local edits")
        self.assertEqual(setup.install(self.root, self.manifest, self.asset, repair=True), 1)
        self.assertEqual(target.read_bytes(), self.content)

    def test_archive_cannot_inject_or_duplicate_paths(self):
        for extra in ("../escape", "/tmp/escape", "src/injected.py", self.record["path"]):
            with self.subTest(extra=extra):
                self.archive([(self.record["path"], self.content), (extra, b"bad")])
                with self.assertRaisesRegex(ValueError, "members"):
                    setup.install(self.root, self.manifest, self.asset)
                self.assertFalse((self.root / self.record["path"]).exists())

    def test_symlink_entry_and_parent_are_rejected(self):
        with tarfile.open(self.asset, "w:gz") as archive:
            entry = tarfile.TarInfo(self.record["path"])
            entry.type, entry.linkname = tarfile.SYMTYPE, "outside"
            archive.addfile(entry)
        self.manifest["archive"] = {"bytes": self.asset.stat().st_size, "sha256": setup.sha256(self.asset)}
        with self.assertRaisesRegex(ValueError, "entry"):
            setup.install(self.root, self.manifest, self.asset)
        (self.root / "research").symlink_to(self.root.parent, target_is_directory=True)
        with self.assertRaisesRegex(ValueError, "escapes"):
            setup.inspect(self.root, self.manifest)

    def test_versioned_source_inputs_are_never_repaired(self):
        self.manifest["files"][0]["bundled"] = False
        with self.assertRaisesRegex(ValueError, "Version-controlled"):
            setup.install(self.root, self.manifest, self.asset, repair=True)

    def test_manifest_paths_and_duplicate_records_are_rejected(self):
        path = self.root / "manifest.json"
        for name in ("../outside", "/tmp/outside", "src/overwrite.py", "data/../overwrite"):
            manifest = copy.deepcopy(self.manifest)
            manifest["files"][0]["path"] = name
            path.write_text(json.dumps(manifest))
            with self.assertRaises(ValueError):
                setup.load_manifest(path, self.root)
        self.manifest["files"].append(self.record)
        path.write_text(json.dumps(self.manifest))
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            setup.load_manifest(path, self.root)

    def test_asset_builder_is_byte_reproducible(self):
        spec = importlib.util.spec_from_file_location("runtime_builder", ROOT / "scripts/build_runtime_inputs.py")
        builder = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(builder)
        source = self.root / self.record["path"]
        source.parent.mkdir(parents=True)
        source.write_bytes(self.content)
        first = builder.build(self.root, self.manifest, self.root / "first.tar.gz")
        second = builder.build(self.root, self.manifest, self.root / "second.tar.gz")
        self.assertEqual(first, second)


if __name__ == "__main__":
    unittest.main()
