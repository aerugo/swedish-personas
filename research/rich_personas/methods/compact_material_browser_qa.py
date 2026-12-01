"""Verify every material passage and full input record in the local HTML."""
import hashlib
import json
from pathlib import Path
from urllib.parse import urlparse, unquote
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[3]
RUN=ROOT/'artifacts/rich/gemma_compact_material4_v1'


def main():
    cases=json.loads((RUN/'cases.json').read_text())
    materials=json.loads((RUN/'materials.json').read_text())
    bykey={(m['id'],m['arm']):m for m in materials}
    checks=[];errors=[]
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless=True)
        for width,height in ((1440,1100),(390,844)):
            page=browser.new_page(viewport={'width':width,'height':height})
            page.on('pageerror',lambda err:errors.append(str(err)))
            page.goto((RUN/'report.html').as_uri(),wait_until='load')
            assert page.locator('[data-candidate]').count()==sum(len(m['result']['alternativ']) for m in materials)
            assert page.locator('[data-selected]').count()==len(materials)
            for i,c in enumerate(cases):
                for arm in ('direct','plain_set','weighted_set'):
                    m=bykey.get((c['id'],arm))
                    if m is None:continue
                    for j,a in enumerate(m['result']['alternativ']):
                        assert page.locator(f'[data-candidate="{i}-{arm}-{j}"]').text_content()==a['text']
                        checks.append(f'{width}: exact candidate {i}/{arm}/{j}')
                    assert page.locator(f'[data-selected="{i}-{arm}"]').text_content()==m['selection']['selected_text']
                    checks.append(f'{width}: exact code selection {i}/{arm}')
                assert json.loads(page.locator(f'[data-profile="{i}"]').text_content())==c['source_profile']
                facts={k:v for k,v in c['payloads']['direct'].items() if k!='uppgift'}
                assert json.loads(page.locator(f'[data-facts="{i}"]').text_content())==facts
                checks.append(f'{width}: full original profile and common facts {i}')
            for href in page.locator('a[href]').evaluate_all('(ns)=>ns.map(n=>n.getAttribute("href"))'):
                if href.startswith('#'):assert page.locator(href).count()==1
                elif not urlparse(href).scheme:assert (RUN/unquote(href)).resolve().exists(),href
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
            page.screenshot(path=str(RUN/f'report-{width}.png'))
            page.locator('#case-0 h2').scroll_into_view_if_needed()
            page.screenshot(path=str(RUN/f'material-{width}.png'))
            detail=page.locator('#case-0 details').first
            detail.locator('summary').click();assert detail.get_attribute('open') is not None
            page.locator('details').evaluate_all('(ns)=>ns.forEach(n=>n.open=true)')
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
            checks.append(f'{width}: links/disclosures/expanded width pass')
            page.close()
        browser.close()
    assert not errors,errors
    result={'status':'passed','checks_n':len(checks),'checks':checks,'browser_errors':errors,
        'viewports':[1440,390],'report_sha256':hashlib.sha256((RUN/'report.html').read_bytes()).hexdigest(),
        'scope':'Display integrity, not literary evaluation'}
    (RUN/'browser_qa.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({k:v for k,v in result.items() if k!='checks'}))


if __name__=='__main__':main()
