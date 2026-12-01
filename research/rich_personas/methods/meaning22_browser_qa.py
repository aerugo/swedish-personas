"""Chrome checks of exact paired text, controls, links and responsive layout."""
import argparse
import hashlib
import json
from pathlib import Path
from urllib.parse import unquote,urlparse
from playwright.sync_api import sync_playwright


def main(run):
    run = Path(run).resolve()
    report,output = run/'report.html',run/'visual_qa'
    output.mkdir(exist_ok=True)
    cases = json.loads((run/'cases.json').read_text())
    manifest = json.loads((run/'report.manifest.json').read_text())
    checks,errors,requests = [],[],[]
    def check(value,label):
        if not value:
            raise AssertionError(label)
        checks.append(label)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True,executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome')
        page = browser.new_page(viewport={'width':1440,'height':1000})
        page.on('pageerror',lambda e:errors.append(str(e)))
        page.on('request',lambda r:requests.append(r.url))
        page.goto(report.as_uri(),wait_until='load')
        check(page.locator('article.person').count()==3,'all three cases remain visible')
        for case in cases:
            article = page.locator('article[data-person-id="'+case['id']+'"]')
            check(article.count()==1,'case '+case['id'])
            path = run/'profiles'/(case['id']+'.json')
            current = json.loads(path.read_text()) if path.exists() else None
            for version,profile in (('prior',case['source_profile']),('new',current)):
                if profile is None:
                    check(article.locator('.notice').count()>0,'pending/failed notice '+case['id'])
                    continue
                for field,text in profile['texts'].items():
                    check(article.locator('[data-version="'+version+'"][data-text-field="'+field+'"]').text_content()==text,
                          'exact text '+case['id']+'/'+version+'/'+field)
                for key in ('skills_and_expertise_list','hobbies_and_interests_list'):
                    check(article.locator('[data-version="'+version+'"][data-list="'+key+'"] li').all_text_contents()==profile[key],
                          'exact list '+case['id']+'/'+version+'/'+key)
        for href in page.locator('a[href]').evaluate_all('nodes=>nodes.map(n=>n.getAttribute("href"))'):
            if not href.startswith(('http:','https:','#')):
                check((run/unquote(urlparse(href).path)).exists(),'link '+href)
        check(page.evaluate('document.documentElement.scrollWidth <= innerWidth+1'),'desktop no overflow')
        page.screenshot(path=str(output/'desktop_overview.png'))
        page.select_option('#person-filter',cases[0]['id'])
        page.select_option('#field-filter','persona')
        check(page.locator('article.person:visible').count()==1,'person filter')
        check(page.locator('article.person:visible .field:visible').count()==1,'field filter')
        for mode in ('prior','new','compare'):
            page.select_option('#view',mode)
            check(page.locator('body').get_attribute('data-view')==mode,'view '+mode)
            for version in ('prior','new'):
                expected = mode in (version,'compare')
                check(page.locator('article.person:visible .field:visible .version.'+version).is_visible()==expected,
                      'visible version '+mode+'/'+version)
        page.locator('article.person:visible').evaluate('n=>n.scrollIntoView({block:"start"})')
        page.screenshot(path=str(output/'desktop_portrait.png'))
        page.set_viewport_size({'width':390,'height':844})
        page.locator('article.person:visible').evaluate('n=>n.scrollIntoView({block:"start"})')
        page.evaluate('()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))')
        check(page.evaluate('document.documentElement.scrollWidth <= innerWidth+1'),'mobile no overflow')
        page.screenshot(path=str(output/'mobile_portrait.png'))
        page.select_option('#person-filter','all');page.select_option('#field-filter','all')
        check(page.locator('article.person:visible').count()==3,'reset all cases')
        check(page.locator('article.person:visible .field:visible').count()==33,'reset all eleven fields')
        check(not errors,'no browser errors')
        check(all(url.startswith('file:') for url in requests),'no network subresources')
        browser.close()
    sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
    for path,expected in manifest['source_sha256'].items():
        check(sha(path)==expected,'bound source '+path)
    check(sha(report)==manifest['report_sha256'],'report hash unchanged')
    result={'passed':True,'checks_passed':len(checks),'checks':checks,'browser_errors':errors,
            'report_sha256':sha(report),'report_manifest_sha256':sha(run/'report.manifest.json'),
            'script_sha256':sha(__file__),'screenshots':{p.name:sha(p) for p in output.glob('*.png')},
            'visual_inspection':'pending','scope':'Display integrity and controls, not literary or population acceptance.'}
    (output/'qa.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({k:result[k] for k in ('passed','checks_passed','browser_errors','report_sha256')}))


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run',type=Path,required=True)
    main(parser.parse_args().run)
