"""Browser checks of the complete paired report, including exact displayed prose."""
import hashlib
import json
from pathlib import Path
from urllib.parse import urlparse, unquote

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[3]
RUN = ROOT / 'artifacts/rich/gemma_continuous_life_v1_four'


def main():
    report = RUN / 'report.html'
    output = RUN / 'visual_qa'
    output.mkdir(exist_ok=True)
    profiles = {arm: [json.loads(line) for line in (RUN / 'arms' / arm / 'profiles.jsonl').read_text().splitlines()]
                for arm in ('notes', 'account')}
    checks, errors, screenshots = [], [], []
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', headless=True)
        page = browser.new_page(viewport={'width': 1440, 'height': 1000})
        page.on('pageerror', lambda error: errors.append(str(error)))
        page.goto(report.as_uri(), wait_until='load')
        for arm, people in profiles.items():
            for person in people:
                scope = page.locator('article[data-person-id="' + person['id'] + '"]')
                for field, text in person['texts'].items():
                    actual = scope.locator('[data-arm="' + arm + '"] [data-final-field="' + field + '"]').text_content()
                    assert actual == text, (arm, person['id'], field)
                    checks.append('Exact field: ' + arm + '/' + person['id'] + '/' + field)
                for field in ('skills_and_expertise_list', 'hobbies_and_interests_list'):
                    assert scope.locator('[data-arm="' + arm + '"] [data-list="' + field + '"] li').all_text_contents() == person[field]
                    checks.append('Exact list: ' + arm + '/' + person['id'] + '/' + field)
        for href in page.locator('a[href]').evaluate_all('(elements) => elements.map(e => e.href)'):
            parsed = urlparse(href)
            if parsed.scheme == 'file':
                path = Path(unquote(parsed.path))
                assert path.exists(), str(path)
                if path == report and parsed.fragment:
                    assert page.locator('[id="' + unquote(parsed.fragment) + '"]').count() == 1
        checks.append('All local links and same-report anchors resolve')
        for width in (1440, 390):
            page.set_viewport_size({'width': width, 'height': 1000})
            page.select_option('#person-filter', 'all')
            page.select_option('#field-filter', 'all')
            page.select_option('#view', 'compare')
            page.evaluate('window.scrollTo(0,0)')
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), width
            assert page.locator('article.person:visible').count() == 4
            path = output / ('overview_' + str(width) + '.png')
            page.screenshot(path=str(path)); screenshots.append(str(path))
            first = profiles['notes'][0]['id']
            page.select_option('#person-filter', first)
            page.select_option('#field-filter', 'persona')
            assert page.locator('article.person:visible').count() == 1
            assert page.locator('[data-final-field]:visible').count() == 2
            page.locator('article.person:visible [data-field="persona"]').scroll_into_view_if_needed()
            path = output / ('paired_portrait_' + str(width) + '.png')
            page.screenshot(path=str(path)); screenshots.append(str(path))
            for arm in ('notes', 'account'):
                page.select_option('#view', arm)
                assert page.locator('[data-final-field]:visible').count() == 1
            checks.append('Filters and overflow at width ' + str(width))
        assert not errors, errors
        browser.close()
    manifest = json.loads((RUN / 'report.manifest.json').read_text())
    for path, digest in manifest['source_hashes'].items():
        assert hashlib.sha256(Path(path).read_bytes()).hexdigest() == digest
    assert hashlib.sha256(report.read_bytes()).hexdigest() == manifest['report_sha256']
    result = {'checks_passed': len(checks), 'checks': checks, 'page_errors': errors,
              'report_sha256': manifest['report_sha256'],
              'verified_report_source_hashes': len(manifest['source_hashes']),
              'screenshots': screenshots, 'visual_inspection': 'Screenshots require root inspection; automated layout checks alone are not visual acceptance.'}
    (output / 'qa.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps({k: v for k, v in result.items() if k not in ('checks', 'screenshots')}))


if __name__ == '__main__':
    main()
