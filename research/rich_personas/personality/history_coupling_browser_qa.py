"""Read-only local presentation checks; requires Playwright and installed Chrome."""
import hashlib
import json
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[3]
RUN=ROOT/'artifacts/rich/history_coupling_numeric_v1'
QA=RUN/'visual_qa'
QA.mkdir(exist_ok=True)
expected=json.loads((RUN/'report_verification.json').read_text())
checks=[]
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless=True)
    page=browser.new_page(viewport={'width':1440,'height':1100})
    errors=[]
    page.on('pageerror',lambda error:errors.append(str(error)))
    page.goto((RUN/'report.html').as_uri())
    actual=page.locator('#probabilities tbody tr').evaluate_all('(rows)=>rows.map(r=>Array.from(r.cells).map(c=>c.innerText))')
    assert actual==expected['expected_probability_cells']
    checks.append('All 25 probability-table cells match saved calculations')
    actual=page.locator('#summary tbody tr').evaluate_all('(rows)=>rows.map(r=>Array.from(r.cells).slice(0,2).map(c=>c.innerText))')
    assert actual==expected['expected_summary_cells']
    checks.append('All scenario names and changed-profile counts match results')
    for width in (1440,390):
        page.set_viewport_size({'width':width,'height':1100})
        page.wait_for_timeout(100)
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
        page.screenshot(path=str(QA/('overview-'+str(width)+'.png')))
        checks.append('No page overflow at '+str(width))
    for href in page.locator('a').evaluate_all('(xs)=>xs.map(x=>x.getAttribute("href"))'):
        assert (RUN/href).exists(),href
    checks.append('All evidence links resolve')
    assert not errors
    browser.close()
result={'checks':checks,'page_errors':errors,
        'report_sha256':hashlib.sha256((RUN/'report.html').read_bytes()).hexdigest(),
        'scope':'Numerical display and local layout; not source-transport or portrait acceptance'}
(QA/'browser_verification.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result,indent=2))
