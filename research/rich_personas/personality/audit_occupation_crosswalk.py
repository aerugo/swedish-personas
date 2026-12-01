"""Inspect SCB's actual SSYK/ISCO key; never resolve a split by counting titles."""
import csv
import hashlib
import json
import re
import xml.etree.ElementTree as ET
import zipfile
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
RAW = HERE/'raw/ssyk2012_isco08_20160905.xlsx'
EXPECTED = '3f5d8959a544dab44216a04b56d1f407b2896773610a97bf780619a9746d2136'
URL = 'https://www.scb.se/contentassets/0c0089cc085a45d49c1dc83923ad933a/webb_nyckel_ssyk2012_isco-08_20160905.xlsx'
GROUPS = {'1':1,'2':1,'3':1,'4':2,'5':2,'6':3,'7':3,'8':3,'9':4}


def extract():
    assert hashlib.sha256(RAW.read_bytes()).hexdigest() == EXPECTED
    ns={'s':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
    result={}
    with zipfile.ZipFile(RAW) as z:
        strings=[''.join(x.itertext()) for x in ET.fromstring(z.read('xl/sharedStrings.xml')).findall('s:si',ns)]
        for row in ET.fromstring(z.read('xl/worksheets/sheet2.xml')).findall('.//s:row',ns):
            cells={}
            for cell in row.findall('s:c',ns):
                value=cell.find('s:v',ns)
                if value is not None:
                    cells[re.sub('[0-9]','',cell.get('r'))]=strings[int(value.text)] if cell.get('t')=='s' else value.text
            if not re.fullmatch(r'\d{3,4}',cells.get('A','')):
                continue
            code=cells['A'].zfill(4)
            assert code not in result
            assert re.fullmatch(r'\d{3,4}(,\s*\d{3,4})*',cells['C'])
            isco=[x.strip().zfill(4) for x in cells['C'].split(',')]
            groups=sorted({GROUPS[x[0]] for x in isco if x[0] in GROUPS})
            unsupported=any(x[0] not in GROUPS for x in isco)
            status='out_of_four_group_scope' if unsupported else 'unique_coarse_group' if len(groups)==1 else 'ambiguous_coarse_groups'
            result[code]={'isco08':isco,'possible_piaac_groups':groups,'status':status,
                          'sheet':'Nyckel','row':int(row.get('r')),
                          'first_digit_shortcut_agrees':not unsupported and groups==[GROUPS.get(code[0])]}
    assert len(result)==429
    return result


def main():
    mapping=extract()
    source=ROOT/'data/scb/occupation4_by_education_age_sex_2024.csv'
    counts,labels,age_bands=Counter(),{},set()
    with source.open() as f:
        for row in csv.DictReader(f):
            code=row['Yrke2012'];counts[code]+=float(row['count'])
            labels[code]=row['Yrke2012_text'];age_bands.add(row['Alder'])
    by_status=Counter()
    for code,n in counts.items():
        by_status[mapping.get(code,{}).get('status','unmapped')]+=n
    from build_piaac_model import RAW as PIAAC_RAW, SOURCE_SHA256
    assert hashlib.sha256(PIAAC_RAW.read_bytes()).hexdigest()==SOURCE_SHA256
    with PIAAC_RAW.open(encoding='utf-8-sig') as f:
        reader=csv.DictReader(f,delimiter=';')
        education_names=[n for n in reader.fieldnames if n.startswith('B2_Q01') or n.startswith('EDCAT')]
        education_frequencies={n:Counter() for n in education_names}
        for row in reader:
            for n in education_names:education_frequencies[n][row[n]]+=1
    education_source=ROOT/'data/scb/education_by_county_age_sex_2025.csv'
    with education_source.open() as f:
        education_labels={r['UtbildningsNiva']:r['UtbildningsNiva_text'] for r in csv.DictReader(f)}
    output={'version':'ssyk-piaac-crosswalk-audit-0.1','active':False,
        'source_url':URL,'source_sha256':EXPECTED,'code_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'group_definition_source':'https://www.oecd.org/en/publications/do-adults-have-the-skills-they-need-to-thrive-in-a-changing-world_b263dc5d-en/full-report/outcomes-of-investment-in-skills_44d6c788.html',
        'group_definition_locator':'Note 8','mapping':mapping,
        'counts_of_categories':dict(Counter(x['status'] for x in mapping.values())),
        'employee_table_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),
        'employee_input_ages':sorted(age_bands),
        'employee_input_scope':'All rows of the frozen 2024 SCB occupation/education/age/sex extract; not a projected 16–65 target cohort.',
        'employee_counts_by_mapping_status':dict(by_status),
        'unmapped_source_codes':{c:{'count':n,'label':labels[c]} for c,n in counts.items() if c not in mapping},
        'education':{'scb_labels':education_labels,
            'scb_source_sha256':hashlib.sha256(education_source.read_bytes()).hexdigest(),
            'piaac_source_sha256':SOURCE_SHA256,
            'piaac_public_variable_frequencies':{k:dict(v) for k,v in education_frequencies.items()},
            'status':'not_an_executable_crosswalk',
            'gap':'SCB duration-based postsecondary categories do not directly distinguish the PIAAC ISCED97 professional/bachelor/master categories. More detailed public B2_Q01 and B2_Q01_TC1 fields are suppressed; do not silently assign one PIAAC category or a uniform mixture.'},
        'unique_group_shortcut_disagreements':{c:{**v,'employee_count':counts[c],'label':labels.get(c)}
            for c,v in mapping.items() if v['status']=='unique_coarse_group' and not v['first_digit_shortcut_agrees']},
        'policy':'Use the official key. Resolve only unique coarse-group mappings; split codes require evidence for mixture weights or an explicit no-link fallback. Counts of job titles or crosswalk alternatives are not workforce shares. No production link activated.'}
    path=HERE/'ssyk_piaac_crosswalk_audit_2026-11-29.json'
    path.write_text(json.dumps(output,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({k:output[k] for k in ('counts_of_categories','employee_counts_by_mapping_status','unmapped_source_codes','unique_group_shortcut_disagreements')},ensure_ascii=False))


if __name__=='__main__':
    main()
