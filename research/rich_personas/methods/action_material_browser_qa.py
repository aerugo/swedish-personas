"""Exact DOM values, local navigation and responsive report checks."""
import argparse
import hashlib
import json
from pathlib import Path
from playwright.sync_api import sync_playwright


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--run',type=Path,required=True);a=parser.parse_args();run=a.run.resolve()
    expected=json.loads((run/'report_verification.json').read_text());cases=json.loads((run/'cases.json').read_text())
    qa=run/'visual_qa';qa.mkdir(exist_ok=True);checks=[];errors=[];screens=[]
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless=True)
        page=browser.new_page(viewport={'width':1440,'height':1100});page.on('pageerror',lambda e:errors.append(str(e)))
        page.goto((run/'report.html').as_uri(),wait_until='load')
        for i,c in enumerate(cases,1):
            for j,arm in enumerate(('notes','actions')):
                col=page.locator('#p'+str(i)+' .arm').nth(j);exp=expected['expected'][c['id']][arm]
                assert col.locator('section p').all_text_contents()==exp['values']
                assert col.locator('.notes p').all_text_contents()==exp['notes']
                checks.append('Exact fields/lists/material: '+arm+'/'+c['id'])
        for width in (1440,390):
            page.set_viewport_size({'width':width,'height':1100});page.evaluate('window.scrollTo(0,0)');page.wait_for_timeout(250)
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
            path=qa/('overview-'+str(width)+'.png');page.screenshot(path=str(path));screens.append(path.name)
            checks.append('No horizontal overflow: '+str(width))
        page.locator('nav a[href="#p3"]').click();page.wait_for_timeout(250)
        assert page.locator('#p3').evaluate('(e)=>Math.abs(e.getBoundingClientRect().top)<5')
        page.screenshot(path=str(qa/'fredrik-390.png'));screens.append('fredrik-390.png')
        for selector in ('#p3 .arm:nth-child(2) details.notes','#p3 .arm:nth-child(2) details.raw'):
            page.locator(selector+' summary').click();assert page.locator(selector).get_attribute('open') is not None
        checks.append('Navigation and both material disclosures work')
        for href in page.locator('a').evaluate_all('(xs)=>xs.map(x=>x.getAttribute("href"))'):
            if not href.startswith('#'):assert (run/href).exists(),href
        checks.append('All evidence links resolve')
        assert not errors;browser.close()
    result={'checks':checks,'page_errors':errors,'screenshots':screens,
            'report_sha256':hashlib.sha256((run/'report.html').read_bytes()).hexdigest(),
            'scope':'Every displayed field/list/material checked exactly; desktop/mobile overflow, navigation/disclosures and local links. Viewport screenshots, not full-page visual reading.'}
    (qa/'browser_verification.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))


if __name__=='__main__':main()
