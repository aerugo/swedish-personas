"""Match every displayed numeric value to the generated report's evidence."""
import hashlib
import json
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[3]
RUN = ROOT / 'artifacts/rich/history_route_numeric_v1'
verification = json.loads((RUN / 'report_verification.json').read_text())
qa = RUN / 'visual_qa'
qa.mkdir(exist_ok=True)
errors, checks = [], []

with sync_playwright() as p:
    browser = p.chromium.launch(
        executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', headless=True)
    page = browser.new_page(viewport={'width': 1440, 'height': 1100})
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.goto((RUN / 'report.html').as_uri(), wait_until='load')
    actual = page.locator('[data-check]').evaluate_all(
        '(xs)=>Object.fromEntries(xs.map(x=>[x.dataset.check,x.textContent]))')
    assert actual == verification['expected_display_values']
    checks.append('All ' + str(len(actual)) + ' displayed numeric values match evidence')
    for width in (1440, 390):
        page.set_viewport_size({'width': width, 'height': 1100})
        page.evaluate('window.scrollTo(0,0)')
        page.wait_for_timeout(150)
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        page.screenshot(path=str(qa / ('overview-' + str(width) + '.png')))
        checks.append('No document overflow: ' + str(width))
    page.locator('nav a[href="#chance"]').click()
    page.wait_for_timeout(150)
    assert page.locator('#chance').evaluate('(e)=>Math.abs(e.getBoundingClientRect().top)<5')
    page.screenshot(path=str(qa / 'chance-390.png'))
    checks.append('Section navigation works')
    for href in page.locator('a').evaluate_all('(xs)=>xs.map(x=>x.getAttribute("href"))'):
        if not href.startswith('#'):
            assert (RUN / href).exists(), href
    checks.append('Evidence links resolve')
    assert not errors
    browser.close()

result = {'checks': checks, 'page_errors': errors,
    'report_sha256': hashlib.sha256((RUN / 'report.html').read_bytes()).hexdigest(),
    'scope': 'Rendered values, links, navigation, mobile/desktop overflow and selected screenshots; not empirical source acceptance.'}
(qa / 'browser_verification.json').write_text(json.dumps(result, indent=2) + '\n')
print(json.dumps(result))
