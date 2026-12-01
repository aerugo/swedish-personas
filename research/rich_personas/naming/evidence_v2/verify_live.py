"""Check both fixed personas and expose exact prompts, retries and final outputs."""
import hashlib,html,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4];sys.path.insert(0,str(ROOT/'src'))
from rich_export import load_run,LISTS
from rich_name_evidence_sampler import reconstruct,validate_row
RUN=ROOT/'artifacts/rich/evidence_names_live2_recovery';PRIOR=ROOT/'artifacts/rich/evidence_names_live2';OUT=ROOT/'reports/name-evidence-2026-11-30'
def read(p):return json.loads(p.read_text())
def show(title,obj):
 value=obj if isinstance(obj,str) else json.dumps(obj,ensure_ascii=False,indent=2)
 return '<details><summary>'+html.escape(title)+'</summary><pre>'+html.escape(value)+'</pre></details>'
def main():
 bundle=load_run(RUN);manifest=read(RUN/'manifest.json');registry=read(RUN/'registry.json');model=reconstruct(RUN,manifest,registry);rows=read(RUN/'sampled.json')
 assert rows==read(PRIOR/'sampled.json') and len(rows)==2
 assert read(RUN/'summary.json')['all_people_accounted_for'] is True and read(RUN/'failures.json')==[]
 checks=[];sections=[];calls=[]
 for row in rows:
  ident=row['id'];profile=read(RUN/'profiles'/(ident+'.json'));name=row['base']['name'];validate_row(row,profile,model)
  assert len(profile['texts'])==11 and all(profile['texts'].values()) and name in '\n'.join(profile['texts'].values())
  for field in LISTS:assert isinstance(profile[field],list) and profile[field]
  old=PRIOR/'profiles'/(ident+'.json');unchanged=None
  if old.exists():
   original=read(old);unchanged=all(profile[k]==original[k] for k in ('base','life_record','texts'));assert unchanged
  checks.append({'id':ident,'name':name,'full_name_in_prose':True,'text_fields':11,'exact_naming_reconstruction':True,'completed_prior_biography_replayed_unchanged':unchanged})
  sections.append('<section><h2>'+html.escape(name)+'</h2>'+show('Full sampled record, all context and naming provenance',row))
  folder=RUN/'stages'/ident
  for stage in ['believability','editor','temperament','work','life','prose']:
   for path in sorted(folder.glob(stage+'.attempt*.json')):
    envelope=read(path);receipt=envelope['receipt'];reused=envelope.get('reused_from')
    calls.append({'id':ident,'stage':stage,'attempt':path.name,'replayed':bool(reused),'receipt_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'usage':receipt.get('usage',{}),'elapsed_seconds':receipt.get('elapsed_seconds')})
    sections.extend([show(path.name+' — every prompt and all request context',receipt['request']),show(path.name+' — complete raw response',receipt['text']),show(path.name+' — replay provenance, hashes and usage',{k:v for k,v in envelope.items() if k!='receipt'}|{k:receipt.get(k) for k in ['request_sha256','usage','elapsed_seconds']})])
   final=folder/(stage+'.json')
   if final.exists():sections.append(show(stage+' — validated output, normalization and attempt diagnostics',read(final)))
  # Deterministic contexts and prompt-selection records are also inspectable.
  for path in sorted(folder.glob('*.json')):
   if '.attempt' not in path.name and path.stem not in ['believability','editor','temperament','work','life','prose'] and not path.name.endswith('.guard.json'):
    sections.append(show(path.name+' — stage context or derivation',read(path)))
  sections.extend([show('Complete final persona record',profile),'</section>'])
 import pyarrow.parquet as pq
 export=RUN/'export/personas.parquet';table=pq.read_table(export);assert table.num_rows==2
 result={'passed':True,'scope':'Two fixed development personas; naming and pipeline/export integrity, not cultural accuracy or population acceptance','run':str(RUN),'model':manifest['model'],'thinking':False,'rows':checks,'export_rows':table.num_rows,'export_sha256':hashlib.sha256(export.read_bytes()).hexdigest(),'new_calls_in_recovery':sum(not c['replayed'] for c in calls),'replayed_receipts_in_recovery':sum(c['replayed'] for c in calls),'calls':calls,'initial_failures':read(PRIOR/'failures.json'),'final_failures':[]}
 (OUT/'live-verification.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
 page='''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Two exact evidence-name persona traces</title><style>body{font:16px/1.6 system-ui;max-width:1100px;margin:40px auto;padding:0 20px;overflow-wrap:anywhere;color:#21313d;background:#f7f9fa}section{border-top:2px solid #187569;margin:35px 0}details{margin:12px 0;background:white;padding:12px}summary{cursor:pointer;font-weight:600}pre{white-space:pre-wrap;overflow-wrap:anywhere;font-size:12px;max-height:650px;overflow:auto}a{color:#075ca1}</style><h1>Two complete name-to-biography traces</h1><p><a href="report.html">Evidence report</a> · <a href="live-personas.html">Read the biographies</a> · <a href="live-verification.json">Verification ledger</a></p><p>Fixed indices 0 and 3 from seed 20261130181; Nemotron 3.5 Super VL, thinking disabled. This checks development integration. All prompts, contextual inputs, raw responses, normalized outputs and retry diagnostics are exposed. A failed family-accounting stage was recovered by clarifying the validation error; accepted values and sampled counts were unchanged.</p>'''
 page+=show('Checks and initial failure ledger',result)+''.join(sections)
 page+='<h2>Initial failed life attempts, retained</h2>'
 for path in sorted((PRIOR/'stages/1f9678549eb9caaa8c13ebc09e321320').glob('life.attempt*.json')):page+=show(path.name+' — original complete envelope',read(path))
 page+='</html>';(OUT/'live-trace.html').write_text(page)
 print(json.dumps({k:result[k] for k in ['passed','rows','export_rows','new_calls_in_recovery','replayed_receipts_in_recovery']},ensure_ascii=False))
if __name__=='__main__':main()
