"""Verify the complete local recipe0.30 report in wide and narrow layouts."""
import argparse
import hashlib
import json
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[3];sys.path.insert(0,str(ROOT/'src'))
from rich_report import FIELDS


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--run',type=Path,required=True)
    run=ap.parse_args().run.resolve();qa=run/'visual_qa';qa.mkdir(exist_ok=True)
    rows=[json.loads(x) for x in (run/'profiles.jsonl').read_text().splitlines()]
    checks=[];errors=[]
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless=True)
        page=browser.new_page(viewport={'width':1440,'height':1100})
        page.on('pageerror',lambda e:errors.append(str(e)))
        page.goto((run/'report.html').as_uri())
        assert page.locator('article.person').count()==len(rows)
        for i,row in enumerate(rows):
            fields=page.locator('#person-'+str(i)+' .bio-field');assert fields.count()==11
            for j,key in enumerate(FIELDS):
                actual=' '.join(fields.nth(j).locator(':scope > p').all_text_contents())
                assert actual.split()==row['texts'][key].split(),(row['id'],key)
            body=page.locator('#person-'+str(i)).inner_text()
            for key in ('skills_and_expertise_list','hobbies_and_interests_list'):
                for value in row[key]:assert value in body
        checks.append('All '+str(len(rows)*11)+' fields and all list items match saved portraits')
        page.locator('#search').fill(rows[0]['base']['name'])
        assert page.locator('article.person:visible').count()==1
        page.locator('#search').fill('');assert page.locator('article.person:visible').count()==len(rows)
        checks.append('Search filters and restores all portraits')
        for width in (1440,390):
            page.set_viewport_size({'width':width,'height':1100});page.evaluate('scrollTo(0,0)')
            page.wait_for_timeout(200)
            assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
            page.screenshot(path=str(qa/('overview-'+str(width)+'.png')))
            page.locator('#editorial-reading').scroll_into_view_if_needed()
            page.screenshot(path=str(qa/('reading-'+str(width)+'.png')))
        checks.append('Desktop/mobile have no horizontal overflow')
        assert '9 procent' in page.locator('#pipeline').inner_text()
        checks.append('Pipeline explanation includes explicit new source partition')
        assert not errors;browser.close()
    result={'checks':checks,'page_errors':errors,'report_sha256':hashlib.sha256((run/'report.html').read_bytes()).hexdigest(),
        'scope':'Exact displayed fields/lists, search and 1440/390 layouts. Viewport screenshots, not whole-page visual inspection.'}
    (qa/'browser_verification.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))


if __name__=='__main__':main()
