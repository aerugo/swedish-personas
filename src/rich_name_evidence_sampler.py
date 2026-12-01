"""Evidence-weighted pairing with exact baseline fallback and fixed marginals.

For name marginals p,q and influence r,s in [0,1], let A=sum(p*r),
B=sum(q*s). Fit H to p*r/A and q*s/B, then J=p*q-(p*r)(q*s)+A*B*H.
This preserves both marginals. An unresolved row (r=0) is EXACTLY p*q.
The model never interprets influence weights as calibrated probabilities.
"""
import copy,hashlib,json,random
from collections import defaultdict
from functools import lru_cache
from pathlib import Path
from rich_name_dependencies import DependentNameSampler,couple,digest,lock_country
from rich_names import _NameTable,apply_name
from rich_name_evidence import EvidenceInventory,PairEvidenceModel,FILES,GEOGRAPHY,DIRECTORY,key,stable_id
ROOT=Path(__file__).resolve().parents[1]
VERSION='evidence-names-2.0';KEY='evidence_names'

class EvidenceNameSampler:
    def __init__(self,root=ROOT,evidence=None,policy=None,geography=True):
        self.root=Path(root);self.base=DependentNameSampler(root)
        self.inventory=EvidenceInventory(self.base,evidence,policy,geography)
        self.pairs=PairEvidenceModel(self.inventory);self.policy=self.inventory.policy
        self.input_hashes=dict(self.base.input_hashes)
        for path in (*FILES,*GEOGRAPHY):self.input_hashes[path]=hashlib.sha256((self.root/path).read_bytes()).hexdigest()
        self.predictions={}
        prediction_path=DIRECTORY+'/predictions.json'
        if (self.root/prediction_path).exists():
            for path in (prediction_path,DIRECTORY+'/model-receipt.json'):
                self.input_hashes[path]=hashlib.sha256((self.root/path).read_bytes()).hexdigest()
            self.predictions=json.loads((self.root/prediction_path).read_text())
            receipt=json.loads((self.root/DIRECTORY/'model-receipt.json').read_text())
            if receipt['artifacts']['predictions.json']!=self.input_hashes[prediction_path]:raise ValueError('Candidate prediction artifact changed')
            if receipt.get('pairing_enabled') is not False or receipt.get('independently_calibrated') is not False:
                raise ValueError('Unsupported candidate promotion; independent evaluation required')
        self.model_sha256=digest({'inputs':self.input_hashes,'policy':self.policy,'evidence':self.inventory.evidence})
        self.sources={**self.base.sources,'name_evidence_hierarchy':{'version':VERSION,'population':'Sweden',
            'inputs':self.input_hashes,'limitations':['Classification coverage is not cultural accuracy.','Influence is a declared weight, not calibrated confidence.','Candidate encoder predictions are not used in pairing.']}}
        self.info={};self.signatures={};paired_surnames={n for cs in self.pairs.counts.values() for n in cs}
        for role,text in self.inventory.vocabulary:
            d=self.inventory.decision(text,role);r=d['pairing_influence'];pair_id=None
            if role=='given' and key(text) in self.pairs.counts:
                n=sum(self.pairs.counts[key(text)].values());r=max(r,n/(n+self.pairs.prior));pair_id=key(text)
            elif role=='family' and key(text) in paired_surnames:
                r=max(r,self.policy['reviewed_association_influence']);pair_id=key(text)
            signature={'memberships':d['memberships'],'influence':r,'pair_id':pair_id}
            sid=digest(signature);self.signatures[sid]=signature;self.info[role,text]=sid
        self.surname_profiles=self._profiles('family',self.base.surnames)

    def _profiles(self,role,weights):
        groups=defaultdict(dict)
        for name,weight in weights.items():groups[self.info[role,name]][name]=weight
        return {k:_NameTable(v) for k,v in sorted(groups.items())}

    @lru_cache(maxsize=32)
    def surname_context(self,country):
        original=self.base.fitted('1',1990,country)
        sw={n:original['surname_marginal'][i]*w/t.total for i,g in enumerate(original['surname_groups']) for t in (self.base.surname_tables[g],) for n,w in t.weights.items()}
        st=self._profiles('family',sw);sm={g:t.total for g,t in st.items()}
        z=sum(sm.values());sm={g:v/z for g,v in sm.items()}
        return sw,st,sm

    @lru_cache(maxsize=64)
    def fitted(self,sex,year,country):
        original=self.base.fitted(sex,year,country)
        given=self.base.given_tables(sex,year)
        gw={n:original['given_marginal'][i]*w/t.total for i,g in enumerate(original['given_groups']) for t in (given[g],) for n,w in t.weights.items()}
        sw,st,sm=self.surname_context(country)
        gt=self._profiles('given',gw)
        gm={g:t.total for g,t in gt.items()}
        # Explicit normalized contextual distributions. Small summation drift is removed.
        z=sum(gm.values());gm={g:v/z for g,v in gm.items()}
        gr={g:self.signatures[g]['influence'] for g in gm};sr={g:self.signatures[g]['influence'] for g in sm}
        a=sum(gm[g]*gr[g] for g in gm);b=sum(sm[g]*sr[g] for g in sm)
        gs=[g for g in gm if gr[g]>0];ss=[s for s in sm if sr[s]>0]
        if not a or not b or len(gs)*len(ss)>1000000:
            return {'given':gt,'surname':st,'gm':gm,'sm':sm,'gr':gr,'sr':sr,'A':0.,'B':0.,'conditional':{},
                    'fit':{'maximum_marginal_error':0.,'iterations':0},'fallback':'no_reliable_mass_or_joint_capacity_limit','country':country}
        kernel=[]
        for g in gs:
            gi=self.signatures[g];row=[];empirical=None
            if gi['pair_id']:
                estimate=self.pairs.conditional(gi['pair_id'],sw)
                if estimate['trained']:
                    empirical={s:sum(estimate['probabilities'][n] for n in st[s].weights)/sm[s] for s in ss}
            for s in ss:
                si=self.signatures[s]
                assoc=sum(x*y*self.base.affinity(i,j) for i,x in gi['memberships'].items() for j,y in si['memberships'].items()) if gi['memberships'] and si['memberships'] else 1.
                row.append(empirical[s] if empirical is not None else assoc)
            kernel.append(row)
        joint,receipt=couple([gm[g]*gr[g]/a for g in gs],[sm[s]*sr[s]/b for s in ss],kernel,self.policy['fit_tolerance'],self.policy['fit_max_iterations'])
        conditional={g:{s:joint[i][j]/(gm[g]*gr[g]/a) for j,s in enumerate(ss)} for i,g in enumerate(gs)}
        return {'given':gt,'surname':st,'gm':gm,'sm':sm,'gr':gr,'sr':sr,'A':a,'B':b,'conditional':conditional,
                'fit':receipt,'fallback':None,'country':country}

    def surname_group_probabilities(self,fit,g):
        r=fit['gr'][g] if fit['A'] else 0.
        return {s:fit['sm'][s]*(1-r*fit['sr'][s])+r*fit['B']*fit['conditional'].get(g,{}).get(s,0.) for s in fit['sm']}

    def probability(self,first,last,base,assignments=(),independent=False):
        if ('given',first) not in self.info or ('family',last) not in self.info:return 0.
        f=self.fitted(*self.base.context(base,assignments));g=self.info['given',first];s=self.info['family',last]
        if g not in f['given'] or first not in f['given'][g].weights:return 0.
        p=f['gm'][g]*f['given'][g].weights[first]/f['given'][g].total
        q=f['sm'][s] if independent else self.surname_group_probabilities(f,g)[s]
        return p*q*f['surname'][s].weights[last]/f['surname'][s].total

    def inspect(self,text,role='unknown'):
        d=self.inventory.decision(text,role);d['prediction']=copy.deepcopy(self.predictions.get(stable_id(role,text)))
        if d['prediction'] is not None:
            d['prediction']['unlisted_candidate_score_mass']=max(0.,1-sum(d['prediction']['candidate_memberships'].values()))
            d['prediction']['unlisted_baseline_score_mass']=max(0.,1-sum(d['prediction']['baseline_candidate_memberships'].values()))
        return d

    def sample(self,base,seed,assignments=()):
        context=self.base.context(base,assignments);f=self.fitted(*context)
        rng=random.Random(f'{VERSION}:{seed}:{base["uuid"]}')
        g,dg=_NameTable(f['gm']).sample(rng);first,df=f['given'][g].sample(rng)
        r=f['gr'][g] if f['A'] else 0.;branch_probability=r*f['B'];u=rng.random();association=u<branch_probability
        distribution=f['conditional'][g] if association else {s:f['sm'][s]*(1-r*f['sr'][s]) for s in f['sm']}
        s,ds=_NameTable(distribution).sample(rng);last,dl=f['surname'][s].sample(rng)
        first_evidence=self.inspect(first,'given');last_evidence=self.inspect(last,'family')
        receipt={'version':VERSION,'model_sha256':self.model_sha256,'rng_scope':f'{VERSION}:{seed}:{base["uuid"]}',
            'context':{'registered_sex_code':context[0],'birth_year':context[1],'birth_country':context[2]},
            'given_evidence':first_evidence,'family_evidence':last_evidence,
            'pairing':{'method':'smoothed_observed_pairs_or_soft_membership_coupling','given_influence':r,'family_influence':f['sr'][s],
                'influence_is_confidence':False,'baseline_fallback_probability':1-branch_probability,
                'branch':'association' if association else 'baseline_residual',
                'unresolved_is_exact_baseline':r==0,'conditional_group_probabilities':self.surname_group_probabilities(f,g),
                'pair_source_ids':sorted(self.pairs.sources.get(key(first),[])),
                'pairing_model_trained':bool(self.pairs.counts),'candidate_encoder_used':False,
                'family_history':'unestablished','population_validated':False,'capacity_fallback':f['fallback']},
            'draws':{'given_group':dg,'given_name':df,'branch':{'uniform':u,'association_probability':branch_probability},'family_group':ds,'family_name':dl},
            'pair_probability':self.probability(first,last,base,assignments),
            'independent_pair_probability':self.probability(first,last,base,assignments,True),'fit':f['fit'],
            'limitations':['Reviewed associations, observed pairs and independent calibration may be unavailable; consult evidence statuses.',
                'Provisional labels and compatibility weights are assumptions; predictions are not promoted.',
                'Historical contextual marginals are preserved, not certified current population frequencies.']}
        source_ids=sorted(self.sources)
        return {'name':first+' '+last,'first_name':first,'last_name':last,'receipt':receipt,'sources':self.sources,
            'assignments':[{'attribute':a,'value':v,'origin':'model_prior_assignment','source_ids':source_ids,
                'sampling':{'version':VERSION,'model_sha256':self.model_sha256,'receipt_location':'base.naming_receipt'},
                'interpretation':'Fictional identifier with explicit evidence and uncertainty; not personal identity evidence'}
                for a,v in [('fictional_given_name',first),('fictional_surname',last)]]}

    def apply(self,base,seed,assignments=()):return apply_name(base,self.sample(base,seed,assignments))
    def metadata(self):return {'version':VERSION,'model_sha256':self.model_sha256,'policy':self.policy,'processing_coverage':'all Unicode text',
        'generation_support':'unchanged SCB vocabulary','independently_calibrated':False,'encoder_predictions_for_pairing':False,
        'pair_counts_available':bool(self.pairs.counts),'provisional_labels_are_independently_reviewed':False}


