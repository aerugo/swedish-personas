import json
from pathlib import Path
from urllib.parse import urlparse,unquote
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[3]
r=root/'reports/naming-validation-2026-11-30'
checks=[]
with sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless=True)
 page=browser.new_page();errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
 page.goto((r/'report.html').as_uri())
 assert page.locator('table').count()==2
 assert page.locator('table').nth(1).locator('tr').count()==101
 checks.append('first100-rendered-without-selection')
 for href in page.locator('a').evaluate_all('(xs)=>xs.map(x=>x.getAttribute("href"))'):
  if not urlparse(href).scheme:assert (r/unquote(href)).exists(),href
 checks.append('local-evidence-links-exist')
 for width in [1440,390]:
  page.set_viewport_size({'width':width,'height':1000})
  assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
  page.evaluate('window.scrollTo(0,0)')
  page.wait_for_timeout(250)
  page.screenshot(path=str(r/f'overview-{width}.png'))
  checks.append(f'no-page-overflow-{width}')
 for name in ['live-trace.html','live-personas.html']:
  page.goto((r/name).as_uri())
  if name == 'live-personas.html':
   assert page.locator('.person').count()==3
   assert page.locator('.bio-field').count()==33
   page.locator('#search').fill('Hadi Ali')
   assert page.locator('.person:visible').count()==1
   page.locator('#search').fill('')
   checks.append('three-personas-33-fields-and-name-search')
  else:
   assert page.locator('section').count()==3
   assert page.locator('details').count()>=60
   checks.append('all-three-prompt-traces-rendered')
  for width in [1440,390]:
   page.set_viewport_size({'width':width,'height':1000})
   page.wait_for_timeout(250)
   assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'),(name,width)
   page.screenshot(path=str(r/f'{name[:-5]}-{width}.png'))
   checks.append(f'{name}-no-overflow-{width}')
 assert not errors
 checks.append('no-browser-errors')
 browser.close()
(r/'browser-verification.json').write_text(json.dumps({'checks':checks,'errors':errors},indent=2)+'\n')
print(json.dumps(checks))
