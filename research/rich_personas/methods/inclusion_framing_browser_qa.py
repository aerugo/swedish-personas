"""Check the rendered inclusion-framing report against its archived profiles."""
import hashlib
import json
from pathlib import Path

from playwright.sync_api import sync_playwright


ROOT = Path(__file__).resolve().parents[3]
RUN = ROOT / 'artifacts/rich/gemma_inclusion_framing_pair3'
expected = json.loads((RUN / 'report_verification.json').read_text())
cases = json.loads((RUN / 'cases.json').read_text())
qa = RUN / 'visual_qa'
qa.mkdir(exist_ok=True)
checks, errors = [], []

with sync_playwright() as p:
    browser = p.chromium.launch(
        executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
        headless=True,
    )
    page = browser.new_page(viewport={'width': 1440, 'height': 1100})
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.goto((RUN / 'report.html').as_uri(), wait_until='load')
    for i, case in enumerate(cases, 1):
        for j, arm in enumerate(('control', 'inclusion')):
            actual = page.locator('#p' + str(i) + ' .arm').nth(j).locator('section p').all_text_contents()
            assert actual == expected['expected'][case['id']][arm]
            checks.append('Exact eleven fields and two lists: ' + arm + '/' + case['id'])
    for width in (1440, 390):
        page.set_viewport_size({'width': width, 'height': 1100})
        page.evaluate('window.scrollTo(0,0)')
        page.wait_for_timeout(250)
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        page.screenshot(path=str(qa / ('overview-' + str(width) + '.png')))
        checks.append('No horizontal overflow: ' + str(width))
    page.locator('nav a[href="#p3"]').click()
    page.wait_for_timeout(250)
    assert page.locator('#p3').evaluate('(e)=>Math.abs(e.getBoundingClientRect().top)<5')
    page.screenshot(path=str(qa / 'martin-390.png'))
    checks.append('Local navigation works')
    for href in page.locator('a').evaluate_all('(xs)=>xs.map(x=>x.getAttribute("href"))'):
        if not href.startswith('#'):
            assert (RUN / href).exists(), href
    checks.append('All evidence links resolve')
    assert not errors
    browser.close()

result = {
    'checks': checks,
    'page_errors': errors,
    'report_sha256': hashlib.sha256((RUN / 'report.html').read_bytes()).hexdigest(),
    'scope': 'Exact DOM values, evidence links, desktop/mobile overflow and selected viewport screenshots; not a prose-quality assessment.',
}
(qa / 'browser_verification.json').write_text(json.dumps(result, indent=2) + '\n')
print(json.dumps(result))
