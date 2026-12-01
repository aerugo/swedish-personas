"""Browser display checks; uses installed Playwright and an isolated Chrome."""
import hashlib
import json
from pathlib import Path
from playwright.sync_api import sync_playwright
from concise_writer_report import values

ROOT=Path(__file__).resolve().parents[3]
RUN=ROOT/'artifacts/rich/gemma_concise_writer_pair4'


def main():
    cases=json.loads((RUN/'cases.json').read_text())
    people={a:{p['id']:p for p in map(json.loads,(RUN/'arms'/a/'profiles.jsonl').read_text().splitlines())}
            for a in ('control','concise')}
    qa=RUN/'visual_qa';qa.mkdir(exist_ok=True);errors=[];checks=[];screenshots=[]
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless=True)
        page=browser.new_page(viewport={'width':1440,'height':1200})
        page.on('pageerror',lambda e:errors.append(str(e)))
        page.goto((RUN/'report.html').as_uri(),wait_until='load')
        assert page.locator('h1').count()==1
        for i,c in enumerate(cases,1):
            for j,a in enumerate(('control','concise')):
                actual=page.locator('#p'+str(i)+' .arm').nth(j).locator('section p').all_text_contents()
                assert actual==[value for _,_,value in values(people[a][c['id']])]
                checks.append('Exact 11 fields and 2 lists: '+a+'/'+c['id'])
        for width in (1440,390):
            page.set_viewport_size({'width':width,'height':1200})
            page.evaluate('window.scrollTo(0,0)')
            page.wait_for_timeout(250)
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
            checks.append('No horizontal overflow at '+str(width))
            path=qa/('overview-playwright-'+str(width)+'.png')
            page.screenshot(path=str(path));screenshots.append(path.name)
        page.locator('nav a[href="#p4"]').click()
        page.wait_for_function('Math.abs(document.getElementById("p4").getBoundingClientRect().top) < 4')
        assert page.locator('#p4').is_visible()
        page.wait_for_timeout(250)
        checks.append('Julia navigation anchor scrolls to visible article')
        path=qa/'julia-narrow-playwright.png'
        page.screenshot(path=str(path));screenshots.append(path.name)
        page.locator('#p4 details summary').click()
        assert page.locator('#p4 details').get_attribute('open') is not None
        checks.append('Shared material disclosure opens')
        assert not errors
        browser.close()
    result={'checks':checks,'page_errors':errors,'screenshots':screenshots,
        'report_sha256':hashlib.sha256((RUN/'report.html').read_bytes()).hexdigest(),
        'scope':'Exact DOM text at all eight biographies, overflow, one navigation anchor and disclosure. Screenshots are viewports, not full-page visual inspection.',
        'earlier_cli_capture':'Initial CLI #p4 screenshot was blank and failed its size check; retained as narrow.png. Interactive browser navigation and rendering checked separately here.'}
    (qa/'browser_verification.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result))


if __name__=='__main__':main()
