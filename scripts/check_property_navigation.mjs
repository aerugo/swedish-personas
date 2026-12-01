/* Regression for property selection, exact saved counts and asynchronous isolation. */
import assert from 'node:assert/strict';
import {spawn} from 'node:child_process';
import {createHash} from 'node:crypto';
import {readFile,writeFile,mkdtemp,rm,mkdir} from 'node:fs/promises';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
const root=path.dirname(path.dirname(fileURLToPath(import.meta.url)));
const args=process.argv.slice(2), option=(key,fallback)=>args.includes(key)?args[args.indexOf(key)+1]:fallback;
const base=option('--base-url','http://127.0.0.1:53664');
assert.match(base,/^http:\/\/127\.0\.0\.1:\d+$/);
const output=path.resolve(option('--output',root+'/artifacts/releases/v4/property-navigation-fix-01/browser'));
await mkdir(output,{recursive:true});
const summary=await fetch(base+'/api/summary').then(r=>r.json());
const sources=['report_v4/app.js','scripts/check_property_navigation.mjs'];
const hashes=async()=>Object.fromEntries(await Promise.all(sources.map(async name=>[name,createHash('sha256').update(await readFile(path.join(root,name))).digest('hex')])));
const before=await hashes(), profile=await mkdtemp('/tmp/personas-property-regression-');
const browser=spawn('/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',['--headless','--disable-gpu','--no-first-run','--no-default-browser-check','--remote-debugging-port=0',`--user-data-dir=${profile}`,'about:blank'],{stdio:'ignore'});
const delay=ms=>new Promise(r=>setTimeout(r,ms));let socket;const checks=[], errors=[];const started=new Date().toISOString();
try {
 let port;for(let i=0;i<100;i++){try{port=Number((await readFile(path.join(profile,'DevToolsActivePort'),'utf8')).split('\n')[0]);break}catch{await delay(100)}}
 const info=await fetch(`http://127.0.0.1:${port}/json/version`).then(r=>r.json());
 socket=new WebSocket(info.webSocketDebuggerUrl);await new Promise(r=>socket.addEventListener('open',r,{once:true}));let n=0;const pending=new Map();
 socket.addEventListener('message',e=>{const m=JSON.parse(e.data);if(m.id){const p=pending.get(m.id);pending.delete(m.id);m.error?p.reject(Error(JSON.stringify(m.error))):p.resolve(m.result)}else if(m.method==='Runtime.exceptionThrown')errors.push(m.params.exceptionDetails)});
 const send=(method,params={},sessionId)=>new Promise((resolve,reject)=>{const id=++n;pending.set(id,{resolve,reject});socket.send(JSON.stringify({id,method,params,...(sessionId?{sessionId}:{})}))});
 const {targetId}=await send('Target.createTarget',{url:'about:blank'});const {sessionId}=await send('Target.attachToTarget',{targetId,flatten:true});const cmd=(m,p={})=>send(m,p,sessionId);
 const ev=async expression=>{const r=await cmd('Runtime.evaluate',{expression,awaitPromise:true,returnByValue:true});if(r.exceptionDetails)throw Error(JSON.stringify(r.exceptionDetails));return r.result.value};
 const wait=async expression=>{for(let i=0;i<1200;i++){if(await ev(expression))return;await delay(100)}throw Error('Timed out: '+expression)};
 await cmd('Page.enable');await cmd('Runtime.enable');await cmd('Network.enable');await cmd('Network.setCacheDisabled',{cacheDisabled:true});
 await cmd('Emulation.setDeviceMetricsOverride',{width:1512,height:1100,deviceScaleFactor:1,mobile:false});await cmd('Page.navigate',{url:base});
 await wait('typeof state!=="undefined"&&state.summary&&state.distribution&&state.bios.length===100');
 // Actual sidebar clicks, checking each property's rendered figures and complete table.
 const observed=await ev(`(async()=>{
 const results=[];
 for(const property of state.properties.filter(p=>p.role!=='identifier')){
  const button=[...document.querySelectorAll('.property-option')].find(e=>e.querySelector('small')?.textContent===property.id);
  button.click();
  for(let i=0;i<100&&!state.distribution;i++)await new Promise(r=>setTimeout(r,0));
  const d=state.distribution, expected=state.summary.properties[property.id];
  const rendered=[...document.querySelectorAll('#distribution-summary strong')].map(e=>Number(e.textContent.replaceAll(',','')));
  const counts=[...document.querySelectorAll('#distribution-table tbody tr')].map(e=>Number(e.children[1].textContent.replaceAll(',','')));
  const structured=(d?.presentation||d?.property?.presentation||property.presentation)==='structured';
  const expectedCounts=[...expected.values].map(r=>r.count);if(expected.missing>0&&!expected.values.some(r=>r.value===null))expectedCounts.push(expected.missing);
  const expectedDistinct=expected.distinct??expected.values.filter(r=>r.value!==null).length;
  if(d?.property?.id!==property.id||document.querySelector('#property-title').textContent!==property.label||rendered.slice(0,4).join()!==[expected.total,expected.assigned,expected.missing,expectedDistinct].join()||(!structured&&counts.sort((a,b)=>a-b).join()!==expectedCounts.sort((a,b)=>a-b).join()))throw Error('Wrong property rendering: '+property.id);
  results.push({id:property.id,total:d.total,assigned:d.assigned,missing:d.missing,distinct:d.distinct,structured});
 }
 return results;
 })()`);
 assert.equal(observed.length,Object.keys(summary.properties).length);checks.push({allProperties:observed});
 const requests=await ev("performance.getEntriesByType('resource').filter(e=>e.name.includes('/api/distribution')).length");
 assert.equal(requests,0);checks.push({unfilteredBrowsingDistributionRequests:requests});
 // Rapid selection and conditional properties with different eligibility.
 for(const id of ['component.child_news','component.household_boat_count_group']){
  await ev(`selectProperty(${JSON.stringify(id)})`);
  const got=await ev('({id:state.distribution.property.id,assigned:state.distribution.assigned,missing:state.distribution.missing,chart:document.querySelector("#distribution-chart").textContent,mean:document.querySelector("#distribution-summary").textContent.includes("Mean coded age")})');
  assert.equal(got.id,id);assert.equal(got.assigned,summary.properties[id].assigned);assert.equal(got.missing,summary.properties[id].missing);assert.equal(got.mean,false);checks.push({screenshotCase:got});
 }
 // Controlled asynchronous responses test loading, errors, CSV disabling and races.
 const asyncCases=await ev(`(async()=>{
 const originalApi=api;const savedFilters=state.filters;const pending=[];
 try{
  api=(route,params)=>route==='/distribution'?new Promise((resolve,reject)=>pending.push({resolve,reject,params})):originalApi(route,params);
  state.filters={'base.age':{min:12,max:15}};
  const first=selectProperty('base.age');
  const cleared=state.distribution===null&&!document.querySelector('#distribution-summary').textContent&&!document.querySelector('#distribution-table').textContent&&document.querySelector('#download-distribution').disabled&&document.querySelector('#distribution-chart').getAttribute('aria-busy')==='true'&&!document.querySelector('#distribution-chart .bar-row');
  const second=selectProperty('component.child_news');
  pending[1].resolve(state.summary.properties['component.child_news']);await second;
  pending[0].resolve(state.summary.properties['base.age']);await first;
  const isolated=state.distribution.property.id==='component.child_news';
  const failed=selectProperty('base.sex');pending[2].reject(Error('Controlled test failure'));await failed;
  const errorCleared=state.distribution===null&&!document.querySelector('#distribution-summary').textContent&&!document.querySelector('#distribution-table').textContent&&document.querySelector('#download-distribution').disabled&&!!document.querySelector('#distribution-chart .error');
  const wrong=selectProperty('base.sex');pending[3].resolve(state.summary.properties['base.age']);await wrong;
  const mismatchedResponseRejected=state.distribution===null&&document.querySelector('#distribution-chart').textContent.includes('different property');
  return {cleared,isolated,errorCleared,mismatchedResponseRejected};
 }finally{api=originalApi;state.filters=savedFilters;await selectProperty('component.child_news');}
 })()`);
 assert.ok(Object.values(asyncCases).every(Boolean));checks.push({controlledAsyncFixture:asyncCases});
 // A real filtered query must bypass the full-population cache.
 await ev("state.filters={'base.age':{min:12,max:15}};selectProperty('component.child_news')");
 const filtered=await ev('({total:state.distribution.total,assigned:state.distribution.assigned,missing:state.distribution.missing})');
 assert.equal(filtered.total,summary.properties['component.child_news'].assigned);assert.equal(filtered.assigned,filtered.total);assert.equal(filtered.missing,0);checks.push({actualFilteredQuery:filtered});
 await ev("state.filters={};selectProperty('component.child_news');document.querySelector('#population').scrollIntoView({behavior:'instant'})");
 await writeFile(path.join(output,'desktop.png'),Buffer.from((await cmd('Page.captureScreenshot',{format:'png'})).data,'base64'));
 await cmd('Emulation.setDeviceMetricsOverride',{width:390,height:1000,deviceScaleFactor:1,mobile:false});
 await ev("selectProperty('component.household_boat_count_group')");assert.equal(await ev('document.documentElement.scrollWidth>innerWidth'),false);
 await writeFile(path.join(output,'mobile.png'),Buffer.from((await cmd('Page.captureScreenshot',{format:'png'})).data,'base64'));checks.push({mobileNoOverflow:true});
 assert.deepEqual(errors,[]);const after=await hashes();assert.deepEqual(before,after);
 await writeFile(path.join(output,'checks.json'),JSON.stringify({schema_version:'property-navigation-regression-1',status:'passed',started_utc:started,finished_utc:new Date().toISOString(),base_url:base,population_size:10000000,properties_checked:observed.length,checks,errors,source_files_sha256:before,source_files_sha256_after:after,scope:'Exact saved full-population distributions; sidebar clicks for every retained property, real filtered query, controlled asynchronous UI fixtures. Prior release and data preserved.'},null,2)+'\n');
 console.log(JSON.stringify({status:'passed',properties:observed.length,asyncCases,filtered,output}));
} finally {socket?.close();browser.kill();await new Promise(r=>browser.once('exit',r));await rm(profile,{recursive:true,force:true});}
