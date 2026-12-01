import hashlib
import json
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / 'artifacts/rich/gemma_item_tendencies4_v1'


def main():
    cases = json.loads((OUT / 'cases.json').read_text())
    checks, errors = [], []
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', headless=True)
        for width in (1440, 390):
            page = browser.new_page(viewport={'width': width, 'height': 1000})
            page.on('pageerror', lambda e: errors.append(str(e)))
            page.goto((OUT / 'report.html').as_uri())
            page.screenshot(path=str(OUT / ('report-%d.png' % width)))
            for c in cases:
                section = page.locator('section.person[id="%s"]' % c['id'])
                for arm in ('control', 'tendencies'):
                    path = OUT / arm / 'profiles' / (c['id'] + '.json')
                    if not path.exists(): continue
                    profile = json.loads(path.read_text()); article = section.locator('[data-arm="%s"]' % arm)
                    for field, text in profile['texts'].items():
                        rendered = '\n\n'.join(article.locator('[data-field="%s"] p' % field).all_inner_texts())
                        assert rendered == text
                        checks.append('%d %s %s %s' % (width, c['id'], arm, field))
                    for field in ('skills_and_expertise_list', 'hobbies_and_interests_list'):
                        assert article.locator('[data-list="%s"] li' % field).all_inner_texts() == profile[field]
                        checks.append('%d %s %s %s' % (width, c['id'], arm, field))
                for selector, expected in [('details[data-source]', c['source_profile']),
                                           ('details[data-receipt]', c['tendency_receipt']),
                                           ('details[data-input="control"]', c['payloads']['control']),
                                           ('details[data-input="tendencies"]', c['payloads']['tendencies'])]:
                    node = section.locator(selector); node.evaluate('(e)=>e.open=true')
                    assert json.loads(node.locator('pre').inner_text()) == expected
                    checks.append('%d %s %s' % (width, c['id'], selector))
            page.evaluate('document.querySelectorAll("details").forEach(e=>e.open=true)')
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
            for href in page.locator('a').evaluate_all('(es)=>es.map(e=>e.getAttribute("href"))'):
                if href.startswith('#'): assert page.locator('[id="%s"]' % href[1:]).count() == 1
                elif not href.startswith('http'): assert (OUT / href).exists(), href
            checks.append('%d links/disclosures/expanded-width' % width)
            page.evaluate('document.querySelectorAll("details").forEach(e=>e.open=false)')
            first = page.locator('section.person').first.locator('[data-arm="tendencies"]')
            first.scroll_into_view_if_needed(); page.screenshot(path=str(OUT / ('portrait-%d.png' % width)))
            page.close()
        browser.close()
    assert not errors
    result = {'status': 'passed', 'checks_n': len(checks), 'checks': checks, 'browser_errors': errors,
              'report_sha256': hashlib.sha256((OUT / 'report.html').read_bytes()).hexdigest(),
              'scope': 'Exact rendering and provenance checks, not literary acceptance'}
    (OUT / 'browser_qa.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps({k:v for k,v in result.items() if k != 'checks'}))


if __name__ == '__main__': main()
