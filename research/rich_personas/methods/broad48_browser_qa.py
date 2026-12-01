"""Check the ordinary rich report against every saved field/list and its controls."""
import argparse
import hashlib
import json
import re
from pathlib import Path
from playwright.sync_api import sync_playwright

FIELDS = ('persona', 'cultural_background', 'professional_persona', 'skills_and_expertise',
          'hobbies_and_interests', 'career_goals_and_ambitions', 'sports_persona',
          'arts_persona', 'travel_persona', 'culinary_persona', 'healthcare_persona')
LISTS = ('skills_and_expertise_list', 'hobbies_and_interests_list')


def main(run):
    run = Path(run).resolve()
    report = run / 'report.html'
    profiles = [json.loads(line) for line in (run / 'profiles.jsonl').read_text().splitlines() if line.strip()]
    output = run / 'visual_qa'
    output.mkdir(exist_ok=True)
    checks, errors, requests = [], [], []

    def check(value, label):
        if not value:
            raise AssertionError(label)
        checks.append(label)

    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True,
            executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome')
        browser_version = browser.version
        page = browser.new_page(viewport={'width': 1440, 'height': 1000})
        page.on('pageerror', lambda e: errors.append(str(e)))
        page.on('request', lambda r: requests.append(r.url))
        page.goto(report.as_uri(), wait_until='load')
        check(page.locator('article.person').count() == len(profiles), 'complete saved profile count')
        for index, profile in enumerate(profiles):
            person = page.locator('#person-' + str(index))
            fields = person.locator('.biography > .bio-field')
            check(fields.count() == 11, 'eleven fields:' + profile['id'])
            for n, field in enumerate(FIELDS):
                expected = [p.strip() for p in re.split(r'\n\s*\n', profile['texts'][field]) if p.strip()]
                check(fields.nth(n).locator(':scope > p').all_text_contents() == expected,
                      'exact prose:' + profile['id'] + ':' + field)
            rendered_lists = [(field, profile[field]) for field in LISTS if profile[field]]
            check(person.locator(':scope > .tagline').count() == len(rendered_lists),
                  'nonempty list display count:' + profile['id'])
            for n, (field, values) in enumerate(rendered_lists):
                check(person.locator(':scope > .tagline').nth(n).locator('li').all_text_contents() == values,
                      'exact list:' + profile['id'] + ':' + field)
        check(page.locator('#pipeline').count() == 1, 'pipeline explanation present')
        page.screenshot(path=str(output / 'desktop_overview.png'))
        first_name = page.locator('#person-0 .person-header h2').text_content() if profiles else None
        for width, height in ((1440, 1000), (390, 844)):
            if width == 390:
                page.close()
                page = browser.new_page(viewport={'width': width, 'height': height})
                page.on('pageerror', lambda e: errors.append(str(e)))
                page.on('request', lambda r: requests.append(r.url))
                page.goto(report.as_uri(), wait_until='load')
            check(page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1'), 'no overflow:' + str(width))
            if first_name:
                page.locator('#search').fill(first_name)
                check(page.locator('#person-0').is_visible(), 'search retains exact person:' + str(width))
                page.locator('#person-0').scroll_into_view_if_needed()
                page.screenshot(path=str(output / ('portrait_' + str(width) + '.png')))
            page.locator('#search').fill('zzzz_no_matching_person_zzzz')
            check(page.locator('article.person:visible').count() == 0, 'empty search:' + str(width))
            check(page.locator('#no-match').is_visible(), 'empty notice:' + str(width))
            page.locator('#search').fill('')
            check(page.locator('article.person:visible').count() == len(profiles), 'search reset:' + str(width))
        check(not errors, 'no browser errors')
        check(all(url.startswith('file:') for url in requests), 'no network subresources')
        browser.close()
    sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
    bindings = {name: sha(run / name) for name in ('report.html', 'manifest.json', 'profiles.jsonl',
                'editorial_reading.json', 'narrative_diagnostics.json') if (run / name).exists()}
    result = {'passed': True, 'checks_passed': len(checks), 'checks': checks, 'browser': browser_version,
              'source_hashes': bindings, 'script_sha256': sha(Path(__file__)), 'browser_errors': errors,
              'screenshots': {p.name: sha(p) for p in output.glob('*.png')},
              'visual_inspection': 'pending', 'scope': 'Display fidelity and controls; not literary or population acceptance.'}
    (output / 'qa.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps({'passed': True, 'checks_passed': len(checks), 'profiles': len(profiles)}))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--run', required=True)
    main(parser.parse_args().run)
