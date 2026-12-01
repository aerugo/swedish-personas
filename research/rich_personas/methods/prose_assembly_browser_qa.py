"""Verify every displayed text and report usability in Chrome."""
import argparse
import json
from pathlib import Path
from playwright.sync_api import sync_playwright
from prose_assembly_report import artifacts, preview, read, sha, values


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--run',type=Path,required=True)
    run=ap.parse_args().run.resolve();cases=read(run/'cases.json')
    qa=run/'visual_qa';qa.mkdir(exist_ok=True);checks=[];errors=[];shots=[]
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless=True)
        page=browser.new_page(viewport={'width':1440,'height':1200})
        page.on('pageerror',lambda e:errors.append(str(e)))
        page.goto((run/'report.html').as_uri(),wait_until='load')
        for i,c in enumerate(cases,1):
            d=artifacts(run,c);article=page.locator('#p'+str(i))
            for arm, expected in [('control',values(d['control'])),('assembled',preview(d))]:
                assert article.locator('[data-arm="'+arm+'"] section p').all_text_contents()==[v or 'Ingen tilldelad text.' for _,_,v in expected]
                checks.append('Exact 11 fields/attempts and 2 lists: '+arm+'/'+c['id'])
            assert article.locator('.composition [data-paragraph]').all_text_contents()==d['composition']['stycken']
            checks.append('Exact complete free composition: '+c['id'])
        for width in (1440,390):
            page.set_viewport_size({'width':width,'height':1200});page.evaluate('window.scrollTo(0,0)')
            page.wait_for_timeout(200)
            assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
            path=qa/('overview-'+str(width)+'.png');page.screenshot(path=str(path));shots.append(path.name)
            checks.append('No horizontal overflow at '+str(width))
        page.locator('nav a[href="#p1"]').click()
        page.wait_for_function('Math.abs(document.getElementById("p1").getBoundingClientRect().top)<4')
        page.wait_for_timeout(200);path=qa/'emma-narrow.png';page.screenshot(path=str(path));shots.append(path.name)
        checks.append('Emma anchor navigates')
        page.locator('#p1 .composition summary').click()
        assert page.locator('#p1 .composition').get_attribute('open') is not None
        page.locator('#p1 .composition').scroll_into_view_if_needed()
        page.wait_for_timeout(200);path=qa/'composition-narrow.png';page.screenshot(path=str(path));shots.append(path.name)
        page.locator('#p1 .allocation summary').click()
        assert page.locator('#p1 .allocation').get_attribute('open') is not None
        checks.append('Original composition and allocation disclosures open')
        for href in page.locator('a').evaluate_all('(xs)=>xs.map(x=>x.getAttribute("href"))'):
            if not href.startswith('#'): assert (run/href).is_file(),href
        assert not errors
        browser.close()
    result={'checks':checks,'page_errors':errors,'screenshots':shots,'report_sha256':sha(run/'report.html'),
        'scope':'Exact DOM text for all controls, attempted field allocations and free compositions. 1440/390 overflow, anchor and disclosures, all local links. Viewport screenshots; not a full-page visual inspection.'}
    (qa/'browser_verification.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))


if __name__=='__main__':main()
