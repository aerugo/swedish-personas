"""Exact static display checks and optional isolated Chrome screenshots."""
import argparse
import hashlib
import html
import json
import subprocess
import tempfile
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote,urlparse


class Structure(HTMLParser):
    def __init__(self):
        super().__init__();self.ids=[];self.links=[];self.pairs=0
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if 'id' in a:self.ids.append(a['id'])
        if tag=='a':self.links.append(a.get('href',''))
        if tag=='div' and a.get('class')=='pair':self.pairs+=1


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--run',type=Path,required=True);ap.add_argument('--screenshots',action='store_true')
    args=ap.parse_args();run=args.run.resolve();report=run/'report.html';page=report.read_text()
    parser=Structure();parser.feed(page)
    assert parser.pairs==3 and len(parser.ids)==len(set(parser.ids))
    for link in parser.links:
        if link.startswith('#'):assert link[1:] in parser.ids
        elif not urlparse(link).scheme:assert (run/unquote(link)).exists()
    count=0
    reading=json.loads((run/'editorial_reading.json').read_text())
    for arm,label in [('sketch','control'),('defined','personality')]:
        source=run/'arms'/arm/'profiles.jsonl'
        assert hashlib.sha256(source.read_bytes()).hexdigest()==reading['profile_hashes'][label]
        for p in map(json.loads,source.read_text().splitlines()):
            assert len(p['texts'])==11
            for value in p['texts'].values():
                assert '<p>'+html.escape(value,quote=True)+'</p>' in page
                count+=1
            for key in ('skills_and_expertise_list','hobbies_and_interests_list'):
                assert '<p>'+html.escape(', '.join(p[key]),quote=True)+'</p>' in page
                count+=1
    result={'report_sha256':hashlib.sha256(report.read_bytes()).hexdigest(),
        'exact_text_and_list_values':count,'people':parser.pairs,'anchors_and_links_valid':True,
        'screenshots':[],'browser_dom_checks':False,'quality_claim':False}
    qa=run/'visual_qa';qa.mkdir(exist_ok=True)
    if args.screenshots:
        # Chrome's macOS CLI applies a 500px minimum layout width; narrower
        # screenshot clips are not a reliable mobile-device emulation.
        for name,width,height in [('desktop',1440,2000),('narrow',500,2200)]:
            destination=qa/(name+'.png')
            with tempfile.TemporaryDirectory(prefix='personas-report-chrome-') as profile:
                command=['/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
                    '--headless=new','--disable-gpu','--no-first-run','--no-default-browser-check',
                    '--disable-background-networking','--disable-extensions','--disable-sync',
                    '--hide-scrollbars','--run-all-compositor-stages-before-draw',
                    '--virtual-time-budget=3000','--user-data-dir='+profile,
                    '--window-size='+str(width)+','+str(height),'--screenshot='+str(destination),
                    report.as_uri()]
                process=subprocess.run(command,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=45)
                (qa/(name+'.log')).write_bytes(process.stdout+process.stderr)
                assert process.returncode==0 and destination.stat().st_size>10000
            result['screenshots'].append(str(destination.relative_to(run)))
    (qa/'verification.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result))


if __name__=='__main__':main()
