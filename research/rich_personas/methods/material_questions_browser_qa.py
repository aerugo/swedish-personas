"""Check complete rendered texts and narrow/wide HTML usability."""
import hashlib
import json
from pathlib import Path
from playwright.sync_api import sync_playwright
from concise_writer_report import values

ROOT = Path(__file__).resolve().parents[3]
RUN = ROOT / 'artifacts/rich/gemma_material_questions_pair3'


def main():
    cases = json.loads((RUN / 'cases.json').read_text())
    arms = ('control', 'elicited')
    people = {a:{p['id']:p for p in map(json.loads,(RUN/'arms'/a/'profiles.jsonl').read_text().splitlines())} for a in arms}
    qa = RUN / 'visual_qa'; qa.mkdir(exist_ok=True)
    checks = []; errors = []; screenshots = []
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', headless=True)
        page = browser.new_page(viewport={'width':1440, 'height':1200})
        page.on('pageerror', lambda e:errors.append(str(e)))
        page.goto((RUN/'report.html').as_uri(), wait_until='load')
        for i, case in enumerate(cases, 1):
            for j, arm in enumerate(arms):
                assert page.locator('#p'+str(i)+' .arm').nth(j).locator('section p').all_text_contents() == [v for _,_,v in values(people[arm][case['id']])]
                checks.append('Exact 11 fields and 2 lists: '+arm+'/'+case['id'])
        for width in (1440, 390):
            page.set_viewport_size({'width':width, 'height':1200})
            page.evaluate('window.scrollTo(0,0)'); page.wait_for_timeout(250)
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
            checks.append('No horizontal overflow at '+str(width))
            path = qa/('overview-'+str(width)+'.png'); page.screenshot(path=str(path)); screenshots.append(path.name)
        page.locator('nav a[href="#p3"]').click()
        page.wait_for_function('Math.abs(document.getElementById("p3").getBoundingClientRect().top)<4')
        page.wait_for_timeout(250)
        path = qa/'martin-narrow.png'; page.screenshot(path=str(path)); screenshots.append(path.name)
        checks.append('Martin anchor scrolls to article')
        page.locator('#p3 details summary').click()
        assert page.locator('#p3 details').get_attribute('open') is not None
        checks.append('Generated material disclosure opens')
        for href in page.locator('a').evaluate_all('(xs)=>xs.map(x=>x.getAttribute("href"))'):
            if not href.startswith('#'):
                assert (RUN/href).is_file()
        checks.append('All local evidence links resolve')
        assert not errors
        browser.close()
    result = {'checks':checks, 'page_errors':errors, 'screenshots':screenshots,
              'report_sha256':hashlib.sha256((RUN/'report.html').read_bytes()).hexdigest(),
              'scope':'Exact DOM text for all six biographies; overflow at 1440/390; one navigation and disclosure; local links. Screenshots are viewports, not full-page visual inspection.'}
    (qa/'browser_verification.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result))


if __name__ == '__main__':
    main()
