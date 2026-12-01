"""Browser QA for the fixed-life writer comparison."""
import hashlib
import json
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[3]
RUN = ROOT / 'artifacts/rich/gemma_low_pressure25_fixed2'

def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()

def main():
    path=RUN/'comparison.html';out=RUN/'visual_qa';out.mkdir(exist_ok=True)
    errors=[];checks=[]
    with sync_playwright() as pw:
        browser=pw.chromium.launch(headless=True,executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome')
        for width,height in ((1440,1000),(390,844)):
            page=browser.new_page(viewport={'width':width,'height':height})
            page.on('pageerror',lambda e:errors.append(str(e)))
            page.goto(path.as_uri(),wait_until='load')
            assert page.locator('section.person').count()==2;checks.append('two people:'+str(width))
            assert page.locator('section.person .field').count()==26;checks.append('all fields/lists:'+str(width))
            assert page.locator('section.person .pair').count()==26;checks.append('two versions per field:'+str(width))
            assert 'inför inte' in page.locator('.notice').inner_text();checks.append('rejection visible:'+str(width))
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1');checks.append('no horizontal overflow:'+str(width))
            page.screenshot(path=str(out/('comparison_'+str(width)+'.png')))
            page.close()
        assert not errors;browser.close()
    (out/'qa.json').write_text(json.dumps({'passed':True,'checks':checks,'browser_errors':errors,'source_sha256':sha(path),'screenshots':{p.name:sha(p) for p in out.glob('*.png')},'scope':'Display and layout QA only.'},indent=2)+'\n')
    print(json.dumps({'passed':True,'checks':len(checks)}))
if __name__=='__main__':main()
