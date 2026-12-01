import {spawn} from 'node:child_process';
import {writeFile,readFile,mkdir,mkdtemp,rm} from 'node:fs/promises';
import {fileURLToPath} from 'node:url';
import path from 'node:path';
const args=process.argv.slice(2);
const option=(name,fallback)=>args.includes(name)?args[args.indexOf(name)+1]:fallback;
const fixture=args.includes('--fixture');
const expectedSize=Number(option('--expected-size','10000000'));
const expectedBios=Number(option('--expected-bios','100'));
if(!Number.isInteger(expectedSize)||expectedSize<1||!Number.isInteger(expectedBios)||expectedBios<0)throw Error('Invalid expected cohort sizes');
const root=path.dirname(path.dirname(fileURLToPath(import.meta.url)));
const data=path.resolve(option('--data',root+'/artifacts/releases/v4/population'));
const port=Number(option('--port','8796'));
const base=`http://127.0.0.1:${port}`;
const profile=await mkdtemp('/tmp/personas-v4-browser-');
const output=path.resolve(option('--output',root+'/reports/release-v4/browser-acceptance'));
await import('node:fs/promises').then(x=>x.mkdir(output,{recursive:true}));
const downloads=path.join(output,'downloads');await mkdir(downloads,{recursive:true});
function parseCsv(text){
 const rows=[];let row=[],cell='',quoted=false;
 text=text.replace(/^\ufeff/,'');
 for(let i=0;i<text.length;i++){
  const c=text[i];
  if(c==='"'){if(quoted&&text[i+1]==='"'){cell+='"';i++}else quoted=!quoted}
  else if(c===','&&!quoted){row.push(cell);cell=''}
  else if((c==='\r'||c==='\n')&&!quoted){if(c==='\r'&&text[i+1]==='\n')i++;row.push(cell);rows.push(row);row=[];cell=''}
  else cell+=c;
 }
 if(quoted)throw Error('Unclosed CSV quote');
 if(cell||row.length){row.push(cell);rows.push(row)}
 return rows;
}
const server=spawn(root+'/.venv-names/bin/python',['src/population_store.py','--data',data,'--frontend','report_v4','--port',String(port)],{cwd:root,stdio:'ignore'});
const browser=spawn('/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',['--headless','--disable-gpu','--no-first-run','--no-default-browser-check','--disable-background-networking','--remote-debugging-port=9487',`--user-data-dir=${profile}`,'about:blank'],{stdio:'ignore'});
const delay=ms=>new Promise(r=>setTimeout(r,ms));let socket;
try {
 for(let i=0;i<100;i++){try{const response=await fetch(base+'/api/metadata');await response.arrayBuffer();if(response.ok)break}catch{}await delay(100)}
 let info;for(let i=0;i<100;i++){try{info=await(await fetch('http://127.0.0.1:9487/json/version')).json();break}catch{await delay(100)}}
 if(!info)throw Error('Chrome unavailable');
 socket=new WebSocket(info.webSocketDebuggerUrl);await new Promise((resolve,reject)=>{socket.addEventListener('open',resolve,{once:true});socket.addEventListener('error',reject,{once:true})});
 let n=0;const pending=new Map(),errors=[],downloadEvents=new Map();
 socket.addEventListener('message',e=>{const m=JSON.parse(e.data);if(m.id){const p=pending.get(m.id);pending.delete(m.id);m.error?p.reject(Error(JSON.stringify(m.error))):p.resolve(m.result)}else if(m.method==='Runtime.exceptionThrown')errors.push(m.params.exceptionDetails);else if(m.method==='Browser.downloadWillBegin'||m.method==='Browser.downloadProgress')downloadEvents.set(m.params.guid,{...downloadEvents.get(m.params.guid),...m.params})});
 const send=(method,params={},sessionId)=>new Promise((resolve,reject)=>{const id=++n;pending.set(id,{resolve,reject});socket.send(JSON.stringify({id,method,params,...(sessionId?{sessionId}:{})}))});
 const {targetId}=await send('Target.createTarget',{url:'about:blank'});const {sessionId}=await send('Target.attachToTarget',{targetId,flatten:true});const cmd=(m,p={})=>send(m,p,sessionId);
 await send('Browser.setDownloadBehavior',{behavior:'allow',downloadPath:downloads,eventsEnabled:true});
 const evaluate=async expression=>{const r=await cmd('Runtime.evaluate',{expression,awaitPromise:true,returnByValue:true});if(r.exceptionDetails)throw Error(JSON.stringify(r.exceptionDetails));return r.result.value};
 await cmd('Page.enable');await cmd('Runtime.enable');const checks=[];
 const waitFor=async expression=>{for(let i=0;i<1200;i++){if(await evaluate(expression))return;await delay(100)}throw Error('Timed out waiting for '+expression)};
 const downloadCsv=async filename=>{
  const target=path.join(downloads,filename);await rm(target,{force:true});downloadEvents.clear();
  await evaluate("document.querySelector('#download-distribution').click()");
  for(let i=0;i<100;i++){const event=[...downloadEvents.values()].find(x=>x.suggestedFilename===filename);if(event?.state==='completed')return parseCsv(await readFile(target,'utf8'));if(event?.state==='canceled')throw Error('CSV download canceled');await delay(100)}
  throw Error('CSV download did not finish: '+filename);
 };
 const search=async query=>{await evaluate('document.querySelector("#person-search").value='+JSON.stringify(query)+';document.querySelector("#person-search-form").requestSubmit()');await waitFor('!document.querySelector("#search-results").classList.contains("loading")');return evaluate('state.search')};
 for(const [label,width,height] of [['desktop',1512,1100],['mobile',390,1000]]){
  await cmd('Emulation.setDeviceMetricsOverride',{width,height,deviceScaleFactor:1,mobile:false});await cmd('Page.navigate',{url:base});
  await delay(200);
  await waitFor("document.readyState==='complete'&&typeof state!=='undefined'&&state.distribution&&document.querySelector('#search-results table')!==null");
  const initial=await evaluate("({online:state.online,properties:state.properties.length,population:document.querySelector('#metric-population').textContent,total:state.distribution?.total,overflow:document.documentElement.scrollWidth>innerWidth,errors:document.querySelectorAll('.error').length})");
  if(!initial.online||initial.properties<200||initial.total!==expectedSize||initial.overflow||initial.errors)throw Error(label+' initial '+JSON.stringify(initial));
  const bios=await evaluate('state.bios.length');if(bios!==expectedBios)throw Error('Biography count '+bios);
  checks.push({viewport:label,initial});
  let shot=await cmd('Page.captureScreenshot',{format:'png'});await writeFile(output+'/'+label+'.png',Buffer.from(shot.data,'base64'));
  await evaluate("document.querySelector('#population-overview').scrollIntoView({behavior:'instant'})");await delay(200);
  const overview=await evaluate("({pyramidRows:document.querySelectorAll('.pyramid-row').length,counties:document.querySelectorAll('.county-row').length,contextCards:document.querySelectorAll('.context-card').length,overflow:document.documentElement.scrollWidth>innerWidth,total:[...document.querySelectorAll('#age-pyramid-table tbody tr')].reduce((n,r)=>n+Number(r.lastChild.textContent.replaceAll(',','')),0)})");
  if(overview.pyramidRows<10||overview.counties<15||overview.contextCards!==4||overview.overflow||overview.total!==expectedSize)throw Error('Overview '+JSON.stringify(overview));checks.push({viewport:label,overview});
  let overviewShot=await cmd('Page.captureScreenshot',{format:'png'});await writeFile(output+'/'+label+'-overview.png',Buffer.from(overviewShot.data,'base64'));
  await evaluate("document.querySelector('#population').scrollIntoView({behavior:'instant'})");await delay(120);shot=await cmd('Page.captureScreenshot',{format:'png'});await writeFile(output+'/'+label+'-population.png',Buffer.from(shot.data,'base64'));
  await evaluate("document.querySelector('#filter-property').value='base.age';document.querySelector('#filter-property').dispatchEvent(new Event('change'));document.querySelector('#filter-value').value='20';document.querySelector('#filter-max').value='40';document.querySelector('#filter-form').requestSubmit()");await waitFor("state.distribution?.total<"+expectedSize+"&&state.distribution?.total===state.search.total&&!document.querySelector('#search-results').classList.contains('loading')");
  const filtered=await evaluate("({filters:state.filters,total:state.distribution.total,search:state.search.total})");if(filtered.total<=0||filtered.total>=expectedSize||filtered.total!==filtered.search)throw Error('Filter mismatch '+JSON.stringify(filtered));checks.push({viewport:label,filtered});
  if(label==='desktop'){
   const exportState=await evaluate("({filename:state.property.id.replaceAll('.','-')+'-distribution.csv',id:state.property.id,total:state.distribution.total,filters:state.filters})");
   const csv=await downloadCsv(exportState.filename);
   if(csv[0].join(',')!=='property,value,label,count,share_percent,denominator,filters'||csv.length<2||csv.slice(1).some(row=>row.length!==7||row[0]!==exportState.id||Number(row[5])!==exportState.total||JSON.stringify(JSON.parse(row[6]))!==JSON.stringify(exportState.filters))||csv.slice(1).reduce((n,row)=>n+Number(row[3]),0)!==exportState.total)throw Error('Filtered downloaded CSV does not preserve counts/denominators');
   checks.push({downloadedFilteredCsv:{rows:csv.length-1,denominator:exportState.total,filters:exportState.filters}});
  }
  await evaluate("document.querySelector('#compare-property').value='base.sex';document.querySelector('#compare-button').click()");await waitFor("document.querySelectorAll('.heatmap td').length>0");
  if(!await evaluate("document.querySelectorAll('.heatmap td').length>0"))throw Error('No crosstab');checks.push(label+': crosstab rendered');
  const cellCount=await evaluate("(()=>{const cell=[...document.querySelectorAll('.heatmap td button')].find(e=>Number(e.textContent.replaceAll(',',''))>0);const count=Number(cell.textContent.replaceAll(',',''));cell.click();return count})()");
  await waitFor('state.distribution?.total==='+cellCount+'&&state.search.total==='+cellCount+"&&!document.querySelector('#search-results').classList.contains('loading')");
  const cellFilters=await evaluate('state.filters');if(!Array.isArray(cellFilters['base.age'])||!Array.isArray(cellFilters['base.sex']))throw Error('Cross-tab cell did not apply both filters');
  checks.push({viewport:label,crosstabCellClick:{count:cellCount,filters:cellFilters}});
  await evaluate("document.querySelector('#reset-filters').click()");await waitFor('state.distribution?.total==='+expectedSize+'&&state.search.total==='+expectedSize+"&&!document.querySelector('#search-results').classList.contains('loading')");
  const barCount=await evaluate("(()=>{const button=document.querySelector('#distribution-chart .bar-track');const row=chartValues(sortedValues())[0];button.click();return row.count})()");
  await waitFor('state.distribution?.total==='+barCount+'&&state.search.total==='+barCount+"&&!document.querySelector('#search-results').classList.contains('loading')");
  checks.push({viewport:label,chartBarClick:{count:barCount,filters:await evaluate('state.filters')}});
  await evaluate("document.querySelector('#filter-chips .filter-chip').click()");await waitFor('state.distribution?.total==='+expectedSize+'&&state.search.total==='+expectedSize+"&&!document.querySelector('#search-results').classList.contains('loading')");
  if(label==='desktop'){
   await evaluate("document.querySelector('#filter-property').value='base.age_is_lower_bound';document.querySelector('#filter-property').dispatchEvent(new Event('change'))");
   await waitFor("JSON.parse(document.querySelector('#filter-value').dataset.values||'[]').some(v=>typeof v.value==='boolean')");
   await evaluate("document.querySelector('#filter-value').value='maybe';document.querySelector('#filter-form').requestSubmit()");
   const invalid=await evaluate("({filters:state.filters,message:document.querySelector('#toast').textContent})");
   if(Object.keys(invalid.filters).length||!invalid.message.includes('true/yes/1'))throw Error('Invalid boolean input silently became a filter');
   await evaluate("document.querySelector('#filter-value').value='no';document.querySelector('#filter-form').requestSubmit()");
   await waitFor("state.filters['base.age_is_lower_bound']?.[0]===false&&!document.querySelector('#search-results').classList.contains('loading')");
   await evaluate("document.querySelector('#filter-value').value='yes';document.querySelector('#filter-form').requestSubmit()");
   await waitFor("state.filters['base.age_is_lower_bound']?.length===2&&state.distribution?.total==="+expectedSize+"&&state.search.total==="+expectedSize+"&&!document.querySelector('#search-results').classList.contains('loading')");
   checks.push({booleanForm:{invalidRejected:true,explicitFalse:true,orWithinProperty:true}});
   await evaluate("document.querySelector('#reset-filters').click()");await waitFor("!Object.keys(state.filters).length&&!document.querySelector('#search-results').classList.contains('loading')");
  }
  await evaluate("document.querySelector('#search-results .name-button').click()");await waitFor("document.querySelectorAll('.record-item').length>200");
  const record=await evaluate("({dialog:document.querySelector('#person-dialog').open,properties:document.querySelectorAll('.record-item').length,active:document.querySelector('[aria-selected=true][data-person-tab]').dataset.personTab,originLabels:[...document.querySelectorAll('.record-item small')].filter(e=>e.textContent.includes('Origin:')).length,overflow:document.documentElement.scrollWidth>innerWidth})");if(record.overflow){console.log('OVERFLOW',await evaluate("[...document.querySelectorAll('body *')].filter(e=>e.getBoundingClientRect().right>innerWidth+2).map(e=>({tag:e.tagName,id:e.id,class:e.className,width:e.getBoundingClientRect().width,right:e.getBoundingClientRect().right})).slice(0,20)"));let s=await cmd('Page.captureScreenshot',{format:'png'});await writeFile(output+'/'+label+'-record.png',Buffer.from(s.data,'base64'));}if(!record.dialog||record.properties<200||record.active!=='record'||record.originLabels<1||record.overflow)throw Error('Record '+JSON.stringify(record));checks.push({viewport:label,record});
  // Exercise native keyboard events, focus, selection and roving tab order.
  await evaluate("document.querySelector('[aria-selected=true][data-person-tab]').focus()");
  const keyboard=[];
  for(const [key,code,expected] of [['Home',36,'biography'],['ArrowRight',39,'record'],['End',35,'trace'],['ArrowRight',39,'biography'],['ArrowLeft',37,'trace'],['Home',36,'biography']]){
   await cmd('Input.dispatchKeyEvent',{type:'keyDown',key,code:key,windowsVirtualKeyCode:code});
   await cmd('Input.dispatchKeyEvent',{type:'keyUp',key,code:key,windowsVirtualKeyCode:code});
   const tab=await evaluate("({focused:document.activeElement.dataset.personTab,selected:document.querySelector('[aria-selected=true][data-person-tab]').dataset.personTab,tabStops:[...document.querySelectorAll('[data-person-tab]')].filter(e=>e.tabIndex===0).length})");
   if(tab.focused!==expected||tab.selected!==expected||tab.tabStops!==1)throw Error('Keyboard tab navigation '+JSON.stringify({key,expected,tab}));
   keyboard.push({key,selected:tab.selected});
  }
  await cmd('Input.dispatchKeyEvent',{type:'keyDown',key:'Escape',code:'Escape',windowsVirtualKeyCode:27});
  await cmd('Input.dispatchKeyEvent',{type:'keyUp',key:'Escape',code:'Escape',windowsVirtualKeyCode:27});
  if(await evaluate("document.querySelector('#person-dialog').open"))throw Error('Keyboard Escape failed to close record dialog');
  checks.push({viewport:label,keyboardTabs:keyboard,keyboardDialogClose:true});
  await evaluate("showStage('identity')");
  if(!await evaluate("document.querySelector('#stage-detail').textContent.includes('demographic prior')"))throw Error('Stage detail absent');checks.push(label+': method drill-down');
 }
 const last=await search(String(expectedSize-1));
 if(last.total!==1)throw Error('Last population record unavailable');
 const lastId=await evaluate("document.querySelector('#search-results .name-button').dataset.id||state.search.results?.[0]?.uuid");
 const terminal=await fetch(base+'/api/search?offset='+expectedSize).then(r=>r.json());
 if(terminal.total!==expectedSize||terminal.results.length)throw Error('Terminal pagination is incorrect');
 const deep=await fetch(base+'/api/search?offset='+(expectedSize-1)).then(r=>r.json());
 if(deep.results.length!==1||deep.results[0].index!==expectedSize-1)throw Error('Full-population pagination failed');
 const uuid=deep.results[0].uuid;
 const exact=await search(uuid);if(exact.total!==1)throw Error('UUID lookup failed');
 const upper=await search(deep.results[0].name.toLocaleUpperCase());
 if(upper.total<1)throw Error('Unicode name search failed');
 const reverse=await search(deep.results[0].name.split(/\s+/).reverse().join(' '));
 if(reverse.total!==upper.total)throw Error('Order-independent name fragment search failed');
 const empty=await search('qa-no-such-synthetic-person-9a65a7');if(empty.total!==0)throw Error('Empty-result search failed');
 checks.push({fullPopulationSearch:{lastIndex:expectedSize-1,uuid,matchingNameCount:upper.total,terminalPage:true}});
 // A separate rendering fixture exercises characters and typed values that may
 // not coexist in a particular canonical draw; it is never population evidence.
 await evaluate(`(()=>{state.csvRestore={property:state.property,distribution:state.distribution,filters:state.filters};state.property={id:'qa.csv',label:'CSV fixture'};state.distribution={total:10,assigned:7,values:[{value:null,label:'Missing',count:3},{value:false,label:'False',count:2},{value:'Åsa, "Öberg"\\nNästa rad',label:'Quoted Swedish\\nlabel',count:5}]};state.filters={'base.age':{min:20,max:40}};document.querySelector('#denominator').value='all';document.querySelector('#download-distribution').disabled=false;})()`);
 const escapedCsv=await downloadCsv('qa-csv-distribution.csv');
 const csvValues=new Map(escapedCsv.slice(1).map(row=>[row[1],row]));
 if(csvValues.get('null')?.[3]!=='3'||csvValues.get('false')?.[3]!=='2'||csvValues.get('Åsa, "Öberg"\nNästa rad')?.[2]!=='Quoted Swedish\nlabel'||escapedCsv.slice(1).some(row=>row[5]!=='10'))throw Error('CSV fixture lost null/false/Unicode/quoted multiline values');
 await evaluate("document.querySelector('#denominator').value='assigned';document.querySelector('#denominator').dispatchEvent(new Event('change'))");
 const assignedCsv=await downloadCsv('qa-csv-distribution.csv');
 const assignedRows=new Map(assignedCsv.slice(1).map(row=>[row[1],row]));
 if(assignedRows.get('null')?.[4]!==''||assignedCsv.slice(1).some(row=>row[5]!=='7')||Math.abs(Number(assignedRows.get('false')?.[4])-2/7*100)>0.001||!await evaluate("document.querySelector('#chart-caption').textContent.includes('7 assigned records')"))throw Error('Assigned-only denominator control or CSV share is wrong');
 checks.push({fixtureOnly:{assignedDenominatorControl:true,missingExcluded:true,downloadedSharesVerified:true}});
 await evaluate("document.querySelector('#denominator').value='all';Object.assign(state,state.csvRestore);delete state.csvRestore");
 checks.push({fixtureOnly:{downloadedCsvEscaping:true,nullAndFalseDistinct:true,unicodeAndEmbeddedNewlines:true}});
 if(expectedBios){
  await evaluate("openPerson(state.bios[0].id,state.bios[0])");
  await waitFor("document.querySelectorAll('.biography-field').length===11");
  const real=await evaluate("({id:state.person.id,fields:document.querySelectorAll('.biography-field').length,lists:document.querySelectorAll('.bio-lists li').length,review:!!document.querySelector('.editorial-note'),overflow:document.documentElement.scrollWidth>innerWidth})");
  if(real.fields!==11||real.lists<2||!real.review||real.overflow)throw Error('Saved biography '+JSON.stringify(real));
  await evaluate("setPersonTab('trace')");await waitFor("document.querySelectorAll('.trace-message pre').length>0");
  const savedTrace=await evaluate("({stages:document.querySelectorAll('.trace-stage').length,review:document.querySelector('#person-trace').textContent.includes('Editorial acceptance and revision history'),model:document.querySelector('#person-trace').textContent.includes('nvidia/moonshotai/kimi-k3.1-pro')})");
  if(!savedTrace.review||!savedTrace.model||savedTrace.stages<3)throw Error('Saved trace '+JSON.stringify(savedTrace));
  const shot=await cmd('Page.captureScreenshot',{format:'png'});await writeFile(output+'/mobile-saved-trace.png',Buffer.from(shot.data,'base64'));
  await cmd('Input.dispatchKeyEvent',{type:'keyDown',key:'Escape',code:'Escape',windowsVirtualKeyCode:27});
  await cmd('Input.dispatchKeyEvent',{type:'keyUp',key:'Escape',code:'Escape',windowsVirtualKeyCode:27});
  if(await evaluate("document.querySelector('#person-dialog').open"))throw Error('Keyboard Escape failed to close dialog');
  checks.push({savedBiography:real,savedTrace,keyboardDialogClose:true});
  const audited=JSON.parse(await readFile(path.join(root,'reports/release-v4/fixed100-activity-overlap-audit.json'),'utf8'));
  const warnings=await evaluate("state.bios.flatMap(b=>(b.editorial_revision?.statistical_assignment_warnings||[]).map(w=>({id:w.id,persona_id:b.id,message:w.message})))");
  const expectedWarnings=audited.per_person_warnings.map(w=>({id:w.id,persona_id:w.persona_id,message:w.message}));
  const byId=rows=>JSON.stringify(rows.sort((a,b)=>a.id.localeCompare(b.id)));
  if(byId(warnings)!==byId(expectedWarnings))throw Error('Delivered statistical warnings differ from the bounded source audit');
  if(warnings.length){
   await evaluate('openPerson('+JSON.stringify(warnings[0].persona_id)+')');
   await waitFor("document.querySelector('.statistical-warnings')!==null");
   await evaluate("document.querySelector('.statistical-warnings').open=true;document.querySelector('.statistical-warnings').scrollIntoView({behavior:'instant'})");
   const warningPanel=await evaluate("({title:document.querySelector('.statistical-warnings summary').textContent,text:document.querySelector('.statistical-warnings').textContent,overflow:document.documentElement.scrollWidth>innerWidth})");
   if(warningPanel.title!=='Statistical assignment overlaps'||!warningPanel.text.includes(warnings[0].message)||!warningPanel.text.includes('does not estimate')||warningPanel.overflow)throw Error('Statistical warning panel '+JSON.stringify(warningPanel));
   const shot=await cmd('Page.captureScreenshot',{format:'png'});await writeFile(output+'/mobile-statistical-warning.png',Buffer.from(shot.data,'base64'));
   await evaluate("document.querySelector('#person-dialog').close()");
  }
  checks.push({statisticalAssignmentWarnings:{exactAuditMatch:true,warnings:warnings.length,people:new Set(warnings.map(w=>w.persona_id)).size,populationPrevalenceClaimed:false}});
 }
 await evaluate(`(()=>{const texts=Object.fromEntries(BIO_FIELDS.map(([key])=>[key,'QA rendering fixture: this synthetic sentence has enough words for the interface contract.']));const bio={texts,skills_and_expertise_list:['QA skill'],hobbies_and_interests_list:['QA interest'],editorial_revision:{text_source:'original',life_only_warnings:['QA life-record warning'],statistical_assignment_warnings:[{message:'QA statistical overlap <script>window.pwned=1</script>'}]}};state.person={id:'qa-only',bio,trace:{stages:[{stage:'QA fixture only',receipt:{model:'fixture-not-a-model',request:{messages:[{role:'system',content:'Exact system <script>window.pwned=1</script>'},{role:'user',content:'Exact user fixture'}],temperature:0.7,max_tokens:10},text:'Saved fixture response'}}]}};state.traceLoaded=false;renderBiography(bio);renderRecord({base:{name:'QA fixture'},properties:{'base.age':35}});document.querySelector('#person-dialog').showModal();setPersonTab('trace');})()`);
 await delay(100);
 const trace=await evaluate(`({fields:document.querySelectorAll('.biography-field').length,lists:document.querySelectorAll('.bio-lists li').length,prompts:document.querySelectorAll('.trace-message pre').length,exact:document.querySelector('.trace-message pre').textContent==='Exact system <script>window.pwned=1</script>',unsafe:!!window.pwned})`);
 if(trace.fields!==11||trace.lists!==2||trace.prompts!==3||!trace.exact||trace.unsafe)throw Error('Biography/trace fixture '+JSON.stringify(trace));checks.push({fixtureOnly:trace});
 const warningFixture=await evaluate("({separatePanels:[...document.querySelectorAll('#person-biography details summary')].map(e=>e.textContent),exact:document.querySelector('.statistical-warnings li').textContent==='QA statistical overlap <script>window.pwned=1</script>',bounded:document.querySelector('.statistical-warnings').textContent.includes('does not estimate'),unsafe:!!window.pwned})");
 if(!warningFixture.separatePanels.includes('Original life-record limitations')||!warningFixture.separatePanels.includes('Statistical assignment overlaps')||!warningFixture.exact||!warningFixture.bounded||warningFixture.unsafe)throw Error('Statistical warning fixture '+JSON.stringify(warningFixture));
 checks.push({fixtureOnly:{statisticalWarningPanel:warningFixture}});
 await evaluate("document.querySelector('#person-dialog').close()");
 await cmd('Page.navigate',{url:base+'/pipeline.html'});await delay(200);
 const guide=await evaluate("({sections:document.querySelectorAll('.prose h2').length,tableCount:document.querySelectorAll('.guide-table').length,overflow:document.documentElement.scrollWidth>innerWidth,text:document.body.textContent.includes('nvidia/moonshotai/kimi-k3.1-pro')})");if(guide.sections<10||guide.overflow||!guide.text)throw Error('Pipeline guide '+JSON.stringify(guide));checks.push({mobileGuide:guide});
 const links=await evaluate("[...new Set([...document.querySelectorAll('a[href]')].map(a=>a.href).filter(href=>href.startsWith(location.origin))) ]");
 const failedLinks=[];for(const href of links){const response=await fetch(href);await response.arrayBuffer();if(!response.ok)failedLinks.push({href,status:response.status})}
 if(failedLinks.length)throw Error('Broken served links '+JSON.stringify(failedLinks));checks.push({servedLocalLinks:links.length});
 let guideShot=await cmd('Page.captureScreenshot',{format:'png'});await writeFile(output+'/mobile-pipeline.png',Buffer.from(guideShot.data,'base64'));
 await cmd('Network.enable');await cmd('Network.setBlockedURLs',{urls:['*/api/*']});await cmd('Page.navigate',{url:base});await delay(400);
 const offline=await evaluate("({online:state.online,population:document.querySelector('#metric-population').textContent,saved:!!state.staticData,disabled:document.querySelector('#person-search').disabled,method:document.querySelector('#stage-detail').textContent.includes('evidence')})");if(offline.online||(!offline.saved&&offline.population!=='—')||!offline.disabled||!offline.method||(!fixture&&!offline.saved))throw Error('Offline '+JSON.stringify(offline));checks.push({offline});
 if(errors.length)throw Error(JSON.stringify(errors));
 await writeFile(output+'/checks.json',JSON.stringify({passed:true,scope:fixture?'Development fixture only; not 10M acceptance':'Canonical full-population and biography delivery',expectedSize,expectedBios,data,checks,errors},null,2));
 console.log(JSON.stringify({passed:true,checks:checks.length,output}));
} finally {socket?.close();browser.kill();server.kill();await delay(250);await rm(profile,{recursive:true,force:true});}
