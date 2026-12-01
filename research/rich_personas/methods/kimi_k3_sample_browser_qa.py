"""Check report fidelity, complete source records, local interactions and layout."""
import hashlib
import json
from pathlib import Path
import sys
from urllib.parse import urlparse, unquote
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'src'))
from rich_report import FIELDS
RUN=ROOT/'artifacts/rich/kimi_k3_current30_fresh3_completed'
profiles=[json.loads(s) for s in (RUN/'profiles.jsonl').read_text().splitlines()]
rows=json.loads((RUN/'sampled.json').read_text())
qa=RUN/'visual_qa';qa.mkdir(exist_ok=True)
checks=[]; errors=[]; requests=[]
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless=True)
    page=browser.new_page(viewport={'width':1440,'height':1100})
    page.on('pageerror',lambda e:errors.append(str(e)))
    page.on('request',lambda r:requests.append(r.url))
    page.goto((RUN/'report.html').as_uri(),wait_until='load')
    for i,(p,row) in enumerate(zip(profiles,rows)):
        card=page.locator('#person-'+str(i))
        assert card.locator('.person-header h2').inner_text()==p['base']['name'];checks.append('name:'+p['id'])
        for j,field in enumerate(FIELDS):
            section=card.locator('.bio-field').nth(j)
            assert '\n\n'.join(section.locator('p').all_text_contents())==p['texts'][field]
            assert section.locator('.word-count').inner_text()==str(len(p['texts'][field].split()))+' ord'
            checks.append('text-and-word-count:'+p['id']+':'+field)
        for j,k in enumerate(['skills_and_expertise_list','hobbies_and_interests_list']):
            assert card.locator('.tagline').nth(j).locator('li').all_text_contents()==p[k];checks.append('list:'+p['id']+':'+k)
        assert json.loads(card.locator('[data-full-sampled] pre').text_content())==row;checks.append('full-sampled:'+p['id'])
        assert json.loads(card.locator('[data-full-profile] pre').text_content())==p;checks.append('full-profile:'+p['id'])
        work=card.locator('.work-profile')
        work.locator('summary').first.click();assert work.get_attribute('open') is not None
        if p['work_record']['work']:
            for task in p['work_record']['work']['tasks']:
                assert task['detail'] in work.inner_text();checks.append('work-task:'+p['id']+':'+task['task_id'])
        checks.append('work-panel:'+p['id'])
    for href in page.locator('a').evaluate_all('(xs)=>xs.map(x=>x.getAttribute("href"))'):
        if href.startswith('#'):assert page.locator(href).count()>0
        elif not urlparse(href).scheme:assert (RUN/unquote(href.split('#')[0])).exists(),href
    checks.append('all-local-links-and-anchors')
    for value,count in [('Thomas',1),('någotheltobefintligtxyz',0),('',3)]:
        page.locator('#search').fill(value)
        assert page.locator('.person:visible').count()==count
        assert page.locator('#visible-count').inner_text()==str(count)+' av 3 personer'
        checks.append('search:'+str(count))
    for width in [1440,390]:
        page.set_viewport_size({'width':width,'height':1100})
        page.locator('#close-details').click();page.evaluate('window.scrollTo(0,0)');page.wait_for_timeout(200)
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        page.screenshot(path=str(qa/('overview-'+str(width)+'.png')))
        page.locator('#person-0').scroll_into_view_if_needed();page.wait_for_timeout(150)
        page.screenshot(path=str(qa/('andreas-'+str(width)+'.png')))
        page.evaluate('document.querySelectorAll("details").forEach(d=>d.open=true)')
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        checks.append('layout-collapsed-and-expanded:'+str(width))
        page.locator('#close-details').click();assert page.locator('details[open]').count()==0
    assert not errors
    assert not [r for r in requests if urlparse(r).scheme in ['http','https']],requests
    checks.append('zero-script-errors-and-external-requests')
    browser.close()
result={'check_count':len(checks),'checks':checks,'page_errors':errors,'report_sha256':hashlib.sha256((RUN/'report.html').read_bytes()).hexdigest(),'scope':'Rendering and fidelity; not literary or statistical acceptance.'}
(qa/'browser_verification.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps({'check_count':len(checks),'report_sha256':result['report_sha256']}))
