"""Saved run contracts, not current code, determine reported operation changes."""
import unittest
from pathlib import Path

from test_rich_report import example, report


class OperationalReportTests(unittest.TestCase):
    def test_recipe16_keeps_connected_life_route_without_implying_optional_modes(self):
        data = example()
        data['manifest']['recipe'] = 'rich-swedish-development-0.16'
        output = report.pipeline_section(data, Path('/nonexistent'))
        self.assertIn('Förbered fakta och välj berättelsens betoning', output)
        self.assertIn('Bygg ett sammanhängande livsunderlag', output)
        self.assertNotIn('Kontextkontroll före anrop', output)
        self.assertNotIn('Spårbar sändning och återstart', output)
        self.assertNotIn('Spelscreeningens räckvidd', output)
        self.assertNotIn('<strong>Registrerad boendeform.', output)
        self.assertNotIn('Fastställ arbetet före livsunderlaget', output)

    def test_recorded_operational_controls_describe_limits_separately(self):
        data = example()
        data['manifest']['request_policy'] = {
            'dispatch': 'durable-stage-dispatch-1.0', 'context_gate': {'version': 'rich-request-budget-0.1'}}
        output = report.pipeline_section(data, Path('/nonexistent'))
        self.assertIn('Kontextkontroll före anrop', output)
        self.assertIn('schemaomtag innehåller tidigare svar', output)
        self.assertIn('En markering utan mottaget kvitto spärrar automatisk omsändning', output)
        self.assertIn('ingen garanti för att tjänsten aldrig', output)
        data['manifest']['request_policy']['context_gate'] = None
        output = report.pipeline_section(data, Path('/nonexistent'))
        self.assertNotIn('Kontextkontroll före anrop', output)
        self.assertIn('Spårbar sändning och återstart', output)

    def test_saved_source_semantics_not_recipe_enable_housing_and_pgsi(self):
        data = example()
        data['registry']['housing_module'] = {'components': [{'enabled': True,
            'measurement_semantics_version': 'scb-registered-housing-2025-0.1'}]}
        data['registry']['health_crime_module'] = {'version': 'rich-health-crime-0.2'}
        output = report.pipeline_section(data, Path('/nonexistent'))
        self.assertIn('Fastighetens upplåtelseform bevisar inte', output)
        self.assertIn('okänd boendeform betyder inte hemlöshet', output)
        self.assertIn('inte en klinisk diagnos eller dess frånvaro', output)
        self.assertIn('inte sannolikheter eller tilldelade värden', output)
        data['registry']['housing_module']['components'][0]['enabled'] = False
        data['registry']['health_crime_module']['version'] = 'rich-health-crime-0.1'
        output = report.pipeline_section(data, Path('/nonexistent'))
        self.assertNotIn('<strong>Registrerad boendeform.', output)
        self.assertNotIn('Spelscreeningens räckvidd', output)


if __name__ == '__main__':
    unittest.main()
