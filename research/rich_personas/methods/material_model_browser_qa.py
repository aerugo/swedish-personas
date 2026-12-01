"""Check all completed texts and rejected raw notes in the comparison report."""
import json
import hashlib
from pathlib import Path
from playwright.sync_api import sync_playwright
from material_model_report import values, parse_json

ROOT=Path(__file__).resolve().parents[3]
RUN=ROOT/'artifacts/rich/material_models_pair3_v2'


def main():
    cases=json.loads((RUN/'cases.json').read_text());checks=[];errors=[];screens=[]
    qa=RUN/'visual_qa';qa.mkdir(exist_ok=True)
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless=True)
        page=browser.new_page(viewport={'width':1440,'height':1200});page.on('pageerror',lambda e:errors.append(str(e)))
        page.goto((RUN/'report.html').as_uri(),wait_until='load')
        for i,c in enumerate(cases,1):
            for j,arm in enumerate(('gemma','qwen')):
                col=page.locator('#p'+str(i)+' .arm').nth(j);path=RUN/'arms'/arm/'profiles'/(c['id']+'.json')
                expected=[v for _,_,v in values(json.loads(path.read_text()))] if path.exists() else []
                assert col.locator('section p').all_text_contents()==expected
                raw=parse_json(json.loads((RUN/'arms'/arm/'stages'/c['id']/'life.attempt1.json').read_text())['receipt']['text'])
                assert col.locator('.notes p').all_text_contents()==[x['id']+' '+x['text'] for x in raw['details']]
                checks.append('Exact final output or failure, plus every raw life note: '+arm+'/'+c['id'])
        for width in (1440,390):
            page.set_viewport_size({'width':width,'height':1200});page.evaluate('window.scrollTo(0,0)');page.wait_for_timeout(250)
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
            checks.append('No horizontal overflow at '+str(width))
            path=qa/('overview-'+str(width)+'.png');page.screenshot(path=str(path));screens.append(path.name)
        page.locator('nav a[href="#p3"]').click()
        page.wait_for_function('Math.abs(document.getElementById("p3").getBoundingClientRect().top)<4');page.wait_for_timeout(250)
        path=qa/'fredrik-narrow.png';page.screenshot(path=str(path));screens.append(path.name)
        for selector in ('#p3 .arm:nth-child(2) details.failure','#p3 .arm:nth-child(2) details.notes'):
            page.locator(selector+' summary').click();assert page.locator(selector).get_attribute('open') is not None
        checks.append('Navigation and rejected-draft disclosures work')
        for href in page.locator('a').evaluate_all('(xs)=>xs.map(x=>x.getAttribute("href"))'):
            if not href.startswith('#'):assert (RUN/href).exists()
        checks.append('Evidence links resolve')
        assert not errors;browser.close()
    result={'checks':checks,'page_errors':errors,'screenshots':screens,'report_sha256':hashlib.sha256((RUN/'report.html').read_bytes()).hexdigest(),
            'scope':'All 22 final fields, four lists and 175 received life notes checked in DOM; desktop/mobile overflow, navigation, disclosures and links. Viewport screenshots, not full-page visual inspection.'}
    (qa/'browser_verification.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))


if __name__=='__main__':main()
