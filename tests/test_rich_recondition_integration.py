"""Real generation/export plumbing with explicitly synthetic offline responses."""
import copy
import hashlib
import json
import tempfile
import unittest
from pathlib import Path

import pyarrow.parquet as pq

import rich_pipeline as rp
import rich_export as ex
import rich_believability as belief
import rich_styleguide as guide
import rich_temperament_aspects as temperament
from rich_crime_history import PARENT,FRAUD
from rich_recondition_integration import KEY,ReconditioningContext,reconstruct
from rich_personality_history_integration import prepare
from rich_personality_joint import JointPersonalitySampler
from rich_run_inputs import request_policy,freeze_request_inputs,freeze_hashes
from test_rich_styleguide import raw_prose
from provenance_parity import refresh_implementation_provenance, refresh_joint_state_provenance

ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT/'artifacts/rich/gemma_integrated30_fresh12_budget_recovered'


class OfflineClient:
    model='offline-reconditioning-integration-test'
    url='offline://reconditioning-integration-test'

    def __init__(self,profile,score,proposal):
        self.profile,self.score,self.proposal=profile,score,proposal
        self.calls=[]

    def chat(self,messages,**options):
        system=messages[0]['content']
        if system==belief.SYSTEM:result={'score':self.score}
        elif system==rp.editor_system(report_fixed_conflicts=True):result=self.proposal
        elif system==temperament.SYSTEM:result=self.profile['temperament_tolkning']
        elif system.startswith('Du bygger ett rikt livsunderlag'):
            result=copy.deepcopy(self.profile['life_record'])
            # This fixture tests source/reference mechanics, not prose fidelity.
            # History-specific inventions are absent from the fixture life.
            result['major_attributes']=[a for a in result['major_attributes'] if not set(a.get('component_ids',[]))&{PARENT,FRAUD}]
            result['details']=[a for a in result['details'] if not set(a.get('anchor_ids',[]))&{PARENT,FRAUD}]
        elif system==guide.SYSTEM:result=raw_prose()
        else:raise AssertionError('Unexpected extra inference stage')
        request={'model':self.model,'messages':copy.deepcopy(messages),**options};self.calls.append(request)
        return {'text':json.dumps(result,ensure_ascii=False),'model':self.model,'endpoint':self.url,
                'request':request,'request_sha256':hashlib.sha256(json.dumps(request,ensure_ascii=False).encode()).hexdigest()}


class ReconditioningIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        archived_registry=ex.read_json(SOURCE/'registry.json')
        archived_rows=ex.read_json(SOURCE/'sampled.json')
        manifest=ex.read_json(SOURCE/'manifest.json')
        rows,cls.registry=rp.sample_rich(manifest['n'],manifest['seed'],recipe=manifest['recipe'],
            persist_joint_state=True,name_model='independent',resource_strength=manifest['resource_strength'])
        # Rebuild operational hashes under this runtime, then compare every source
        # value, fitted probability, uniform draw and persisted latent coordinate.
        check=unittest.TestCase()
        check.assertEqual(json.loads(json.dumps(cls.registry)),
            refresh_implementation_provenance(archived_registry,archived_registry))
        check.assertEqual(rows,[refresh_joint_state_provenance(r,archived_registry) for r in archived_rows])
        cls.row=next(r for r in rows if r['personality_joint_state']['status']=='persisted')
        cls.source=next(p for p in ex.read_jsonl(SOURCE/'profiles.jsonl') if p['id']==cls.row['id'])
        m=cls.registry['personality_joint_module']
        joint=JointPersonalitySampler(m['target_weights'],strength=1,target_scope=m['target']['target_scope'])
        cls.context=ReconditioningContext(prepare(joint,copy.deepcopy(cls.registry)))

    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);self.root=Path(tmp.name)

    def proposal(self,edit=False,other=False):
        values={a['id']:a['value'] for a in self.row['components']['assignments']}
        changes=[]
        if edit:
            changes=[(PARENT,'no' if values[PARENT]=='yes' else 'yes')]
            if values[FRAUD]=='yes':changes.append((FRAUD,'no'))
        if other:changes.append(('belief_in_god','no' if values['belief_in_god']=='yes' else 'yes'))
        return {'classification':'incoherent' if changes else 'unusual_credible',
            'reason':'Constructed offline test decision, not a real plausibility assessment.',
            'edits':[{'id':k,'value':v,'basis':'model_judgment','reason':'Offline integration test intervention.'} for k,v in changes],
            'retained_unusual':[],'unresolved_fixed_conflicts':[]}

    def make_run(self,name='run',*,score=4,edit=False,other=False,enabled=True,editor=True,stale=False):
        run=self.root/name;run.mkdir()
        client=OfflineClient(self.source,score,self.proposal(edit,other))
        hashes=rp.source_code_hashes()
        source_inputs=dict(self.registry['input_hashes'])
        source_inputs.update(ex.read_json(ROOT/'data/grounded_sources/manifest.json')['files'])
        source_inputs['data/grounded_sources/manifest.json']=ex.file_hash(ROOT/'data/grounded_sources/manifest.json')
        manifest={'recipe':self.row['recipe'],'n':1,'seed':self.row['seed'],'editor':'on' if editor else 'off',
            'model':client.model,'review_model':None,'cohort_role':'development','narrative_seed':0,
            'request_policy':request_policy(client.model),'source_code_hashes':hashes,
            'source_input_hashes':source_inputs,'sample_sha256':rp.digest([self.row]),
            'registry_sha256':rp.digest(self.registry),'writer_style':guide.STYLE,
            'writer_contract':rp.writer_contract(guide.STYLE,integrated=True),
            'generation_contract':rp.generation_contract(guide.STYLE,recipe=self.row['recipe'],
                editorial_material=True,persist_joint_state=True,recondition_history=enabled)}
        for n,v in (('manifest',manifest),('registry',self.registry),('sampled',[self.row]),('failures',[])):
            ex.write_json(run/(n+'.json'),v)
        for p,h in hashes.items():
            target=run/'code_snapshot'/p;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes((ROOT/p).read_bytes())
        freeze_hashes(ROOT,run/'source_inputs',source_inputs);freeze_request_inputs(run,manifest['request_policy'])
        ctx=reconstruct(run,manifest,self.registry)
        if stale:
            folder=run/'stages'/self.row['id'];folder.mkdir(parents=True,exist_ok=True)
            (folder/'life.json').write_text('{"old":true}')
        p=rp.run_person(self.row,run,client,editor=editor,writer_style=guide.STYLE,
            life_material='concrete-notes',recipe=self.row['recipe'],history_reconditioning=ctx)
        (run/'profiles.jsonl').write_text(json.dumps(p,ensure_ascii=False)+'\n')
        return run,p,client

    def test_actual_changed_path_exports_all_fields_and_keeps_original_state(self):
        original=rp.digest(self.row)
        run,p,client=self.make_run(score=1,edit=True,other=True)
        self.assertEqual(ex.load_run(run)['profiles'],[p])
        self.assertEqual(p[KEY]['status'],'reconditioned')
        self.assertEqual(p['initial_components'],self.row['components']['assignments'])
        self.assertEqual(p['personality_joint_state'],self.row['personality_joint_state'])
        new={a['id']:a for a in p['selected_components']}
        self.assertEqual(new[PARENT]['origin'],'model_plausibility_edit')
        self.assertEqual(new['belief_in_god']['origin'],'model_plausibility_edit')
        expected_scores=new['personality_bfas_aspects']['value']
        request=next(c for c in client.calls if c['messages'][0]['content']==temperament.SYSTEM)
        self.assertEqual(json.loads(request['messages'][1]['content']),expected_scores)
        result=ex.export_run(run,self.root/'export.parquet',allow_development=True)
        self.assertEqual(result['dropped_records'],0)
        exported=pq.read_table(self.root/'export_hub.parquet').to_pylist()[0]
        self.assertEqual({f:exported[f] for f in ex.FIELDS},p['texts'])
        self.assertEqual(rp.digest(self.row),original)
        self.assertEqual(len(client.calls),5)

    def test_no_action_requests_match_disabled_option_and_score1_keep_exports(self):
        enabled,p,a=self.make_run('enabled')
        disabled,q,b=self.make_run('disabled',enabled=False)
        self.assertEqual(a.calls,b.calls)
        self.assertEqual(p['texts'],q['texts'])
        self.assertEqual(p['selected_components'],p['initial_components'])
        self.assertEqual(ex.load_run(enabled)['profiles'],[p])
        self.assertEqual(ex.load_run(disabled)['profiles'],[q])
        kept,k,c=self.make_run('kept',score=1)
        self.assertEqual(k[KEY]['status'],'unchanged_link')
        self.assertTrue(k['editor_invoked'])
        self.assertEqual(k['selected_components'],k['initial_components'])
        self.assertEqual(ex.load_run(kept)['profiles'],[k])
        off,o,d=self.make_run('off',editor=False)
        self.assertIsNone(o['believability'])
        self.assertEqual(ex.load_run(off)['profiles'],[o])

    def test_stale_files_and_changed_post_edit_state_cannot_be_accepted(self):
        with self.assertRaisesRegex(ValueError,'stale downstream'):
            self.make_run('stale',score=1,edit=True,stale=True)
        run,p,_=self.make_run('valid',score=1,edit=True)
        folder=run/'stages'/p['id'];tx=p[KEY]['transaction']
        tx['changes']['domains']['extraversion']+=1
        tx['transaction_sha256']=rp.digest({k:v for k,v in tx.items() if k!='transaction_sha256'})
        ex.write_json(folder/(KEY+'.json'),p[KEY])
        (run/'profiles.jsonl').write_text(json.dumps(p)+'\n')
        with self.assertRaisesRegex(ValueError,'receipt lost or changed'):ex.load_run(run)


if __name__=='__main__':unittest.main()
