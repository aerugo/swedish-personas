import hashlib
import json
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / 'artifacts/rich/bfas_item_tendency_v1'


def main():
    results = json.loads((OUT / 'results.json').read_text())
    checks, errors = [], []
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', headless=True)
        for width in (1440, 390):
            page = browser.new_page(viewport={'width': width, 'height': 1000})
            page.on('pageerror', lambda e: errors.append(str(e)))
            page.goto((OUT / 'report.html').as_uri())
            page.screenshot(path=str(OUT / ('report-%d.png' % width)))
            details = page.locator('details.item')
            assert details.count() == 100
            for index, row in enumerate(sorted(results['items'], key=lambda x: x['column'])):
                node = details.nth(index)
                assert row['column'] in node.locator('summary').inner_text()
                node.evaluate('(e)=>e.open=true')
                cells = node.locator('tbody tr')
                assert cells.count() == 3
                for i, probabilities in enumerate(row['tail_probabilities_keyed']):
                    observed = cells.nth(i).locator('td').all_inner_texts()[1:]
                    assert observed == ['%.2f%%' % (x * 100) for x in probabilities]
                checks.append('%d: exact probability table %s' % (width, row['column']))
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
            for href in page.locator('a').evaluate_all('(es)=>es.map(e=>e.getAttribute("href"))'):
                if not href.startswith('http'):
                    assert (OUT / href).exists(), href
            checks.append('%d: links and expanded layout' % width)
            page.evaluate('document.querySelectorAll("details").forEach(e=>e.open=false)')
            details.first.evaluate('(e)=>e.open=true')
            details.first.scroll_into_view_if_needed()
            page.screenshot(path=str(OUT / ('item-%d.png' % width)))
            page.close()
        browser.close()
    assert not errors
    out = {'status': 'passed', 'checks_n': len(checks), 'checks': checks,
           'browser_errors': errors, 'report_sha256': hashlib.sha256((OUT / 'report.html').read_bytes()).hexdigest(),
           'scope': 'Rendering and exact displayed probabilities, not psychometric or literary acceptance'}
    (OUT / 'browser_qa.json').write_text(json.dumps(out, indent=2) + '\n')
    print(json.dumps({k: v for k, v in out.items() if k != 'checks'}))


if __name__ == '__main__':
    main()
