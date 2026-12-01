import json
from pathlib import Path
from urllib.parse import urlparse,unquote
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[4];OUT=ROOT/'reports/name-evidence-2026-11-30';checks=[];errors=[]
with sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless=True)
 page=browser.new_page(viewport={'width':1440,'height':1000});page.on('pageerror',lambda e:errors.append(str(e)))
 page.goto((OUT/'report.html').as_uri());page.wait_for_timeout(300)
 assert page.locator('#first64 tr').count()==65
 assert page.locator('#clusterResults details').count()==24
 page.locator('#level').select_option('96');assert page.locator('#clusterResults details').count()==96
 page.locator('#level').select_option('24');page.locator('#clusterSearch').fill('Mikkonen');assert 0<page.locator('#clusterResults details').count()<24
 page.locator('#clusterSearch').fill('');checks.append('cluster-levels-search-and-all64-sampled-records')
 for value in page.locator('#nodeSelect option').evaluate_all('(xs)=>xs.map(x=>x.value)'):
  page.locator('#nodeSelect').select_option(value)
  assert page.locator('#inspector h3').inner_text()
  href=page.locator('#inspector a').get_attribute('href');assert (OUT/unquote(urlparse(href).path)).exists(),href
 checks.append('all14-node-inspectors-and-output-links')
 page.locator('#nodeSelect').select_option('evidence')
 for href in page.locator('a').evaluate_all('(xs)=>xs.map(x=>x.getAttribute("href"))'):
  parsed=urlparse(href)
  if not parsed.scheme and parsed.path:assert (OUT/unquote(parsed.path)).exists(),href
 checks.append('all-local-evidence-links-exist')
 for width in [1440,390]:
  page.set_viewport_size({'width':width,'height':1000});page.wait_for_timeout(200)
  assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
  page.evaluate('scrollTo(0,0)');page.screenshot(path=str(OUT/f'report-{width}.png'))
  page.locator('#graph').scroll_into_view_if_needed();page.locator('#graph').screenshot(path=str(OUT/f'graph-{width}.png'))
  page.locator('#plus').click();page.locator('#minus').click();page.locator('#fit').click()
 checks.append('overview-and-interactive-graph-desktop-mobile-no-overflow')
 for name in ['live-trace.html','live-personas.html']:
  page.goto((OUT/name).as_uri())
  if name=='live-personas.html':
   assert page.locator('.person').count()==2 and page.locator('.bio-field').count()==22
   page.locator('#search').fill('Karl Theander');assert page.locator('.person:visible').count()==1;page.locator('#search').fill('')
  else:
   assert page.locator('section').count()==2 and page.locator('details').count()>=60
   page.locator('details').nth(1).locator('summary').click()
  for width in [1440,390]:
   page.set_viewport_size({'width':width,'height':1000});page.wait_for_timeout(100)
   assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'),(name,width)
   page.screenshot(path=str(OUT/f'{name[:-5]}-{width}.png'))
  checks.append(name+'-content-desktop-mobile-and-controls')
 assert not errors,errors
 browser.close()
(OUT/'browser-verification.json').write_text(json.dumps({'passed':True,'checks':checks,'errors':errors},indent=2)+'\n');print(json.dumps(checks))
