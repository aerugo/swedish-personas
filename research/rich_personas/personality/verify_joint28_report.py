"""Check displayed fields/links and capture isolated initial browser viewports."""
import argparse
import hashlib
import html
import json
import subprocess
import tempfile
from pathlib import Path
from urllib.parse import unquote,urlparse

from verify_defined_report import Structure


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--screenshots',action='store_true');args=ap.parse_args()
    root=Path(__file__).resolve().parents[3]
    run=root/'artifacts/rich/gemma_joint28_matched3'
    control=root/'artifacts/rich/gemma_aspects27_matched3'
    comparison=run/'comparison.html';page=comparison.read_text();reading=json.loads((run/'editorial_reading.json').read_text())
    parser=Structure();parser.feed(page)
    assert parser.pairs==3 and len(parser.ids)==len(set(parser.ids))
    for link in parser.links:
        if link.startswith('#'):assert link[1:] in parser.ids
        elif not urlparse(link).scheme:assert (run/unquote(link)).exists()
    values=0
    for label,folder in [('control',control),('personality',run)]:
        source=folder/'profiles.jsonl'
        assert hashlib.sha256(source.read_bytes()).hexdigest()==reading['profile_hashes'][label]
        for p in map(json.loads,source.read_text().splitlines()):
            assert len(p['texts'])==11
            for value in p['texts'].values():
                assert '<p>'+html.escape(value,quote=True)+'</p>' in page
                values+=1
            for key in ('skills_and_expertise_list','hobbies_and_interests_list'):
                assert '<p>'+html.escape(', '.join(p[key]),quote=True)+'</p>' in page
                values+=1
    full=(run/'report.html').read_text()
    assert 'Personlighet och yrke, recept 0.28' in full
    for p in map(json.loads,(run/'profiles.jsonl').read_text().splitlines()):
        for value in p['texts'].values():assert '<p>'+html.escape(value,quote=True)+'</p>' in full
    qa=run/'visual_qa';qa.mkdir(exist_ok=True)
    result={'comparison_sha256':hashlib.sha256(comparison.read_bytes()).hexdigest(),
        'report_sha256':hashlib.sha256((run/'report.html').read_bytes()).hexdigest(),
        'comparison_exact_values':values,'full_report_exact_fields':33,'people':3,
        'comparison_anchors_and_links_valid':True,'pipeline_explanation_present':True,
        'screenshots':[],'screenshot_scope':'Initial viewports only; no mobile-device emulation or full-page visual claim'}
    if args.screenshots:
        for name,width,height,target in [('comparison-desktop',1440,2400,comparison),('comparison-narrow',500,3200,comparison),('report-desktop',1440,2000,run/'report.html')]:
            path=qa/(name+'.png')
            with tempfile.TemporaryDirectory(prefix='joint28-report-') as profile:
                command=['/Applications/Google Chrome.app/Contents/MacOS/Google Chrome','--headless=new','--disable-gpu',
                    '--no-first-run','--no-default-browser-check','--disable-background-networking','--disable-extensions',
                    '--disable-sync','--hide-scrollbars','--run-all-compositor-stages-before-draw','--virtual-time-budget=3000',
                    '--user-data-dir='+profile,'--window-size='+str(width)+','+str(height),'--screenshot='+str(path),target.as_uri()]
                process=subprocess.run(command,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=45)
                (qa/(name+'.log')).write_bytes(process.stdout+process.stderr)
                assert process.returncode==0 and path.stat().st_size>10000
            result['screenshots'].append(str(path.relative_to(run)))
    (qa/'verification.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result))


if __name__=='__main__':main()
