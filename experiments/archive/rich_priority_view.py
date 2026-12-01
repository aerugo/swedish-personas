"""Research view forwarding existing selected passages as writer priorities.

No draws, fact changes, text edits, new topics or prose instructions. Existing
fact priorities stay first and unchanged. Added entries refer to complete notes
or the existing timeline, rather than duplicating their text.
"""
import copy
import hashlib
import json

from rich_styleguide import _check_plan

VERSION='selected-passage-priority-view-0.1'


def digest(value):
    return hashlib.sha256(json.dumps(value,ensure_ascii=False,sort_keys=True,
        separators=(',', ':'),allow_nan=False).encode()).hexdigest()


def build(payload, passages):
    _check_plan(passages,'passages')
    result=copy.deepcopy(payload)
    priorities=result.get('prioriterade_uppgifter')
    material=result.get('berattelsematerial')
    if not isinstance(priorities,list) or not isinstance(material,list):
        raise ValueError('Expected explicit writer priorities and life material')
    notes={d.get('id'):d for d in material if isinstance(d,dict)}
    if len(notes)!=len(material) or any(not isinstance(k,str) or not k for k in notes):
        raise ValueError('Ambiguous material IDs')
    old_ids=[c.get('id') for c in priorities]
    fact_ids=[c['id'] for c in passages['selected']
              if not c['id'].startswith('detail:') and c['id']!='life:history']
    if len(set(old_ids))!=len(old_ids) or set(old_ids)!=set(fact_ids):
        raise ValueError('Existing priorities differ from selected factual anchors or already include passage references')
    additions=[]
    for c in passages['candidates']:
        if c['id'].startswith('detail:'):
            ident=c['id'][len('detail:'):]
            note=notes.get(ident)
            if note is None:
                if c.get('narrative_exclusion_reason') and not c['selected']:
                    continue
                raise ValueError('Selected or eligible passage is not present in material')
            if (note.get('text')!=c.get('content') or note.get('prioriterad') is not c['selected']
                    or c.get('detail_ids')!=[ident] or note.get('origin')!=c.get('origin')):
                raise ValueError('Passage material or recorded selection differs')
            if c['selected']:
                additions.append({'id':c['id'],'anchor_ids':copy.deepcopy(c['anchor_ids']),
                    'detail_ids':[ident],'content_ref':{'collection':'berattelsematerial','id':ident},
                    'origin':c['origin']})
        elif c['id']=='life:history' and c['selected']:
            timeline=result['givna_forhallanden']['liv']['timeline']
            stored=json.loads(c['content'])
            # The selector sorts events; its priority is the same whole history.
            if sorted(map(digest,timeline))!=sorted(map(digest,stored)):
                raise ValueError('Selected history differs from established timeline')
            additions.append({'id':'life:history','anchor_ids':[],'detail_ids':[],
                'content_ref':'givna_forhallanden.liv.timeline','origin':c['origin']})
    priorities.extend(additions)
    ledger={'version':VERSION,'original_sha256':digest(payload),'passages_sha256':digest(passages),
        'view_sha256':digest(result),'original_priority_count':len(old_ids),'added_references':additions,
        'scope':'Existing selected passages become explicit references. No factual priority removed, new selection or requirement to reproduce draft wording.'}
    return result,ledger


def restore(view,ledger,passages):
    if ledger.get('version')!=VERSION or digest(view)!=ledger.get('view_sha256'):
        raise ValueError('Priority view version or digest differs')
    original=copy.deepcopy(view)
    count=ledger.get('original_priority_count')
    if type(count) is not int or count<0:raise ValueError('Invalid original priority count')
    original['prioriterade_uppgifter']=original['prioriterade_uppgifter'][:count]
    rebuilt,expected=build(original,passages)
    if rebuilt!=view or expected!=ledger:
        raise ValueError('Priority references or original/selection binding changed')
    return original
