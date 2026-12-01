"""Local report verification against saved portraits, using installed Chrome."""
import hashlib
import json
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'src'))
from rich_report import FIELDS

run = ROOT / 'artifacts/rich/history29_pilot3'
qa = run / 'visual_qa'
qa.mkdir(exist_ok=True)
rows = [json.loads(x) for x in (run / 'profiles.jsonl').read_text().splitlines()]
checks, errors = [], []
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', headless=True)
    page = browser.new_page(viewport={'width': 1440, 'height': 1100})
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.goto((run / 'report.html').as_uri())
    assert page.locator('article.person').count() == len(rows)
    for i, row in enumerate(rows):
        fields = page.locator('#person-' + str(i) + ' .bio-field')
        assert fields.count() == 11
        for j, key in enumerate(FIELDS):
            actual = ' '.join(fields.nth(j).locator(':scope > p').all_text_contents())
            assert actual.split() == row['texts'][key].split(), (row['id'], key)
    checks.append('All 33 rendered fields equal the saved text')
    page.locator('#search').fill('Emma Petersson')
    assert page.locator('article.person:visible').count() == 1
    page.locator('#search').fill('')
    assert page.locator('article.person:visible').count() == 3
    checks.append('Search filters and restores all three portraits')
    for width in (1440, 390):
        page.set_viewport_size({'width': width, 'height': 1100})
        page.evaluate('scrollTo(0,0)')
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        page.screenshot(path=str(qa / ('overview-' + str(width) + '.png')))
        page.locator('#editorial-reading').scroll_into_view_if_needed()
        page.screenshot(path=str(qa / ('reading-' + str(width) + '.png')))
    checks.append('Desktop and mobile fit without page overflow')
    assert not errors
    browser.close()
result = {'checks': checks, 'page_errors': errors,
          'report_sha256': hashlib.sha256((run / 'report.html').read_bytes()).hexdigest(),
          'scope': 'Display and interactions; editorial judgments are recorded separately'}
(qa / 'browser_verification.json').write_text(json.dumps(result, indent=2) + '\n')
print(json.dumps(result, indent=2))
