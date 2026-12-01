"""Read-only Chrome display checks for the recipe 0.19 historical comparison."""
import argparse
import hashlib
import json
from pathlib import Path
from urllib.parse import unquote, urlparse
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[3]


def main(run):
    run = Path(run).resolve()
    report, folder = run / 'comparison.html', run / 'comparison_visual_qa'
    folder.mkdir(exist_ok=True)
    protocol = json.loads((run / 'protocol.json').read_text())
    manifest = json.loads((run / 'comparison.manifest.json').read_text())
    checks, errors = [], []
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', headless=True)
        page = browser.new_page(viewport={'width': 1440, 'height': 1100})
        page.on('pageerror', lambda error: errors.append(str(error)))
        page.goto(report.as_uri())
        for case in protocol['cases']:
            article = page.locator('article[data-person-id="' + case['id'] + '"]')
            assert article.count() == 1
            for version, path in [('prior', ROOT / case['baseline_profile']),
                                  ('new', run / 'profiles' / (case['id'] + '.json'))]:
                if not path.exists():
                    continue
                profile = json.loads(path.read_text())
                for field, text in profile['texts'].items():
                    assert article.locator('[data-version="' + version + '"][data-text-field="' + field + '"]').text_content() == text
                    checks.append('text ' + case['id'] + '/' + version + '/' + field)
                for key in ('skills_and_expertise_list', 'hobbies_and_interests_list'):
                    assert article.locator('[data-version="' + version + '"][data-list="' + key + '"] li').all_text_contents() == profile[key]
                    checks.append('list ' + case['id'] + '/' + version + '/' + key)
        for href in page.locator('a[href]').evaluate_all('nodes => nodes.map(n => n.getAttribute("href"))'):
            if not href.startswith(('http:', 'https:', '#')):
                assert (run / unquote(urlparse(href).path)).exists(), href
        checks.append('local links resolve')
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        checks.append('desktop no overflow')
        page.screenshot(path=str(folder / 'desktop.png'))
        page.select_option('#person-filter', protocol['cases'][0]['id'])
        page.select_option('#field-filter', 'persona')
        assert page.locator('article.person:visible').count() == 1
        assert page.locator('article.person:visible .field:visible').count() == 1
        checks.append('person field filters')
        for mode in ('new', 'prior', 'compare'):
            page.select_option('#view', mode)
            assert page.locator('body').get_attribute('data-view') == mode
            checks.append('view ' + mode)
        page.locator('article.person:visible').evaluate('node => node.scrollIntoView({block:"start"})')
        page.screenshot(path=str(folder / 'desktop_portrait.png'))
        page.set_viewport_size({'width': 390, 'height': 844})
        page.locator('article.person:visible').evaluate('node => node.scrollIntoView({block:"start"})')
        page.evaluate('() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)))')
        page.screenshot(path=str(folder / 'mobile_portrait.png'))
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        checks.append('mobile no overflow')
        page.select_option('#person-filter', 'all')
        page.select_option('#field-filter', 'all')
        assert page.locator('article.person:visible').count() == 6
        checks.append('reset all six')
        assert not errors, errors
        browser.close()
    for path, expected in manifest['source_sha256'].items():
        assert hashlib.sha256(Path(path).read_bytes()).hexdigest() == expected
    report_sha = hashlib.sha256(report.read_bytes()).hexdigest()
    assert report_sha == manifest['report_sha256']
    result = {'passed': True, 'checks': len(checks), 'check_details': checks, 'page_errors': errors,
              'report_sha256': report_sha, 'source_bindings_checked': len(manifest['source_sha256']),
              'screenshots': ['desktop.png', 'desktop_portrait.png', 'mobile_portrait.png'],
              'scope': 'Exact display, controls, links, overflow and source hashes. Screenshots require visual inspection; no literary or factual-quality certification.'}
    (folder / 'qa.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps({k: v for k, v in result.items() if k != 'check_details'}))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', type=Path, required=True)
    main(parser.parse_args().run)
