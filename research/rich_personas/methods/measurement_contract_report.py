"""Verify and render all completed or terminally failed comparison cases."""
import copy
import html
import json
import re
from pathlib import Path
import measurement_contract_run as exp

RUN=exp.RUN
OUT=RUN/'report'
ASSESSMENT=RUN/'editorial_assessment.json'

def run():
    cases=exp.frozen();checks=[];profiles=[];failures=[];paths={}
    def check(name,value):
        if not value:raise AssertionError(name)
        checks.append(name)
    for i,c in enumerate(cases):
        for arm in exp.ARMS:
            root=RUN/arm if i==0 else RUN/'completion'/arm
            ident=c['row']['id'];path=root/'profiles'/f'{ident}.json';bad=root/'failures'/f'{ident}.json'
            if not path.exists():
                check('terminal case '+ident+arm,bad.exists())
                failures.append(exp.read(bad));continue
            p=exp.read(path);profiles.append(p);paths[(ident,arm)]=path
            for k in ['id','base','initial_components','selected_components','established_work','work_record','personality_joint_state']:
                check(ident+arm+' preserved '+k,p.get(k)==c['profile'].get(k))
            life=exp.read(root/'stages'/ident/'life.json')['result']
            check(ident+arm+' life reconstruction',exp.material.assemble_life(c['core'],life,'notes')==p['life_record'])
            check(ident+arm+' life validation',not exp.validator(c)(life))
            for stage,system,payload in [('life',c['system'],c['payloads'][arm]),('prose',exp.guide.SYSTEM,exp.writer_payload(c,p['life_record'],arm)[0])]:
                received=exp.read(root/'stages'/ident/f'{stage}.attempt1.json')['receipt']
                request=received['request']
                check(ident+arm+stage+' exact dispatched messages',request['messages']==exp.messages(system,payload))
                check(ident+arm+stage+' request settings',request['model']==exp.MODEL and request['temperature']==.7 and request['max_tokens']==8192 and request['chat_template_kwargs']=={'enable_thinking':False})
            prose=exp.read(root/'stages'/ident/'prose.json')['result']
            check(ident+arm+' exact writer text',exp.normalize_prose(prose)=={k:p[k] for k in ['texts','skills_and_expertise_list','hobbies_and_interests_list']})
    receipts=[];usage={'prompt_tokens':0,'completion_tokens':0,'total_tokens':0};known_http=0
    for path in RUN.glob('**/*.attempt1.json'):
        r=exp.read(path)['receipt'];known_http+=1+len(r.get('transport_errors',[]))
        for k in usage:usage[k]+=r.get('usage',{}).get(k,0)
        receipts.append({'path':str(path.relative_to(RUN)), 'sha256':exp.sha(path),'usage':r.get('usage'),
                         'transport_errors':r.get('transport_errors',[]),'elapsed_seconds':r['elapsed_seconds']})
    terminal_transport_attempts=0
    for f in failures:
        error=f.get('error','')
        if 'Inference failed: ' in error:
            errs=json.loads(error.split('Inference failed: ',1)[1]);terminal_transport_attempts+=len(errs)
    audit={'status':'complete_comparison_outputs' if not failures else 'comparison_with_terminal_failures',
        'completed_profiles':len(profiles),'fields':sum(len(p['texts']) for p in profiles),'lists':2*len(profiles),
        'completed_receipts':len(receipts),'reported_usage':usage,'known_http_attempts_with_completed_receipts':known_http,
        'terminal_transport_attempts_without_response':terminal_transport_attempts,
        'host_interrupted_stage_dispatches':2,'host_interrupted_http_attempts_range':[2,6],
        'total_http_attempts_range':[known_http+terminal_transport_attempts+2,known_http+terminal_transport_attempts+6],
        'usage_limitation':'Reported tokens exclude unknown usage from interrupted/failed HTTP attempts; never claim total billable usage.',
        'failed_cases':failures,'verification_checks':len(checks),'checks':checks,'receipts':receipts,
        'acceptance':'not established by mechanical verification'}
    OUT.mkdir(exist_ok=True)
    exp.pipeline.write_json(OUT/'verification.json',audit)
    (OUT/'profiles.jsonl').write_text(''.join(json.dumps(p,ensure_ascii=False)+'\n' for p in profiles))
    assessment=exp.read(ASSESSMENT)
    check('editorial coverage',set(assessment['people'])=={c['row']['id'] for c in cases})
    e=html.escape
    css='''body{font:17px/1.6 system-ui;color:#19303b;background:#f4f7f8;margin:0}main{max-width:1200px;margin:auto;padding:36px 24px}h1{font-size:2.4rem;line-height:1.2}h2{margin-top:2.5em}a{color:#075b62}.card,article{background:white;border:1px solid #d0dce0;border-radius:10px;padding:24px;margin:20px 0}.pair{display:grid;grid-template-columns:1fr 1fr;gap:26px}.pair h3{border-bottom:1px solid #d0dce0;padding-bottom:8px}.muted{color:#526773}pre{white-space:pre-wrap;overflow-wrap:anywhere;font:inherit}details{margin:16px 0}summary{cursor:pointer;font-weight:600}code{overflow-wrap:anywhere;font-size:.85rem}@media(max-width:700px){.pair{grid-template-columns:1fr}main{padding:20px 14px}.card,article{padding:16px}}'''
    parts=[f'<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Measurement contracts — matched comparison</title><style>{css}</style><main><p class="muted">30 November 2026 · development comparison</p><h1>Do explicit measurement types improve the portraits?</h1><p>{e(assessment["decision"])}</p><div class="card"><p>{e(assessment["summary"])}</p><p>{len(profiles)} complete portraits · {audit["fields"]} fields · MECHANICAL_CHECK_COUNT mechanical checks. These checks do not establish writing quality.</p><p>Reported provider usage: {usage["total_tokens"]:,} tokens from completed receipts. HTTP attempts: {audit["total_http_attempts_range"][0]}–{audit["total_http_attempts_range"][1]}, including two host-interrupted requests with unknown outcomes. Missing-response usage is unknown. The initial stage-level call cap did not bound the client’s internal transport retries.</p><p><a href="verification.json">Execution and preservation evidence</a> · <a href="../editorial_assessment.json">Editorial assessment</a> · <a href="../../../../research/rich_personas/methods/MEASUREMENT_CONTRACT_PLAN_2026-11-30.md">Predeclared plan</a></p></div>']
    for c in cases:
        ident=c['row']['id'];name=c['profile']['base']['name'];a=assessment['people'][ident]
        parts.append(f'<article id="{ident}"><h2>{e(name)}</h2><p><strong>{e(a["preference"])}</strong></p><p>{e(a["reading"])}</p>')
        for q in a.get('quotes',[]):
            path=paths.get((ident,q['arm']))
            check('quote '+ident+q['quote'],path is not None and q['quote'] in exp.read(path)['texts'][q['field']])
            parts.append(f'<blockquote lang="sv">{e(q["quote"])}</blockquote><small>{e(q["arm"])} · {e(q["field"])}</small>')
        parts.append('<div class="pair">')
        for arm in exp.ARMS:
            parts.append(f'<section><h3>{e(arm)}</h3>')
            path=paths.get((ident,arm))
            if not path:
                fail=next(f for f in failures if f['id']==ident and f['arm']==arm)
                parts.append(f'<p>Terminal failure retained.</p><pre>{e(fail["error"])}</pre></section>');continue
            p=exp.read(path)
            for key,value in p['texts'].items():parts.append(f'<h4>{e(key)}</h4><p lang="sv">{e(value)}</p>')
            for key in ['skills_and_expertise_list','hobbies_and_interests_list']:parts.append(f'<h4>{e(key)}</h4><pre lang="sv">{e(json.dumps(p[key],ensure_ascii=False))}</pre>')
            parts.append('<details><summary>Life material and measurement contracts</summary>')
            for detail in p['life_record']['details']:parts.append(f'<p lang="sv"><code>{e(detail["id"])}</code> {e(detail["text"])}</p>')
            for row in c['payloads'][arm]['components']['items']:
                if 'measurement_contract' in row:parts.append(f'<pre>{e(json.dumps({"id":row["id"],"measurement_contract":row["measurement_contract"]},ensure_ascii=False,indent=2))}</pre>')
            parts.append('</details></section>')
        parts.append('</div></article>')
    parts.append('<p>No source person was replaced. The original twenty-person delivery remains unchanged. These are selected development comparisons, not fresh population evaluation.</p></main></html>')
    (OUT/'report.html').write_text(''.join(parts).replace('MECHANICAL_CHECK_COUNT', str(len(checks))))
    audit['checks']=checks;audit['verification_checks']=len(checks);exp.pipeline.write_json(OUT/'verification.json',audit)
    print(json.dumps({k:audit[k] for k in ['status','completed_profiles','fields','reported_usage','total_http_attempts_range','verification_checks']}))

if __name__=='__main__':run()
