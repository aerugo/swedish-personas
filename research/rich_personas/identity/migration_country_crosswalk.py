"""Reconstruct frozen country classifications without fetching or inferring traits."""
import csv
import hashlib
from html.parser import HTMLParser
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[3]
DATA=Path(__file__).with_name('migration_joint_2026-11-30')

class Rows(HTMLParser):
    def __init__(self):
        super().__init__();self.rows=[];self.row=None;self.cell=None
    def handle_starttag(self,tag,attrs):
        if tag=='tr':self.row=[]
        if tag in ('td','th') and self.row is not None:self.cell=''
    def handle_data(self,text):
        if self.cell is not None:self.cell+=text
    def handle_endtag(self,tag):
        if tag in ('td','th') and self.row is not None and self.cell is not None:
            self.row.append(' '.join(self.cell.split()));self.cell=None
        if tag=='tr' and self.row is not None:self.rows.append(self.row);self.row=None

def reconstruct():
    raw=(DATA/'un_m49.html').read_bytes()
    receipt=json.loads((DATA/'un_m49_receipt.json').read_text())
    assert hashlib.sha256(raw).hexdigest()==receipt['sha256']
    parser=Rows();parser.feed(raw.decode());countries={}
    for row in parser.rows:
        if len(row)>=12 and row[0]=='001' and len(row[10])==2 and row[10] not in countries:
            countries[row[10]]={'region_code':row[2],'region_name':row[3],'country':row[8],'m49':row[9]}
    assert countries==json.loads((DATA/'un_m49_countries.json').read_text())
    names={r['Fodelseland']:r['Fodelseland_text'].strip() for r in csv.DictReader(
        (ROOT/'data/scb/birth_country_by_age_2025.csv').open())
        if len(r['Fodelseland'])==2 or r['Fodelseland']=='ÖOF'}
    exceptions={'CY':('020','SCB table note: Europe from 2004'),
        'TR':('020','SCB table note: Europe from 2004'),
        'SU':('050','SCB region explicitly includes Soviet Union'),
        'YU':('020','Historical Yugoslavia; geographic crosswalk'),
        'CS':('020','Historical Serbia and Montenegro; geographic crosswalk'),
        'QT':('020','Historical Czechoslovakia; geographic crosswalk'),
        'XK':('020','Kosovo; geographic crosswalk'),'TW':('040','Taiwan; geographic crosswalk'),
        'ÖOF':('100','Unknown birthplace remains unknown'),'SE':('010','Sweden separately identified by SCB')}
    regions={'150':'020','002':'030','142':'040','019':'050','009':'050'}
    rows={}
    for code,label in names.items():
        if code in exceptions:region,basis=exceptions[code]
        else:region=regions[countries[code]['region_code']];basis='UN M49 broad region, mapped to SCB groups'
        rows[code]={'label':label,'region':region,'basis':basis}
    saved=json.loads((DATA/'country_crosswalk.json').read_text())
    assert rows==saved['countries']
    assert saved['un_source_sha256']==hashlib.sha256((DATA/'un_m49_countries.json').read_bytes()).hexdigest()
    assert saved['source_table_sha256']==hashlib.sha256((DATA/'data.json').read_bytes()).hexdigest()
    print(json.dumps({'un_classifications_verified':len(countries),'generator_country_codes_verified':len(rows),
                      'explicit_exceptions':len(exceptions),'network_calls':0}))

if __name__=='__main__':reconstruct()
