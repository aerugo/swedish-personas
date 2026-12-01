"""Exact browser readback of passages, source records and omitted/included IDs."""
import json,hashlib
from pathlib import Path
from urllib.parse import urlparse,unquote
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[3]
RUN=ROOT/'artifacts/rich/gemma_focused_material4_v1'


def main():
    cs=json.loads((RUN/'cases.json').read_text());ms=json.loads((RUN/'materials.json').read_text())
    bykey={(m['id'],m['arm']):m for m in ms};checks=[];errors=[]
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless=True)
        for width,height in ((1440,1100),(390,844)):
            page=browser.new_page(viewport={'width':width,'height':height});page.on('pageerror',lambda err:errors.append(str(err)))
            page.goto((RUN/'report.html').as_uri(),wait_until='load')
            assert page.locator('[data-material]').count()==len(ms)
            for i,c in enumerate(cs):
                for a in ('whole_person','focus_full','focus_reduced'):
                    m=bykey.get((c['id'],a))
                    if m:
                        assert page.locator(f'[data-material="{i}-{a}"]').text_content()==m['result']['alternativ'][0]['text']
                        checks.append(f'{width}: exact passage {i}/{a}')
                    assert json.loads(page.locator(f'[data-input="{i}-{a}"]').text_content())==c['payloads'][a]
                    checks.append(f'{width}: exact input {i}/{a}')
                assert json.loads(page.locator(f'[data-profile="{i}"]').text_content())==c['source_profile']
                assert json.loads(page.locator(f'[data-scope="{i}"]').text_content())==c['scope']['focus_reduced']
                checks.extend([f'{width}: original profile {i}',f'{width}: exact scope {i}'])
            for href in page.locator('a[href]').evaluate_all('(ns)=>ns.map(n=>n.getAttribute("href"))'):
                if href.startswith('#'):assert page.locator(href).count()==1
                elif not urlparse(href).scheme:assert (RUN/unquote(href)).resolve().exists(),href
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
            page.screenshot(path=str(RUN/f'report-{width}.png'))
            page.locator('#case-2 h2').scroll_into_view_if_needed();page.screenshot(path=str(RUN/f'sara-{width}.png'))
            d=page.locator('#case-2 details').first;d.locator('summary').click();assert d.get_attribute('open') is not None
            page.locator('details').evaluate_all('(ns)=>ns.forEach(n=>n.open=true)')
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
            checks.append(f'{width}: links/disclosures/expanded width valid');page.close()
        browser.close()
    assert not errors
    result={'status':'passed','checks_n':len(checks),'checks':checks,'browser_errors':errors,'viewports':[1440,390],
        'report_sha256':hashlib.sha256((RUN/'report.html').read_bytes()).hexdigest(),'scope':'Rendering integrity, not prose acceptance'}
    (RUN/'browser_qa.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({k:v for k,v in result.items() if k!='checks'}))


if __name__=='__main__':main()
