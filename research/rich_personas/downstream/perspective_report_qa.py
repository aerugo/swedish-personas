"""Read-only browser QA of complete response and persona rendering."""
import json
from pathlib import Path
from urllib.parse import unquote, urlparse
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[3]
RUN = ROOT/'artifacts/rich/gemma_perspective_source4_v1'
REPORT = RUN/'report.html'


def main():
    cases=json.loads((RUN/'cases.json').read_text())
    answers={(a['id'],a['arm']):a for a in json.loads((RUN/'answers.json').read_text())}
    checks=[]; errors=[]
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless=True)
        for width,height in [(1440,1100),(390,844)]:
            page=browser.new_page(viewport={'width':width,'height':height})
            page.on('pageerror',lambda err:errors.append(str(err)))
            page.goto(REPORT.as_uri(),wait_until='load')
            assert page.locator('.answer-text').count()==12
            assert page.locator('.bio-text').count()==44
            for i,c in enumerate(cases):
                for arm in ('demographics','statistics','biography'):
                    assert page.locator(f'[data-answer="{i}-{arm}"]').text_content()==answers[(c['id'],arm)]['answer']
                    checks.append(f'{width}: answer {i}/{arm} exact')
                for field,text in c['profile']['texts'].items():
                    assert page.locator(f'[data-bio="{i}-{field}"]').text_content()==text
                    checks.append(f'{width}: field {i}/{field} exact')
                records=page.locator(f'#case-{i} > details.record pre').all_text_contents()
                assert json.loads(records[0])==c['profile']
                for arm,raw in zip(('demographics','statistics','biography'),records[1:]):
                    assert json.loads(raw)==c['payloads'][arm]
                checks.append(f'{width}: full record and all three payloads {i} exact')
            for href in page.locator('a[href]').evaluate_all('(nodes)=>nodes.map(n=>n.getAttribute("href"))'):
                if href.startswith('#'):
                    assert page.locator(href).count()==1, href
                elif not urlparse(href).scheme:
                    assert (RUN/unquote(href)).resolve().exists(), href
            assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth'),width
            page.screenshot(path=str(RUN/f'report-{width}.png'))
            first=page.locator('#case-0')
            first.scroll_into_view_if_needed()
            page.screenshot(path=str(RUN/f'answers-{width}.png'))
            disclosure=page.locator('#case-0 > details.biography')
            disclosure.locator('summary').click()
            assert disclosure.get_attribute('open') is not None
            assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth'),width
            disclosure.locator('summary').click()
            # Every disclosure is native and must also fit when all underlying data are visible.
            page.locator('details').evaluate_all('(nodes)=>nodes.forEach(n=>n.open=true)')
            assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth'),width
            checks.append(f'{width}: links, closed/open disclosures and document width valid')
            page.close()
        browser.close()
    assert not errors,errors
    result={'status':'passed','checks_n':len(checks),'checks':checks,
            'browser_errors':errors,'viewports':[1440,390],
            'scope':'Rendering/data integrity only; no automated literary acceptance'}
    (RUN/'browser_qa.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({k:v for k,v in result.items() if k!='checks'}))


if __name__=='__main__':main()
