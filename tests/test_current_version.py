"""The maintained checkout exposes only current product entry points."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]


class CurrentVersionTests(unittest.TestCase):
    def test_retired_files_have_verified_archive_members_and_no_active_copies(self):
        receipt = json.loads((ROOT / 'evidence/current-only-verification.json').read_text())
        self.assertTrue(receipt['anonymous_download'])
        manifest_path = ROOT / 'evidence/current-only-baseline-v1.manifest.json'
        self.assertEqual(hashlib.sha256(manifest_path.read_bytes()).hexdigest(), receipt['manifest_sha256'])
        manifest = json.loads(manifest_path.read_text())
        original = {entry['path']: entry for entry in manifest['files']}
        self.assertEqual(len(original), receipt['files_verified'])
        for path in receipt['retired_files']:
            with self.subTest(path=path):
                self.assertIn(path, original)
                self.assertFalse((ROOT / path).exists())
        self.assertTrue((ROOT / 'src/rich_generate.py').is_file())
        self.assertTrue((ROOT / 'slurm/rich_campaign.sbatch').is_file())

    def test_export_has_no_postlife_work_command(self):
        result = subprocess.run([sys.executable, str(ROOT / 'src/rich_export.py'), 'work'],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 2)
        self.assertIn('invalid choice', result.stderr)
        self.assertIn("choose from 'export'", result.stderr)


if __name__ == '__main__':
    unittest.main()
