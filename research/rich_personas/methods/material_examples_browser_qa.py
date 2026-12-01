"""Exact visible material checks, alongside the paired-portrait browser checks."""
import hashlib
import json
from pathlib import Path
from playwright.sync_api import sync_playwright
from paired_portrait_browser_qa import check

ROOT = Path(__file__).resolve().parents[3]
RUN = ROOT / 'artifacts/rich/gemma_material_examples_pair3'


def main():
    check(RUN)
    expected = json.loads((RUN/'life_material_verification.json').read_text())
    errors = []
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', headless=True, args=['--disable-gpu'])
        for width in (1440,390):
            page = browser.new_page(viewport={'width':width,'height':1100})
            page.on('pageerror',lambda e:errors.append(str(e)))
            page.goto((RUN/'life_material.html').as_uri())
            assert page.locator('p.note').all_text_contents() == expected['expected_notes']
            assert page.locator('p.example-note').all_text_contents() == [e['anteckning'] for e in expected['expected_examples']]
            for i,e in enumerate(expected['expected_examples']):
                assert page.locator('.example').nth(i).locator('p').all_text_contents() == [
                    'Statistiskt underlag: '+(' '.join(e['statistik']) or 'Inga nya statistiska uppgifter i detta exempel.'),
                    'Etablerad fiktion: '+(e['etablerad_fiktion'] or 'Ingen ytterligare.'),
                    e['anteckning'], 'Nya fiktiva val: '+e['nya_fiktiva_val']]
            assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth')
            page.screenshot(path=str(RUN/'visual_qa'/('material-%d.png'%width)))
            page.close()
        browser.close()
    assert not errors,errors
    result = {'html_sha256':hashlib.sha256((RUN/'life_material.html').read_bytes()).hexdigest(),
        'exact_generated_notes':len(expected['expected_notes']), 'exact_displayed_examples':len(expected['expected_examples']),
        'widths':[1440,390], 'no_overflow':True, 'page_errors':errors,
        'scope':'Exact displayed text and responsive rendering, not literary or source-validity certification.'}
    assert result['html_sha256']==expected['sha256']
    (RUN/'visual_qa'/'material_browser_verification.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result))


if __name__=='__main__':main()
