"""Verify every rendered biography, list, shared record and metrics row in Chrome."""
import hashlib,json
from pathlib import Path
from urllib.parse import unquote,urlparse
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[3]
R=ROOT/'artifacts/rich/matched_three_models10_20261130'
metrics=json.loads((R/'metrics.json').read_text());sampled=json.loads((R/'shared/sampled.json').read_text())
fields=['persona','cultural_background','professional_persona','skills_and_expertise','hobbies_and_interests','career_goals_and_ambitions','sports_persona','arts_persona','travel_persona','culinary_persona','healthcare_persona']
qa=R/'visual_qa';qa.mkdir(exist_ok=True)
checks=[];errors=[];requests=[]
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless=True)
    page=browser.new_page(viewport={'width':1580,'height':1100})
    page.on('pageerror',lambda e:errors.append(str(e)));page.on('request',lambda r:requests.append(r.url))
    page.goto((R/'report.html').as_uri(),wait_until='load')
    for r in metrics['records']:
        profile=json.loads((R/r['profile_path']).read_text());i=r['person_index']-1;arm=r['arm']
        card=page.locator('#person-'+str(i))
        for field in fields:
            cell=card.locator('.field-row[data-field="'+field+'"] .cell[data-model="'+arm+'"]')
            assert '\n\n'.join(cell.locator('.prose p').all_text_contents())==profile['texts'][field]
            checks.append('field:'+r['person_id']+':'+arm+':'+field)
        for key in ['skills_and_expertise_list','hobbies_and_interests_list']:
            assert card.locator('.field-row[data-field="'+key+'"] .cell[data-model="'+arm+'"] li').all_text_contents()==profile[key]
            checks.append('list:'+r['person_id']+':'+arm+':'+key)
        assert json.loads(card.locator('.model-data[data-model="'+arm+'"] details').filter(has=page.locator('summary',has_text='Livsunderlag och fiktiva utvecklingar')).locator('pre').text_content())==profile['life_record']
        checks.append('life-record:'+r['person_id']+':'+arm)
        tr=page.locator('[data-metric="'+r['person_id']+':'+arm+'"]')
        assert tr.locator('td').nth(1).inner_text()==r['name']
        assert tr.locator('td').nth(2).inner_text()==r['model_label']
        for pos,key in [(3,'active_wall_seconds'),(4,'inference_seconds'),(5,'recovery_wall_seconds')]:
            v=tr.locator('td').nth(pos).inner_text()
            if r[key] is None:assert v=='okänt'
            else:assert abs(float(v.replace(' ','').replace(',','.'))-r[key])<=.051
        for pos,key in [(6,'prompt_tokens'),(7,'completion_tokens'),(8,'total_tokens')]:
            v=tr.locator('td').nth(pos).inner_text()
            if r[key] is None:
                assert v.startswith('≥ ') and v.endswith(' †')
                assert int(v[2:-2].replace(' ',''))==r['known_token_subtotals'][key]
            else:assert int(v.replace(' ',''))==r[key]
        checks.append('metric-row:'+r['person_id']+':'+arm)
    for i,row in enumerate(sampled):
        assert json.loads(page.locator('#person-'+str(i)+' .common-sampled pre').text_content())==row
        checks.append('all-sampled-properties:'+row['id'])
    assert page.locator('#metrics-table tbody tr').count()==30
    assert page.locator('.field-row .prose').count()==330
    assert page.locator('.list-row .cell').count()==60
    page.locator('#person-select').select_option('2');assert page.locator('.person:visible').count()==1
    page.locator('#field-select').select_option('cultural_background')
    assert page.locator('.person:visible .field-row:visible').count()==1
    assert page.locator('.person:visible .field-row:visible .cell').count()==3
    page.locator('#show-all').click();assert page.locator('.person:visible').count()==10
    checks.append('person-and-field-comparison-controls')
    for href in page.locator('a').evaluate_all('(xs)=>xs.map(x=>x.getAttribute("href"))'):
        if href.startswith('#'):assert page.locator(href).count()>0,href
        elif not urlparse(href).scheme:assert (R/unquote(href.split('#')[0])).exists(),href
    assert page.locator('img').evaluate_all('(xs)=>xs.every(x=>x.complete&&x.naturalWidth>0)')
    checks.append('all-local-links-and-chart-images')
    for width in [1580,390]:
        page.set_viewport_size({'width':width,'height':1100});page.evaluate('window.scrollTo(0,0)');page.wait_for_timeout(150)
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        page.screenshot(path=str(qa/('overview-'+str(width)+'.png')))
        page.locator('#person-select').select_option('0');page.locator('#person-0').scroll_into_view_if_needed();page.wait_for_timeout(150)
        page.screenshot(path=str(qa/('saga-'+str(width)+'.png')))
        page.locator('#person-0 .common-sampled summary').first.click()
        assert page.locator('#person-0 .common-sampled').get_attribute('open') is not None
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        page.locator('#close-details').click();assert page.locator('details[open]').count()==0
        checks.append('responsive-and-disclosures:'+str(width))
    assert not errors
    assert not [r for r in requests if urlparse(r).scheme in ['http','https']]
    browser.close()
result={'check_count':len(checks),'checks':checks,'script_errors':errors,'external_requests':[],
        'report_sha256':hashlib.sha256((R/'report.html').read_bytes()).hexdigest(),
        'scope':'Rendered fidelity and functionality, not a literary or statistical quality certification.'}
(qa/'browser_verification.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps({'check_count':len(checks),'report_sha256':result['report_sha256']}))
