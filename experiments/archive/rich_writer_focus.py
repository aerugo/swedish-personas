"""Research projection: preserve inclusion while removing extra framing labels.

No production route activates this option. All facts, draft text, selected
anchors and passage-priority booleans stay intact. The removed material is
archived separately so the original payload can be reconstructed exactly.
"""
import copy

VERSION = "writer-inclusion-without-framing-labels-0.1"


def project(payload):
    if not isinstance(payload, dict) or not isinstance(payload.get('berattelsematerial'), list):
        raise ValueError('Expected the complete Swedish role-separated writer payload')
    if not isinstance(payload.get('prioriterade_uppgifter'), list):
        raise ValueError('Expected explicit selected anchor priorities')
    result = copy.deepcopy(payload)
    removed = {'material': [], 'priority_reasons': [], 'opening_present': 'redaktionell_ingang' in result}
    if removed['opening_present']:
        removed['opening'] = result.pop('redaktionell_ingang')
    for index, note in enumerate(result['berattelsematerial']):
        if not isinstance(note, dict) or not isinstance(note.get('text'), str):
            raise ValueError('Malformed life note')
        fields = {key: note.pop(key) for key in ('significance', 'entrypoint_candidate') if key in note}
        if fields:
            removed['material'].append({'index': index, 'id': note['id'], 'fields': fields})
    for index, priority in enumerate(result['prioriterade_uppgifter']):
        if not isinstance(priority, dict):
            raise ValueError('Malformed anchor priority')
        if 'reason' in priority:
            removed['priority_reasons'].append({'index': index, 'id': priority['id'], 'reason': priority.pop('reason')})
    if restore(result, removed) != payload:
        raise ValueError('Projection changed content outside the declared editorial metadata')
    return result, removed


def restore(payload, removed):
    result = copy.deepcopy(payload)
    if removed['opening_present']:
        result['redaktionell_ingang'] = copy.deepcopy(removed['opening'])
    for item in removed['material']:
        note = result['berattelsematerial'][item['index']]
        if note['id'] != item['id']:
            raise ValueError('Life-note order or identity changed')
        note.update(copy.deepcopy(item['fields']))
    for item in removed['priority_reasons']:
        priority = result['prioriterade_uppgifter'][item['index']]
        if priority['id'] != item['id']:
            raise ValueError('Anchor order or identity changed')
        priority['reason'] = item['reason']
    return result
