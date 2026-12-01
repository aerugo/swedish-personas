"""Keep the adjacent-frame report explanation scoped to the selected mode."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from rich_report import pipeline_section


class AdjacentReportTests(unittest.TestCase):
    def fixture(self):
        return {'manifest': {'recipe': 'rich-swedish-development-0.15',
                            'writer_style': 'swedish-guide-v1'},
                'registry': {'components': []}, 'summary': {}}

    def test_adjacent_mode_preserves_boundaries_without_quality_claim(self):
        data = self.fixture()
        plain = pipeline_section(data, Path('/nonexistent'))
        self.assertNotIn('Statistiska betydelser intill observationerna', plain)
        data['manifest']['writer_brief'] = 'adjacent'
        adjacent = pipeline_section(data, Path('/nonexistent'))
        for text in ('intilliggande observationer', 'okända varianter', 'återskapas exakt',
                     'tillför inga nya svenska källbetydelser', 'visad kvalitetsförbättring'):
            self.assertIn(text, adjacent)
        self.assertNotIn('Denna körning skriver bara nya sluttexter', adjacent)
        self.assertIn('Bygg ett sammanhängande livsunderlag', adjacent)

    def test_writer_only_explains_historical_upstream_and_canonical_stays_separate(self):
        data = self.fixture()
        data['manifest'].update(writer_brief='adjacent', stage_scope='writer_only')
        diagnostic = pipeline_section(data, Path('/nonexistent'))
        self.assertIn('klassificering, redigering, arbetsprofil och livsgenerering är historiskt underlag', diagnostic)
        self.assertIn('körs inte på nytt här', diagnostic)
        data['manifest']['writer_brief'] = 'canonical'
        canonical = pipeline_section(data, Path('/nonexistent'))
        self.assertIn('Kompakt skrivarunderlag', canonical)
        self.assertNotIn('Statistiska betydelser intill observationerna', canonical)


if __name__ == '__main__':
    unittest.main()
