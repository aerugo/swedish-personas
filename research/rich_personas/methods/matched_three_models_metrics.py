"""Receipt-derived matched-record metrics; all paid attempts, no replay double-counting."""
import collections
import csv
import json
from pathlib import Path
import statistics
import matched_three_models_run as run
from rich_pipeline import StageRunner, digest
from rich_writer_interface import normalize_prose
from rich_report import FIELDS

def collect(require_complete=False):
    rows=run.frozen();records=[];calls=[];profiles={};issues=[]
    recovery_index=run.read(run.RUN/'recoveries/index.json') if (run.RUN/'recoveries/index.json').exists() else []
    for key in run.MODELS:
        dirs=[run.RUN/'arms'/key]+[run.RUN/x['path'] for x in recovery_index if x['arm']==key]
        for i,row in enumerate(rows):
            ident=row['id'];timings=[];paths=[];current=None;profile_path=None
            for folder in dirs:
                t=folder/'timings'/(ident+'.json')
                if t.exists():timings.append({'path':str(t.relative_to(run.RUN)),**run.read(t)})
                p=folder/'profiles'/(ident+'.json')
                if p.exists():current=run.read(p);profile_path=p
                paths.extend(sorted((folder/'stages'/ident).glob('*.attempt*.json')))
            rowcalls=[];unknown=[];replayed=0;normalizations=[]
            for path in paths:
                a=run.read(path);stage=path.name.split('.')[0];number=int(path.stem.split('attempt')[1])
                StageRunner.validate_saved_attempt(path.parent,ident,stage,number,a,require=True)
                r=a['receipt'];q=r['request'];assert q['model']==run.MODELS[key]['model']
                assert json.loads(r['raw_response'])==r['response']
                assert r['response'].get('model')==q['model'], 'Response model differs from requested experiment arm'
                if a.get('reused_from'):
                    source=Path(a['reused_from']['path']);assert run.sha(source)==a['reused_from']['sha256']
                    assert run.read(source)['receipt']==r;replayed+=1;continue
                usage=r.get('usage',{});known=all(type(usage.get(k)) is int for k in ['prompt_tokens','completion_tokens','total_tokens'])
                if known:assert usage['prompt_tokens']+usage['completion_tokens']==usage['total_tokens']
                c={'person_id':ident,'person_index':i+1,'arm':key,'stage':stage,'attempt':number,
                   'path':str(path.relative_to(run.RUN)),'sha256':run.sha(path),'usage_known':known,
                   'prompt_tokens':usage.get('prompt_tokens'),'completion_tokens':usage.get('completion_tokens'),
                   'total_tokens':usage.get('total_tokens'),'reasoning_tokens':usage.get('completion_tokens_details',{}).get('reasoning_tokens'),
                   'elapsed_seconds':r['elapsed_seconds'],'started_utc':r.get('started_utc'),
                   'max_tokens':q['max_tokens'],'temperature':q['temperature'],
                   'finish_reason':(r.get('response',{}).get('choices') or [{}])[0].get('finish_reason'),
                   'request_model':q['model'],'response_model':r['response'].get('model'),
                   'request_options':{k:q[k] for k in ['reasoning_effort','chat_template_kwargs'] if k in q},
                   'settings_deviation':q.get('reasoning_effort')!=run.MODELS[key]['reasoning_effort'] or q.get('chat_template_kwargs',{}).get('enable_thinking')!=run.MODELS[key]['enable_thinking'],
                   'request_sha256':r.get('request_sha256'),'http_attempts':r['http_attempts']}
                rowcalls.append(c);calls.append(c)
            for folder in dirs:
                for d in (folder/'stages'/ident).glob('*.dispatch*.json'):
                    if not d.with_name(d.name.replace('.dispatch','.attempt')).exists():unknown.append(str(d.relative_to(run.RUN)))
                for s in (folder/'stages'/ident).glob('*.json'):
                    if s.stem not in ['life','work','temperament','prose']:continue
                    data=run.read(s)
                    for attempt in data.get('validation_attempts',[]):
                        normalizations.extend({'file':str(s.relative_to(run.RUN)),'change':n} for n in attempt.get('normalization',[]))
            if current:
                assert current['id']==ident and current['base']==row['base']
                assert current['initial_components']==current['selected_components']==row['components']['assignments']
                assert set(current['texts'])==set(FIELDS) and all(t.strip() for t in current['texts'].values())
                assert not current['editor_invoked'] and current['believability'] is None
                for field in ['skills_and_expertise_list','hobbies_and_interests_list']:assert current[field]
                folder=profile_path.parent.parent/'stages'/ident
                assert current['life_record']==run.read(folder/'life.json')['result']
                for k,v in normalize_prose(run.read(folder/'prose.json')['result']).items():assert current[k]==v
                profiles[(ident,key)]=current
            known=bool(rowcalls) and all(c['usage_known'] for c in rowcalls) and not unknown
            known_sums={k:sum(c[k] or 0 for c in rowcalls) for k in ['prompt_tokens','completion_tokens','total_tokens']}
            active=sum(t['active_wall_seconds'] for t in timings)
            rec={'person_index':i+1,'person_id':ident,'name':row['base']['name'],'age':row['base']['age'],'kommun':row['base']['kommun'],
                'arm':key,'model':run.MODELS[key]['model'],'model_label':run.MODELS[key]['label'],
                'status':'complete' if current else 'incomplete','completed_without_recovery':bool(current and len(timings)==1),
                'active_wall_seconds':round(active,3),'initial_wall_seconds':timings[0]['active_wall_seconds'] if timings else None,
                'recovery_wall_seconds':round(sum(t['active_wall_seconds'] for t in timings[1:]),3),
                'inference_seconds':round(sum(c['elapsed_seconds'] for c in rowcalls),3) if not unknown else None,
                'known_inference_seconds':round(sum(c['elapsed_seconds'] for c in rowcalls),3),
                'prompt_tokens':known_sums['prompt_tokens'] if known else None,
                'completion_tokens':known_sums['completion_tokens'] if known else None,
                'total_tokens':known_sums['total_tokens'] if known else None,'known_token_subtotals':known_sums,
                'prompt_tokens_known':known_sums['prompt_tokens'],'completion_tokens_known':known_sums['completion_tokens'],'total_tokens_known':known_sums['total_tokens'],
                'reasoning_tokens_reported':sum(c['reasoning_tokens'] or 0 for c in rowcalls),
                'reasoning_usage_coverage':sum(c['reasoning_tokens'] is not None for c in rowcalls),
                'calls':len(rowcalls)+len(unknown),'receipted_calls':len(rowcalls),'schema_retry_calls':sum(c['attempt']>1 for c in rowcalls),
                'replayed_receipts':replayed,'settings_deviation':any(c['settings_deviation'] for c in rowcalls),'settings_deviation_calls':sum(c['settings_deviation'] for c in rowcalls),'tokens_complete':known,'unreceipted_dispatches':unknown,
                'words':sum(len(t.split()) for t in current['texts'].values()) if current else None,
                'profile_path':str(profile_path.relative_to(run.RUN)) if profile_path else None,
                'profile_sha256':run.sha(profile_path) if profile_path else None,
                'timings':timings,'normalizations':normalizations}
            assert active+1>=rec['known_inference_seconds'] or len(timings)==0,rec
            records.append(rec)
    records.sort(key=lambda r:(r['person_index'],list(run.MODELS).index(r['arm'])))
    summaries=[]
    for key in run.MODELS:
        rs=[r for r in records if r['arm']==key];complete=all(r['tokens_complete'] for r in rs)
        summaries.append({'arm':key,'label':run.MODELS[key]['label'],'completed':sum(r['status']=='complete' for r in rs),
            'completed_without_recovery':sum(r['completed_without_recovery'] for r in rs),'n':len(rs),
            'mean_active_wall_seconds':statistics.mean(r['active_wall_seconds'] for r in rs),
            'median_active_wall_seconds':statistics.median(r['active_wall_seconds'] for r in rs),
            'min_active_wall_seconds':min(r['active_wall_seconds'] for r in rs),'max_active_wall_seconds':max(r['active_wall_seconds'] for r in rs),
            'total_active_wall_seconds':sum(r['active_wall_seconds'] for r in rs),
            'prompt_tokens':sum(r['prompt_tokens'] for r in rs) if complete else None,
            'completion_tokens':sum(r['completion_tokens'] for r in rs) if complete else None,
            'total_tokens':sum(r['total_tokens'] for r in rs) if complete else None,
            'tokens_complete':complete,'known_token_subtotals':{k:sum(r['known_token_subtotals'][k] for r in rs) for k in ['prompt_tokens','completion_tokens','total_tokens']},
            'unknown_usage_dispatches':sum(len(r['unreceipted_dispatches']) for r in rs),'records_with_settings_deviations':sum(r['settings_deviation'] for r in rs),
            'calls':sum(r['calls'] for r in rs),'schema_retry_calls':sum(r['schema_retry_calls'] for r in rs),
            'mean_words':statistics.mean(r['words'] for r in rs if r['words'] is not None) if any(r['words'] is not None for r in rs) else None})
    if require_complete:assert len(profiles)==30,[(r['name'],r['arm'],r['status'],r['unreceipted_dispatches']) for r in records if r['status']!='complete' or not r['tokens_complete']]
    result={'comparison':run.read(run.RUN/'comparison.json'),'records':records,'summary':summaries,'calls':calls,'unknown_usage_dispatches':sum(len(r['unreceipted_dispatches']) for r in records),
            'completed':len(profiles),'expected':30,'sampled_people':10,'same_draw_verified':True,
            'definitions':{'active_wall_seconds':'Sum of observed job durations across initial/recovery phases, including inference, schema retries and local processing; excludes queue time before a job and time between recovery phases.',
             'inference_seconds':'Sum of client-observed HTTP request durations for all fresh attempts, including failed schema attempts.',
             'prompt_tokens':'Provider-reported input tokens summed across all fresh attempts; replayed receipts excluded.',
             'completion_tokens':'Provider-reported output tokens, including reasoning where charged/reported by provider; not just biography tokens.',
             'reasoning_tokens_reported':'Subset of output tokens where separately reported. Missing reasoning counts are not evidence of zero reasoning.',
             'comparability':'Different tokenizers, model settings and provider hardware/load. One run per person/model, no latency confidence claim.'}}
    run.pipeline.write_json(run.RUN/'metrics.json',result)
    for arm in run.MODELS:
        ordered=[profiles[(r['id'],arm)] for r in rows if (r['id'],arm) in profiles]
        (run.RUN/('profiles_'+arm+'.jsonl')).write_text(''.join(json.dumps(p,ensure_ascii=False)+'\n' for p in ordered))
    cols=['person_index','person_id','name','age','kommun','model_label','model','status','completed_without_recovery','active_wall_seconds','initial_wall_seconds','recovery_wall_seconds','inference_seconds','prompt_tokens','completion_tokens','total_tokens','reasoning_tokens_reported','reasoning_usage_coverage','calls','schema_retry_calls','tokens_complete','settings_deviation','settings_deviation_calls','prompt_tokens_known','completion_tokens_known','total_tokens_known','known_inference_seconds','words','profile_path']
    with (run.RUN/'metrics.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=cols,extrasaction='ignore');w.writeheader();w.writerows(records)
    print(json.dumps({'completed':len(profiles),'calls':len(calls),'summary':summaries},ensure_ascii=False))
    return rows,profiles,result

if __name__=='__main__':collect(require_complete='--complete' in __import__('sys').argv)