def reconstruct(run,manifest,registry):
    declared=manifest.get('generation_contract',{}).get(KEY)
    if declared is None:
        if KEY in registry or manifest.get('name_model')=='evidence':raise ValueError('Evidence naming has no declared contract')
        return None
    if declared!=VERSION or manifest.get('name_model')!='evidence':raise ValueError('Invalid evidence naming contract')
    model=EvidenceNameSampler(Path(run)/'source_inputs')
    if registry.get(KEY)!=model.metadata():raise ValueError('Evidence naming registry changed')
    if any(registry.get('sources',{}).get(k)!=v for k,v in model.sources.items()):raise ValueError('Evidence source metadata changed')
    for path,sha in model.input_hashes.items():
        if registry.get('input_hashes',{}).get(path)!=sha or manifest.get('source_input_hashes',{}).get(path)!=sha:raise ValueError('Evidence input changed: '+path)
    for name in ('rich_name_evidence','rich_name_evidence_sampler','rich_name_dependencies','rich_names'):
        path='src/'+name+'.py'
        if manifest.get('source_code_hashes',{}).get(path)!=hashlib.sha256((ROOT/path).read_bytes()).hexdigest():raise ValueError('Evidence code changed; use frozen source: '+path)
    return model


def validate_row(row,profile,model):
    if model is None:
        if row['base'].get('naming_receipt',{}).get('version')==VERSION:raise ValueError('Undeclared evidence name receipt')
        return
    from grounded_population import PopulationSampler
    if not hasattr(model,'original'):model.original=PopulationSampler(model.root)
    expected=model.apply(model.original.sample_one(row['seed'],row['index']),row['seed'],row['components']['assignments'])
    if row['base']!=expected or profile.get('base')!=expected:raise ValueError('Evidence naming exact reconstruction mismatch')
    original=model.base.context(row['base'],row['components']['assignments'])
    for assignments in (row['components']['assignments'],profile.get('selected_components',[])):
        if model.base.context(row['base'],assignments)!=original:raise ValueError('Conditioning country changed')
        if any(a.get('editable') is not False for a in assignments if a['id']=='foreign_birth_country'):raise ValueError('Evidence country must stay fixed')
