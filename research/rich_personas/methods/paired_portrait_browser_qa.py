"""DOM, evidence links and responsive checks for paired portrait reports."""
import argparse
import hashlib
import json
from pathlib import Path
from urllib.parse import unquote,urlsplit
from playwright.sync_api import sync_playwright


def check(run):
    run=run.resolve();report=run/'report.html';out=run/'visual_qa';out.mkdir(exist_ok=True)
    expected=json.loads((run/'report_verification.json').read_text())
    errors=[];checks=[]
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless=True)
        page=browser.new_page(viewport={'width':1440,'height':1100})
        page.on('pageerror',lambda error:errors.append(str(error)))
        page.goto(report.as_uri())
        articles=page.locator('article')
        assert articles.count()==len(expected['expected'])
        for i,arms in enumerate(expected['expected'].values()):
            for j,values in enumerate(arms.values()):
                assert articles.nth(i).locator('.arm').nth(j).locator('section p').all_text_contents()==values
        checks.append('All %d rendered fields/lists equal saved profiles'%expected['exact_values'])
        for ident in ('reading','pipeline'):
            page.locator('#'+ident+' summary').click()
            assert page.locator('#'+ident).get_attribute('open') is not None
            page.locator('#'+ident+' summary').click()
        checks.append('Reading and pipeline disclosures open and close')
        for link in page.locator('a').evaluate_all('(els)=>els.map(e=>e.getAttribute("href"))'):
            split=urlsplit(link)
            if not split.scheme and split.path:assert (run/unquote(split.path)).exists(),link
        checks.append('Local evidence/raw-response links resolve')
        for width in (1440,390):
            page.set_viewport_size({'width':width,'height':1100})
            page.evaluate('window.scrollTo(0,0)')
            assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth')
            page.screenshot(path=str(out/('overview-%d.png'%width)))
            checks.append('No document overflow at width %d'%width)
        page.locator('nav a[href="#p2"]').click()
        assert page.url.endswith('#p2')
        page.screenshot(path=str(out/'johan-390.png'))
        checks.append('Local portrait navigation works')
        browser.close()
    assert not errors,errors
    result={'report_sha256':hashlib.sha256(report.read_bytes()).hexdigest(),
            'checks':checks,'page_errors':errors,
            'scope':'Rendering, exact values, links and interactions; not literary acceptance.'}
    assert result['report_sha256']==expected['report_sha256']
    (out/'browser_verification.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result))


if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('run',type=Path);args=ap.parse_args();check(args.run)
