"""Source review patches must reconstruct exact bytes with ordinary Git apply."""
import importlib.util
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("release_change_ledger", ROOT / "scripts/release_change_ledger.py")
LEDGER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(LEDGER)


@unittest.skipUnless(shutil.which("git"), "Git is required to verify standard patch application")
class SourcePatchReconstructionTests(unittest.TestCase):
    def assert_reconstructs(self, before, after):
        with tempfile.TemporaryDirectory(prefix="source-patch-test-") as temporary:
            root = Path(temporary)
            tree = root / "tree"
            tree.mkdir()
            for name, content in before.items():
                path = tree / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(content)
            patch = root / "change.patch"
            LEDGER.patch(patch, before, after)
            checked = subprocess.run(["git", "apply", "--check", "--whitespace=nowarn", str(patch)],
                                     cwd=tree, capture_output=True, text=True)
            self.assertEqual(checked.returncode, 0, checked.stderr)
            applied = subprocess.run(["git", "apply", "--whitespace=nowarn", str(patch)],
                                     cwd=tree, capture_output=True, text=True)
            self.assertEqual(applied.returncode, 0, applied.stderr)
            actual = {str(path.relative_to(tree)): path.read_bytes() for path in tree.rglob("*") if path.is_file()}
            self.assertEqual(actual, after)

    def test_missing_final_newlines_across_added_modified_removed_and_following_files(self):
        self.assert_reconstructs(
            {"changed.md": b"old final", "removed.md": b"remove without final newline"},
            {"added.md": b"added without final newline", "changed.md": b"new final",
             "next.md": b"a following file\n"})

    def test_lf_hunks_preserve_crlf_unicode_separators_and_embedded_carriage_return(self):
        self.assert_reconstructs(
            {"notes.txt": "first\r\nold\u2028text\rinside\nlast".encode("utf-8")},
            {"notes.txt": "first\r\nnew\u2028text\rinside\nlast".encode("utf-8"),
             "name with spaces.md": "Åsa, Örnsköldsvik\n".encode("utf-8")})


if __name__ == "__main__":
    unittest.main()
