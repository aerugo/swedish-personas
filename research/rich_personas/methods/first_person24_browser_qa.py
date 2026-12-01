"""Chrome display fidelity checks for the saved first-person paired report."""
import argparse
import hashlib
import json
from pathlib import Path
from urllib.parse import urlparse, unquote
from playwright.sync_api import sync_playwright

ARMS = ('control', 'first_person')
FIELDS = ('persona', 'cultural_background', 'professional_persona', 'skills_and_expertise',
          'hobbies_and_interests', 'career_goals_and_ambitions', 'sports_persona', 'arts_persona',
          'travel_persona', 'culinary_persona', 'healthcare_persona')
LISTS = ('skills_and_expertise_list', 'hobbies_and_interests_list')
CHROME = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'


def read(path):
    return json.loads(Path(path).read_text())


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main(run):
    run = Path(run).resolve(); report = run / 'report.html'
    manifest = read(run / 'report.manifest.json')
    cases = read(run / 'cases.json'); folder = run / 'visual_qa'; folder.mkdir(exist_ok=True)
    checks, errors, network = [], [], []
    def check(ok, label):
        if not ok:
            raise AssertionError(label)
        checks.append(label)
    check(sha(report) == manifest['report_sha256'], 'report hash')
    for path, expected in manifest['source_hashes'].items():
        check(sha(path) == expected, 'bound source:' + path)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True, executable_path=CHROME)
        page = browser.new_page(viewport={'width': 1440, 'height': 1000})
        page.on('pageerror', lambda e: errors.append(str(e)))
        page.on('request', lambda r: network.append(r.url) if r.url.startswith(('http:', 'https:')) else None)
        page.goto(report.as_uri(), wait_until='load')
        check(page.locator('article.person').count() == 3, 'all declared people present')
        fields, lists, notes, failures = 0, 0, 0, 0
        for case in cases:
            ident = case['id']; person = page.locator('#person-' + ident)
            check(person.locator('section.field[data-field]').count() == 12, '11 fields plus lists:' + ident)
            for arm in ARMS:
                profile_path = run / 'arms' / arm / 'profiles' / (ident + '.json')
                failure_path = run / 'arms' / arm / 'failures' / (ident + '.json')
                if profile_path.exists():
                    p = read(profile_path)
                    for key in FIELDS:
                        element = person.locator('[data-field="' + key + '"] [data-arm="' + arm + '"] [data-final-field]')
                        check(element.count() == 1 and element.text_content() == p['texts'][key], 'exact field:' + arm + ':' + ident + ':' + key)
                        fields += 1
                    for key in LISTS:
                        actual = person.locator('[data-field="lists"] [data-arm="' + arm + '"] [data-list="' + key + '"] li').all_text_contents()
                        check(actual == p[key], 'exact list:' + arm + ':' + ident + ':' + key)
                        lists += 1
                if failure_path.exists():
                    actual = person.locator('[data-failure="' + arm + '"] pre').text_content()
                    check(json.loads(actual) == read(failure_path), 'exact retained failure:' + arm + ':' + ident)
                    failures += 1
                life_path = run / 'arms' / arm / 'stages' / ident / 'life_record.json'
                if life_path.exists():
                    actual = person.locator('.life-notes [data-arm="' + arm + '"] .note-text').all_text_contents()
                    expected = [d['text'] for d in read(life_path)['details']]
                    check(actual == expected, 'all complete life notes:' + arm + ':' + ident)
                    notes += len(actual)
            core_pre = person.locator('.fixed-core details').first.locator('pre').text_content()
            check(json.loads(core_pre) == case['fixed_core'], 'exact shared core:' + ident)
        check(fields == 11 * manifest['complete_profiles'], 'all completed text field count')
        check(lists == 2 * manifest['complete_profiles'], 'all completed list count')
        check(failures == manifest['saved_failures'], 'all retained failures displayed')
        for arm, stages in manifest['new_usage_by_arm_stage'].items():
            for stage, values in stages.items():
                cells = page.locator('[data-usage="' + arm + ':' + stage + '"] td').all_text_contents()
                check(cells[1:] == [str(values[k]) for k in ('responses', 'prompt_tokens', 'completion_tokens', 'total_tokens')], 'usage:' + arm + ':' + stage)
        links = []
        for href in page.locator('a[href]').evaluate_all('(els)=>els.map(e=>e.getAttribute("href"))'):
            u = urlparse(href)
            if u.scheme in ('http', 'https', 'mailto'):
                continue
            if not u.path:
                exists = not u.fragment or page.locator('[id=' + json.dumps(unquote(u.fragment)) + ']').count() > 0
            else:
                target = Path(unquote(u.path)) if u.scheme == 'file' else report.parent / unquote(u.path)
                exists = target.exists()
            check(exists, 'local link:' + href); links.append(href)
        first = cases[0]['id']
        for width, height in ((1440, 1000), (390, 844)):
            page.set_viewport_size({'width': width, 'height': height})
            page.select_option('#person-filter', 'all'); page.select_option('#field-filter', 'all'); page.select_option('#view', 'compare')
            page.evaluate('window.scrollTo(0,0)')
            check(page.evaluate('document.documentElement.scrollWidth <= innerWidth'), 'no overflow overview:' + str(width))
            page.screenshot(path=str(folder / ('overview_' + str(width) + '.png')))
            page.select_option('#person-filter', first)
            check(page.locator('article.person:visible').count() == 1, 'person filter:' + str(width))
            page.select_option('#field-filter', 'persona')
            check(page.locator('section.field:visible').count() == 1, 'field filter:' + str(width))
            for arm in ARMS:
                page.select_option('#view', arm)
                check(page.locator('section.field:visible .arm:visible').count() == 1, 'arm filter:' + arm + ':' + str(width))
            page.select_option('#view', 'compare')
            check(page.locator('section.field:visible .arm:visible').count() == 2, 'paired arm display:' + str(width))
            page.locator('#person-' + first).scroll_into_view_if_needed()
            check(page.evaluate('document.documentElement.scrollWidth <= innerWidth'), 'no overflow portrait:' + str(width))
            page.screenshot(path=str(folder / ('portrait_' + str(width) + '.png')))
            page.select_option('#person-filter', 'all'); page.select_option('#field-filter', 'all')
            check(page.locator('article.person:visible').count() == 3, 'filters reset:' + str(width))
        check(not errors, 'no JavaScript errors')
        check(not network, 'no network subresources')
        version = browser.version; browser.close()
    result = {'passed': True, 'checks_passed': len(checks), 'checks': checks, 'browser': version,
        'exact_text_fields': fields, 'exact_lists': lists, 'exact_life_notes': notes, 'retained_failures': failures,
        'local_links': len(links), 'browser_errors': errors, 'network_subresources': network,
        'source_hashes': {'report.html': sha(report), 'report.manifest.json': sha(run / 'report.manifest.json')},
        'script_sha256': sha(__file__), 'screenshots': {p.name: sha(p) for p in sorted(folder.glob('*.png'))},
        'visual_inspection': 'pending', 'scope': 'Display fidelity and controls, not literary or population acceptance.'}
    (folder / 'qa.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps({k: result[k] for k in ('passed', 'checks_passed', 'exact_text_fields', 'exact_lists', 'exact_life_notes', 'retained_failures')}))


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__); ap.add_argument('--run', type=Path, required=True)
    main(ap.parse_args().run)
