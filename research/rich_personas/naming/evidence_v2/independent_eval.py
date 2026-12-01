"""Independent evaluation gate; missing review data is not a successful test."""
import math

def evaluate(records, sources, predictions, training_groups):
    if not records:
        return {'status':'unavailable','n':0,'accuracy':None,'ece':None,
                'reason':'No independently reviewed, group-disjoint name observations supplied'}
    rows=[]
    for r in records:
        source=sources.get(r.get('source_id'),{})
        if source.get('review_status')!='independently_reviewed' or source.get('observation_type')!='naming_tradition_association':
            raise ValueError('Independent benchmark needs reviewed naming-association evidence')
        if not r.get('group') or r['group'] in training_groups:
            raise ValueError('Independent benchmark overlaps training or lacks group lineage')
        values=predictions[r['id']]
        if not values or any(not math.isfinite(v) or v<0 for v in values.values()) or abs(sum(values.values())-1)>1e-6:
            raise ValueError('Invalid predictive scores')
        guess=max(values,key=values.get);correct=guess in {k for k,v in r['memberships'].items() if v>0}
        rows.append((max(values.values()),correct))
    result={'status':'measured','n':len(rows),'accuracy':sum(v for _,v in rows)/len(rows),
            'score_semantics':'Predictive scores; evaluation alone is not model promotion',
            'coverage_levels':[],'reliability_bins':[]}
    for threshold in (0.,.4,.6,.8,.9,.95):
        selected=[v for p,v in rows if p>=threshold]
        result['coverage_levels'].append({'threshold':threshold,'coverage':len(selected)/len(rows),'n':len(selected),
                                         'accuracy':sum(selected)/len(selected) if selected else None})
    ece=0.
    for i in range(10):
        selected=[(p,v) for p,v in rows if int(min(p,.999999)*10)==i]
        if selected:
            score=sum(p for p,_ in selected)/len(selected);acc=sum(v for _,v in selected)/len(selected)
            ece+=len(selected)/len(rows)*abs(score-acc)
            result['reliability_bins'].append({'lower':i/10,'n':len(selected),'mean_score':score,'accuracy':acc})
    result['ece']=ece
    return result
