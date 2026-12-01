import json
from pathlib import Path
from urllib.parse import urlparse,unquote
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[4];OUT=ROOT/'reports/name-cluster-matching-2026-11-30'
checks=[];errors=[]
with sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless=True)
 page=browser.new_page(viewport={'width':1440,'height':1000});page.on('pageerror',lambda e:errors.append(str(e)));page.goto((OUT/'report.html').as_uri())
 assert page.locator('#given').input_value()=='Muhammed'
 assert page.locator('#pairTable tr').count()==9
 page.locator('#given').select_option('Kim');assert 'unresolved_exact_baseline' in page.locator('#route').inner_text()
 page.locator('#given').select_option('Unknown 𐐷');assert 'unseen_given_exact_baseline' in page.locator('#route').inner_text()
 page.locator('#given').select_option('Muhammed');checks.append('name-selection-pair-probabilities-shared-and-unseen-fallback')
 for level in ['24','96']:
  page.locator('#level').select_option(level);assert page.locator('#cluster option').count()==int(level)
  for ident in ['0',str(int(level)-1)]:page.locator('#cluster').select_option(ident);assert page.locator('#clusterBody').inner_text()
 checks.append('both-cluster-resolutions-and-graph')
 page.locator('#level').select_option('24');page.locator('#cluster').select_option('22')
 for href in page.locator('a').evaluate_all('(xs)=>xs.map(x=>x.getAttribute("href"))'):
  q=urlparse(href)
  if not q.scheme and q.path:assert (OUT/unquote(q.path)).exists(),href
 checks.append('all-local-evidence-links-exist')
 assert page.locator('table').last.locator('tr').count()==101
 for width in [1440,390]:
  page.set_viewport_size({'width':width,'height':1000});page.wait_for_timeout(200)
  assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
  page.evaluate('scrollTo(0,0)');page.screenshot(path=str(OUT/f'report-{width}.png'))
  page.locator('#graph').scroll_into_view_if_needed();page.locator('#graph').screenshot(path=str(OUT/f'cluster-graph-{width}.png'))
 checks.append('first100-retained-desktop-mobile-no-overflow')
 assert not errors,errors;browser.close()
(OUT/'browser-verification.json').write_text(json.dumps({'passed':True,'checks':checks,'errors':errors},indent=2)+'\n');print(json.dumps(checks))
