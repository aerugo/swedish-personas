"""Opt-in generation/export contract for linked-history reconditioning.

Top-level joint receipts remain the original sampled state. This separate
receipt identifies the post-editor state, real decision inputs and selected
assignments. No inference is performed here.
"""
import copy
import hashlib
from pathlib import Path

from rich_personality_joint import digest
from rich_personality_recondition import HistoryEditTransaction, LINKED, PERSONALITY
from rich_personality_history_integration import history_bundle

KEY = 'history_reconditioning'
VERSION = 'history-reconditioning-integration-0.1'
RECIPES = frozenset(('rich-swedish-development-0.29', 'rich-swedish-development-0.30'))
REQUIRED_CODE = ('src/rich_recondition_integration.py', 'src/rich_personality_recondition.py',
                 'src/rich_pipeline.py', 'src/rich_export.py', 'src/rich_generate.py')


class ReconditioningContext:
    def __init__(self, sampler, aspect_model=None):
        self.api = HistoryEditTransaction(sampler, aspect_model)

    def editor_assignments(self, row):
        original = row['components']['assignments']
        if row['personality_joint_state']['status'] != 'persisted':
            return copy.deepcopy(original)
        unlocked = {a['id']: a for a in history_bundle(original)['assignments']}
        return [copy.deepcopy(unlocked.get(a['id'], a)) for a in original]

    def apply(self, row, assessment, proposal):
        from rich_pipeline import edited_assignments
        original = row['components']['assignments']
        if 'personality_joint_state' not in row:
            raise ValueError('Reconditioning requires the original persisted-state contract')
        if assessment is None:
            if proposal.get('edits'):
                raise ValueError('Editor-disabled record cannot contain edits')
        elif type(assessment.get('score')) is not int or not 1 <= assessment['score'] <= 5:
            raise ValueError('Invalid classifier decision')
        elif assessment['score'] != 1 and proposal.get('edits'):
            raise ValueError('Only classifier score 1 permits editing')
        editable = self.editor_assignments(row)
        generic = edited_assignments(editable, proposal)
        tx = None
        persisted = row['personality_joint_state']['status'] == 'persisted'
        if persisted:
            if assessment is None:
                # Still authenticate the original draw without inventing a score.
                self.api._api.from_generation_row(row)
            else:
                limited = {k: copy.deepcopy(proposal[k]) for k in ('classification', 'reason')}
                limited['edits'] = [copy.deepcopy(e) for e in proposal['edits'] if e['id'] in LINKED]
                tx = self.api.apply(row, assessment, limited)
            replacement = {a['id']: a for a in (tx['selected_components'] if tx else original)}
            generic = [copy.deepcopy(replacement[a['id']] if a['id'] in LINKED | PERSONALITY else a)
                       for a in generic]
        elif assessment is None or not proposal.get('edits'):
            generic = copy.deepcopy(original)
        changed = tx is not None and tx['status'] == 'reconditioned'
        receipt = {'version': VERSION, 'production_active': False,
            'original_row_sha256': digest(row), 'assessment_sha256': digest(assessment),
            'proposal_sha256': digest(proposal), 'selected_components_sha256': digest(generic),
            'status': 'reconditioned' if changed else 'unchanged_link' if persisted else 'outside_link_scope',
            'top_level_joint_fields_role': 'original sampled state before editing; post-editor linked state is in transaction',
            'transaction': tx,
            'downstream_cross_run_replay_allowed': not changed,
            'invalidated_stages': tx['invalidated_stages'] if changed else [],
            'population_calibration': 'not performed; actual edit-policy drift requires evaluation'}
        return generic, receipt

    def editor_payload(self, row):
        from rich_pipeline import editor_payload
        # No separate crime/reconditioning topic: only the existing allowed-state
        # and fixed-component lists reflect the unlocked values.
        return editor_payload(row['base'], self.editor_assignments(row))

    def persist(self, folder, receipt):
        """A changed draw cannot adopt preexisting downstream material."""
        from rich_pipeline import write_fixed_json
        folder = Path(folder)
        path = folder / (KEY + '.json')
        if receipt['status'] == 'reconditioned' and not path.exists():
            stale = [p.name for p in folder.glob('*.json') if p.name.startswith(
                ('temperament', 'work', 'life', 'narrative_', 'prose', 'independent_review',
                 'writer_', 'relationship_context', 'practice_'))]
            if stale:
                raise ValueError('Changed linked history cannot reuse stale downstream files: ' + ', '.join(sorted(stale)))
        write_fixed_json(path, receipt)

    def validate(self, run, row, profile):
        import json
        expected, receipt = self.apply(row, profile['believability'], profile['editor'])
        path = Path(run) / 'stages' / row['id'] / (KEY + '.json')
        if profile.get(KEY) != receipt or not path.is_file() or json.loads(path.read_text()) != receipt:
            raise ValueError(row['id'] + ': reconditioning receipt lost or changed')
        if profile['selected_components'] != expected:
            raise ValueError(row['id'] + ': selected components differ from reconstructed reconditioning')
        if receipt['status'] == 'reconditioned':
            for path in path.parent.glob('*.attempt*.json'):
                if path.name.startswith(('believability.', 'editor.')):
                    continue
                if 'reused_from' in json.loads(path.read_text()):
                    raise ValueError(row['id'] + ': reconditioned downstream stage reused another run')
        return receipt


def reconstruct(run, manifest, registry, sampler=None, aspect_model=None):
    contract = manifest.get('generation_contract', {})
    if KEY not in contract:
        return None
    if contract[KEY] != VERSION or manifest.get('recipe') not in RECIPES or 'personality_joint_state' not in contract:
        raise ValueError('Unsupported or incomplete history reconditioning contract')
    if manifest.get('cohort_role') != 'development':
        raise ValueError('History reconditioning is currently an explicit development option')
    root = Path(__file__).resolve().parents[1]
    for name in REQUIRED_CODE:
        if manifest.get('source_code_hashes', {}).get(name) != hashlib.sha256((root/name).read_bytes()).hexdigest():
            raise ValueError('History reconditioning implementation differs: ' + name)
    if sampler is None:
        from rich_personality_history_integration import reconstruct as history_models
        sampler, aspect_model = history_models(Path(run), manifest, registry)
    return ReconditioningContext(sampler, aspect_model)
