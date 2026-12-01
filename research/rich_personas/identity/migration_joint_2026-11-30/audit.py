"""Audit published SCB joint counts; never replace suppressed cells with zero."""
import hashlib
import itertools
import json
import math
from pathlib import Path

ROOT=Path(__file__).resolve().parent
d=json.loads((ROOT/'data.json').read_text())
receipt=json.loads((ROOT/'data_receipt.json').read_text())
assert hashlib.sha256((ROOT/'data.json').read_bytes()).hexdigest()==receipt['response_sha256']
assert hashlib.sha256((ROOT/'query.json').read_bytes()).hexdigest()==receipt['query_sha256']
dims=d['id'];sizes=d['size']
strides=[math.prod(sizes[i+1:]) for i in range(len(sizes))]
indices={k:d['dimension'][k]['category']['index'] for k in dims}
values={k:list(indices[k]) for k in dims}
assert len(d['value'])==math.prod(sizes)==16632
assert all(v is None or (isinstance(v,int) and v>=0) for v in d['value'])
assert all(d.get('status',{}).get(str(i))=='..' for i,v in enumerate(d['value']) if v is None)
assert all(d['value'][int(i)] is None for i in d.get('status',{}))

def at(coords):
    offset=sum(indices[k][coords[k]]*strides[i] for i,k in enumerate(dims))
    return d['value'][offset]

totals={'Fodelseregion':'200','Bosattning':'500','Vistelsetid':'TOT','Kon':'TOT2','Alder':'totalt'}
checks=[]
for axis,total in totals.items():
    others=[k for k in dims if k!=axis]
    children=[v for v in values[axis] if v!=total]
    for vals in itertools.product(*(values[k] for k in others)):
        coords=dict(zip(others,vals));observed=at({**coords,axis:total})
        if observed is None:continue
        counts=[at({**coords,axis:v}) for v in children]
        low=sum(v for v in counts if v is not None);upper=low+5*counts.count(None)
        checks.append({'axis':axis,'coordinates':coords,'published_total':observed,
                       'sum_lower':low,'sum_upper':upper,'compatible':low<=observed<=upper})

base={'Vistelsetid':'TOT','Kon':'TOT2','Alder':'totalt','ContentsCode':'000003FE','Tid':'2024'}
rows=[]
for region in ['020','030','040','050','100']:
    total=at({**base,'Fodelseregion':region,'Bosattning':'500'})
    row={'region':region,'label':d['dimension']['Fodelseregion']['category']['label'][region],
         'total':total,'groups':{}}
    for g in ['100','115','125','155','160']:
        count=at({**base,'Fodelseregion':region,'Bosattning':g})
        row['groups'][g]={'label':d['dimension']['Bosattning']['category']['label'][g],
                         'count':count,'fraction':None if count is None else count/total}
    rows.append(row)

result={'cells':len(d['value']),'suppressed_cells':d['value'].count(None),
        'missing_cells_are_zero':False,'suppression_interval':[0,5],
        'marginal_checks':len(checks),'incompatible_marginals':[c for c in checks if not c['compatible']],
        'region_ground_marginals':rows,
        'scope':'2024 population stock; broad regions and latest registered grounds; not first-migration motives, individual countries or current professions.',
        'integration':'not activated; boundaries differ from current 2025 component model'}
(ROOT/'audit.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
(ROOT/'marginal_checks.json').write_text(json.dumps(checks,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({k:result[k] for k in ['cells','suppressed_cells','marginal_checks']}))
print('incompatible_marginals',len(result['incompatible_marginals']))
