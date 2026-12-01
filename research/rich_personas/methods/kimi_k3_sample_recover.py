"""Explicit, sample-specific metadata recovery; original experiment is immutable."""
import argparse
import copy
import json
from pathlib import Path
import shutil
import kimi_k3_sample_run as original
from rich_birth_chronology import normalize_life
from rich_health_crime import base_health_context
from rich_material import validate_material_annotations

INITIAL = original.RUN
RUN = INITIAL.with_name(INITIAL.name + '_completed')
POLICY = 'kimi-k3-reviewed-source-metadata-0.1'
MODEL = original.MODEL
BASE_RUNNER = original.BASE_RUNNER
pipeline = original.pipeline
read, sha = original.read, original.sha


def overrides(row, life):
    result = copy.deepcopy(life); changes = []
    for i, item in enumerate(result['major_attributes']):
        if item['origin'] != 'empirical_assignment' or item['component_ids'] != []: continue
        reason, value, attr = item['reason'], item['value'], item['attribute']
        reference, relabel, basis = None, False, None
        if reason == 'Grundfakta base:background.' and value.casefold() == row['base']['background'].casefold():
            reference, basis = 'base:background', 'Exact base value, case insensitive; explicitly named reference.'
        elif reason == 'base:employment_status' and value == row['base']['employment_status']:
            reference, basis = reason, 'Exact employment status and explicitly named reference.'
        elif (reason == 'base:health_observations; endast denna ändpunkt observerad.' and value == 'ja, självrapporterat'
              and any(o['indicator'] == attr and o['value'] is True for o in base_health_context(row['base']))):
            reference, basis = 'base:health_observations', 'Exact named indicator with a positive sampled self-report; no diagnosis or consequence inferred.'
        elif (row['base']['education_level'] == 'gymnasial utbildning, 3 år'
              and value == 'Treårig gymnasial utbildning, byggprogrammet med måleriinriktning'
              and reason == 'base:education_level anger treårig gymnasial utbildning; inriktningen är förenlig fiktion kopplad till det fasta yrket.'):
            reference, relabel = 'base:education_level', True
            basis = 'Three-year level is sampled; program specialism is explicitly fictional. The mixed statement must not be labelled wholly empirical.'
        if reference:
            before = copy.deepcopy(item)
            item['component_ids'] = [reference]
            if relabel: item['origin'] = 'model_prior_assignment'
            changes.append({'policy': POLICY, 'path': 'major_attributes[%d]' % i,
                            'before': before, 'after': copy.deepcopy(item), 'basis': basis,
                            'meaning': 'Reviewed metadata only; no value, reason or narrative text changed.'})
    return result, changes


class RecoveryRunner(original.KimiRunner):
    def __init__(self, output, client, reuse_run=None, recipe=pipeline.RECIPE):
        assert Path(output) == RUN
        super().__init__(output, client, reuse_run=INITIAL, recipe=recipe)

    def _new_attempt(self, binding, *args, **kwargs):
        assert binding['stage'] == 'prose', 'Only previously missing final prose may incur inference.'
        return super()._new_attempt(binding, *args, **kwargs)

    def run(self, person_id, stage, system, payload, validate, temperature=.7,
            max_tokens=6000, max_attempts=3, validation_policy=None, normalize=None):
        if stage == 'life':
            standard = normalize
            row = next(r for r in read(RUN/'sampled.json') if r['id'] == person_id)
            def combined(value):
                normalized, logs = standard(value)
                normalized, recovery = overrides(row, normalized)
                assert recovery, 'Expected reviewed metadata repairs must be replayed.'
                return normalized, logs + recovery
            normalize = combined
        return super().run(person_id, stage, system, payload, validate, temperature, max_tokens,
                           max_attempts, validation_policy, normalize)


def prepare():
    original.frozen()
    assert not RUN.exists()
    shutil.copytree(INITIAL, RUN, ignore=shutil.ignore_patterns('stages', 'profiles', 'profiles.jsonl', 'failures.json', 'summary.json'))
    manifest = read(RUN/'manifest.json')
    manifest['experimental_metadata_recovery'] = {'policy': POLICY, 'original_run': str(INITIAL),
        'script_sha256': sha(__file__), 'scope': 'Four missing source references; education mixed empirical/fictional origin relabelled. Existing standard repairs retained.',
        'no_life_text_changes': True, 'new_inference_allowed': ['prose'],
        'production_normalizer_changed': False, 'release_export_certified': False}
    pipeline.write_json(RUN/'manifest.json',manifest)
    code = read(RUN/'experiment_code.json'); code[str(Path(__file__).relative_to(original.ROOT))] = sha(__file__)
    pipeline.write_json(RUN/'experiment_code.json', code)
    original.freeze_hashes(original.ROOT, RUN/'code_snapshot', code)
    checks=[]
    assets=original.load_assets(catalogue_path=RUN/'prelife_work_inputs/catalogue.parquet',taxonomy_path=RUN/'prelife_work_inputs/taxonomy.json')
    from rich_work import work_context
    for row in read(RUN/'sampled.json'):
        folder=INITIAL/'stages'/row['id']; selected=read(folder/'candidates.json')['edited']
        raw=pipeline.parse_json(read(folder/'life.attempt1.json')['receipt']['text'])
        normalized, logs=normalize_life(raw,row['base'],selected)
        fixed, changes=overrides(row,normalized)
        # Prove every non-ledger field and all ledger narrative values/reasons are unchanged.
        assert {k:v for k,v in fixed.items() if k!='major_attributes'} == {k:v for k,v in normalized.items() if k!='major_attributes'}
        for before, after in zip(normalized['major_attributes'],fixed['major_attributes']):
            assert all(before[k]==after[k] for k in ('attribute','value','reason'))
        work=work_context(read(folder/'work_record.json'),assets)
        errors=pipeline.validate_life(fixed,row,selected,schema_version=pipeline.LIFE_SCHEMA_VERSION,
            context_references=True, established_work=work,require_timeline_shape=True,require_source_origins=True)
        errors+=validate_material_annotations(fixed)
        assert not errors, errors
        checks.append({'id':row['id'],'changes':changes,'standard_changes':logs,'errors':errors})
    pipeline.write_json(RUN/'metadata_recovery_preflight.json',checks)
    print(json.dumps({'preflight_people':len(checks),'metadata_entries':sum(len(c['changes']) for c in checks),'new_calls':0}))


def frozen():
    saved=original.RUN
    try:
        original.RUN=RUN
        return original.frozen()
    finally: original.RUN=saved


def main():
    frozen()
    original.RUN=RUN
    original.KimiRunner=RecoveryRunner
    original.run()


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('action',choices=['prepare','run'])
    prepare() if parser.parse_args().action=='prepare' else main()
