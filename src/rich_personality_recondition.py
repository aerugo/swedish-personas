"""Research-only atomic edits of a linked history, with explicit reconditioning.

The source-model calculation retains the original sampling evidence; its revised
outcomes are hypothetical conditioning inputs, not newly sourced observations.
Actual selected assignments retain model-edit provenance separately. This object
is intentionally not a generator row or an exportable finished profile.
"""
import copy

from rich_crime_history import PARENT, FRAUD
from rich_personality_history_integration import bundle, history_bundle
from rich_personality_joint import digest
from rich_personality_joint_state import JointHistoryState, marginal_specification
from rich_pipeline import edited_assignments

VERSION = 'linked-history-edit-transaction-0.1'
LINKED = frozenset((PARENT, FRAUD))
PERSONALITY = frozenset(('personality_big_five', 'personality_bfas_aspects'))
INVALIDATED = ('temperament', 'work', 'life', 'narrative_selection', 'prose', 'assessment')


class HistoryEditTransaction:
    def __init__(self, sampler, aspect_model=None):
        self._api = JointHistoryState(sampler, aspect_model)
        # The state API freezes these models; use that same snapshot throughout.
        self._sampler = self._api._sampler
        self._aspects = self._api._aspects

    def apply(self, row, assessment, proposal):
        if not isinstance(assessment, dict) or type(assessment.get('score')) is not int or not 1 <= assessment['score'] <= 5:
            raise ValueError('Expected external classifier score 1 through 5')
        if not isinstance(proposal, dict) or set(proposal) != {'classification', 'reason', 'edits'}:
            raise ValueError('Expected an explicit classification/reason/edits proposal')
        if not isinstance(proposal['edits'], list):
            raise ValueError('Edits must be an array')
        if proposal['edits'] and assessment['score'] != 1:
            raise ValueError('Only classifier score 1 permits a linked-history edit')
        if proposal['edits'] and proposal['classification'] not in ('very_unlikely', 'incoherent'):
            raise ValueError('An ordinary or unusual-credible judgment cannot authorize edits')
        before = self._api.from_generation_row(row)
        if 'personality_joint_state' in row:
            from rich_personality_state_integration import capture
            if row['personality_joint_state'] != capture(row, self._api):
                raise ValueError('Persisted original state differs from reconstructed row')
        original = row['components']['assignments']
        by_id = {a['id']: a for a in original}
        if len(by_id) != len(original):
            raise ValueError('Duplicate original assignment')
        seen = set()
        effective = []
        for edit in proposal['edits']:
            if not isinstance(edit, dict) or set(edit) != {'id', 'value', 'reason', 'basis'}:
                raise ValueError('Each edit requires exactly id/value/reason/basis')
            ident = edit['id']
            if ident not in LINKED or ident in seen:
                raise ValueError('Only unique parent/subset history edits are supported')
            if edit['basis'] != 'model_judgment' or not isinstance(edit['reason'], str) or not edit['reason'].strip():
                raise ValueError('A model edit needs an explicit model-judgment reason')
            if edit['value'] not in ('yes', 'no'):
                raise ValueError('History values must be yes or no')
            seen.add(ident)
            if edit['value'] != by_id[ident]['value']:
                effective.append(copy.deepcopy(edit))
        # Existing editor validation also checks classifications and subset logic.
        clean_history = history_bundle(original)
        clean_by_id = {a['id']: a for a in clean_history['assignments']}
        unlocked = [copy.deepcopy(clean_by_id.get(a['id'], a)) for a in original]
        checked_proposal = {**copy.deepcopy(proposal), 'edits': effective}
        edited = edited_assignments(unlocked, checked_proposal)

        result = {
            'version': VERSION, 'production_active': False,
            'scope': 'research transaction; not a generation row or finished profile',
            'original_row_sha256': digest(row),
            'assessment': copy.deepcopy(assessment), 'proposal': copy.deepcopy(proposal),
            'effective_edits': effective, 'original_joint_state': before,
            'status': 'reconditioned' if effective else 'unchanged',
            'invalidated_stages': list(INVALIDATED) if effective else [],
        }
        if not effective:
            result.update(selected_components=copy.deepcopy(original),
                          personality_bundle=None, conditioning_calculation=None,
                          outcome_provenance=[], changes=None)
        else:
            # An edited value is not a replacement for the source prevalence.
            # This calculation-only bundle uses the unchanged source frame and
            # revised conditioning values, never the original draw as proof.
            edited_by_id = {a['id']: a for a in edited}
            source_spec = marginal_specification(clean_history)
            calculation_history = {'assignments': []}
            for frame in source_spec['source_frame']:
                revised = edited_by_id[frame['id']]
                calculation_history['assignments'].append({
                    **copy.deepcopy(frame), 'value': revised['value'],
                    'value_sv': revised['value_sv'],
                    'conditioning_value_origin': revised['origin'],
                })
            if marginal_specification(calculation_history) != source_spec:
                raise ValueError('An outcome edit changed its source-model specification')
            after = self._api.fixed(row['base'], row['seed'], calculation_history)
            new_bundle = bundle(row['base'], row['seed'], self._sampler, edited, self._aspects)
            if new_bundle['personality_history_receipt']['status'] not in ('conditioned_research', 'unchanged_independent'):
                raise ValueError('Edited conditioning cannot silently fall back')
            if new_bundle['personality_receipt']['scores'] != after['public_domain_scores'] or new_bundle['aspect_receipt']['scores'] != after['aspect_receipt']['scores']:
                raise ValueError('Source-model calculation and edited-provenance draws differ')
            replacement = {a['id']: a for a in new_bundle['assignments']}
            selected = []
            for a in edited:
                ident = a['id']
                if ident in PERSONALITY:
                    selected.append(copy.deepcopy(replacement[ident]))
                elif ident in {e['id'] for e in effective}:
                    selected.append(copy.deepcopy(a))
                else:
                    # Preserve even the old lock/provenance of untouched rows.
                    selected.append(copy.deepcopy(by_id[ident]))
            provenance = [{
                'id': ident, 'before_value': by_id[ident]['value'],
                'after_value': edited_by_id[ident]['value'],
                'before_origin': by_id[ident]['origin'],
                'after_origin': edited_by_id[ident]['origin'],
                'edited': ident in {e['id'] for e in effective},
                'source_assignment_sha256': digest(by_id[ident]),
            } for ident in (PARENT, FRAUD)]
            result.update(selected_components=selected, personality_bundle=new_bundle,
                outcome_provenance=provenance,
                conditioning_calculation={
                    'role': 'numerical calculation under unchanged source model; outcomes come from the explicit proposal, not source observations',
                    'history_input': calculation_history, 'joint_state': after,
                    'source_specification_unchanged': True,
                },
                changes={
                    'domains': {k: after['public_domain_scores'][k]-v for k,v in before['public_domain_scores'].items()},
                    'aspects': {k: after['aspect_receipt']['scores'][k]-v for k,v in before['aspect_receipt']['scores'].items()},
                    'latent_domains': [a-b for a,b in zip(after['latent_domains'], before['latent_domains'])],
                    'history_likelihood_before': before['parent_likelihood_at_domains'],
                    'history_likelihood_after': after['parent_likelihood_at_domains'],
                    'population_marginals_preserved': 'not guaranteed by reconditioning; audit the edit policy separately',
                })
        return {**result, 'transaction_sha256': digest(result)}

    def restore(self, transaction, row, assessment, proposal):
        if not isinstance(transaction, dict) or transaction.get('version') != VERSION:
            raise ValueError('Unsupported transaction version')
        unsigned = {k:v for k,v in transaction.items() if k != 'transaction_sha256'}
        if digest(unsigned) != transaction.get('transaction_sha256'):
            raise ValueError('Transaction checksum differs')
        expected = self.apply(row, assessment, proposal)
        if digest(expected) != digest(transaction):
            raise ValueError('Transaction differs from external anchors and reconstructed edit')
        return expected
