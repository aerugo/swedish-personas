"""Reconcile the 75 historical review entries without claiming content acceptance."""
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'reports/release-v4'
def read(path): return json.loads((ROOT / path).read_text())
def sha(path): return hashlib.sha256((ROOT / path).read_bytes()).hexdigest()
old = read('reports/review-2026-11-30/findings.json')
anatomy = read('reports/pipeline-anatomy-2026-11-30/report-data.json')
assert old == anatomy['findings'] and len(old) == 75
assert [f['id'] for f in old] == [f'F{i:03}' for i in range(1,76)]
html = (ROOT / 'reports/review-2026-11-30/report.html').read_text()
assert all(f'id="{f["id"]}"' in html for f in old)
review_bytes = (OUT / 'biography-review.json').read_bytes()
review = json.loads(review_bytes)
snapshot = OUT / 'historical-findings-inputs/biography-review-at-assessment.json'
snapshot.parent.mkdir(exist_ok=True)
snapshot.write_bytes(review_bytes)

# Each acceptance question addresses the individual observation. It is not a
# mechanical keyword ban and does not require replacing unusual people.
rows = '''F001|Name and parental origins|Validate name/family-country combination frequencies and retain plausible surname histories; do not rename Eva by intuition.
F002|Reassuring character template|Compare character, actions and concerns across the cohort; synonym changes do not demonstrate individuality.
F003|Wrong spouse role word|Check spouse nouns and pronouns against the established relationship account in every final field.
F004|Orientation presented as health|Preserve orientation in the record and review whether its narrative placement is personally relevant and nonmedical.
F005|Disconnected religious variables|Establish a supported joint for affiliation, importance, belief, prayer, attendance and membership; review invented paradox explanations separately.
F006|Circular museum motive|Review whether specific interests add substance without requiring a motive for every activity.
F007|Deprivation softened to preference|Trace inability to replace worn clothes from assignment through life note to final text with its economic meaning intact.
F008|Individual membership becomes household fact|Separate individual church membership from invented family practices and verify origin labels.
F009|Blanket child-health assurance|Limit health and care claims to the scope of child indicators and explicitly chosen compatible fiction.
F010|Calmness explains the whole person|Preserve concrete politeness without allowing it to become an interchangeable global character assessment.
F011|Personality transmission unproven|Use matched contrasts or other comparative evaluation of sampled aspects; do not require anger in one portrait.
F012|Nonmembership becomes leaving|Keep current church membership distinct from an explicitly invented transition history.
F013|Crafts define an entire character|Evaluate varied craft realizations and narrative roles without changing the sampled broad activity.
F014|Conviction becomes redemption|Review the range of present relationships to past offences; do not impose regret or reform on each person.
F015|Unidiomatic friends expression|Verify a natural Swedish description of meeting friends against the intended action.
F016|Attendance without belief|Evaluate religious dependency frequencies and invented social motives separately while retaining credible unusual combinations.
F017|Reading becomes a print-book preference|Separate measured visit/reading frequency from fictional media, borrowing and genre choices.
F018|Name, origin and assumed migration archetype|Check modeled name/origin frequencies; retain unknown residence grounds and avoid inferring refugee status or religion.
F019|Volunteering replaces activity status|Represent employment, study, retirement or unknown activity explicitly before interpreting civic engagement as work.
F020|Photography becomes an identity|Keep broad activity occurrence distinct from enthusiasm, expertise and a dominant pastime.
F021|Travel repeats calm-paced framing|Compare concrete travel choices and interactions across people instead of replacing calmness words.
F022|Gaming implies technical competence|Support specific abilities with concrete established tasks; gaming alone must not certify broad expertise.
F023|Membership forces a religious passage|Allow a membership assignment to remain a silent constraint when it adds little personal substance.
F024|Malformed gaming phrase|Check local Swedish wording while retaining the person's established gaming activity.
F025|Health indicators imply balanced lifestyle|Verify that limited child-health indicators do not become a blanket health or lifestyle assessment.
F026|Software word used for education|Use the correct Swedish educational term without changing the sampled educational assignment.
F027|Unnamed instrument lacks specificity|Review compatible, varied fictional instruments and practices without asserting national subtype frequencies.
F028|Activities always provide wellbeing|Compare concrete pleasures, irritations and social situations without requiring therapeutic framing or conflict.
F029|Country and work migration disconnected|Validate country/region, residence grounds and work relationships; neither the name adapter nor a regional transport proves country-specific calibration.
F030|Nonresident child's arrangement missing|Establish the daughter's location and contact arrangement without assuming she lives in Sweden.
F031|Broad role-playing becomes a heavy commitment|Check chosen subtype and time burden against the rest of the life; avoid claiming measured subtype frequency.
F032|Civic occurrence implies deep commitment|Keep occurrence, intensity and motive separate and permit occasional practical participation.
F033|Country and protection grounds|Validate conditional country/residence-ground frequencies without declaring an individual Chinese protection case impossible.
F034|Victimization causes anxiety|Trace the causal claim through life material and prose; treat it as deliberate fiction rather than measured causation.
F035|Every activity becomes recovery|Review ordinary interests and genuine anxiety without requiring each activity to have therapeutic meaning.
F036|Crafts repeat soothing precision|Evaluate diverse concrete practices and roles while preserving the original broad activity.
F037|Nonbelief becomes spiritual searching|Allow nonbelief to remain a state without inventing a substitute search for meaning.
F038|Occupational precision defines personality|Distinguish accurate work from a global assessment of order and reliability.
F039|Fictional repertoire repeats names|Measure supporting-character, pet and scene diversity; a single common repeated name is not an error.
F040|Spouse and parental home unexplained|Make the shared living and spouse arrangement coherent without treating the household classification as emotional evidence.
F041|Screening jargon reaches portrait|Retain screening-versus-diagnosis scope while expressing an appropriate account without invented symptoms.
F042|Malformed final word|Verify the corrected Swedish word in the exact final field and retain a correction receipt.
F043|Generic inner-life summary|Compare particular conduct and relationships rather than reassuring precision, routines and searching labels.
F044|Gender identity explains every domain|Keep identity and pronouns while checking that work and relationships have their own particular content.
F045|Offence implies shame and lasting traces|Treat secrecy and emotional consequences as chosen individual fiction, not a required crime arc.
F046|Malformed Swedish survives writer|Verify idiomatic Swedish against the accepted final text, not just JSON shape or word count.
F047|Weekly reading becomes books completed|Preserve reading frequency through life material and prose; any completed-book quantity must be explicit compatible fiction.
F048|Clothing deprivation becomes wardrobe renewal|Retain inability to replace worn clothing while allowing compatible secondhand practices.
F049|No tobacco implies general health|Ensure absence of smoking or snus does not certify overall health.
F050|Malformed compound|Verify the specific Swedish compound and preserve the original response plus correction evidence.
F051|Reading quantity intensified twice|Audit life-note quantity and writer intensification separately; neither follows from weekly reading alone.
F052|Unmarried status becomes freedom preference|Distinguish civil status from deliberate lifelong motives and evaluate variety across similar records.
F053|Victimization becomes phone fraud and vigilance|Keep incident subtype and emotional consequence explicitly fictional and compatible with the measured victimization definition.
F054|Family/work balance becomes praise|Preserve the blended household while reviewing interchangeable reassuring assessment across the cohort.
F055|Malformed vaping expression|Correct idiomatic Swedish without changing the sampled tobacco or vaping fact.
F056|Baptism spelling changes meaning|Check the intended Swedish word in context and separately review whether baptism history is established fiction.
F057|Membership implies baptism history|Separate current membership from the invented route by which it arose.
F058|Toddler uses infant template|Review age-appropriate ordinary variation without diagnosing delay or declaring an ambiguous description impossible.
F059|One child scene fills many fields|Review all eleven fields together for distinct, age-appropriate substance and unnecessary scene repetition.
F060|Birthplaces imply secure two-parent childhood|Keep birthplace distinct from childhood co-residence and emotional conditions; the new birthplace joint does not measure either.
F061|Manual work implies moral virtue|Describe concrete work and satisfaction without making occupation certify honesty or character.
F062|Past-year non-use becomes improvement story|Retain the period and unknown prior use; any decision, recovery or energy benefit must be deliberate compatible fiction.
F063|Own children disappear from account|Maintain a coherent account of two own children and one stepchild without requiring counts in every field.
F064|Parent education implies encouragement|Treat childhood encouragement as chosen fiction rather than an automatic consequence of parental attainment.
F065|Malformed clothing word|Verify the local Swedish correction without altering economic or clothing circumstances.
F066|Spelling error|Verify the exact corrected word and preserve a reviewable correction receipt.
F067|Job membership implies broad competence|Check task-specific abilities against established experience rather than inferring general group-dynamics expertise.
F068|School geography and migration ambiguous|Clarify where school years occurred without falsely treating nine school years and four Swedish years as a contradiction.
F069|Migration and civic activity imply mentorship|Support particular abilities and experience without automatically converting participation into authority.
F070|Victimization becomes card fraud and vigilance|Trace the fictional subtype and consequence to life construction and avoid presenting them as measured facts.
F071|Partner introduced through ceremony|Establish the relationship with coherent shared-life detail rather than using a holiday gesture as a substitute.
F072|Reading quantity appears in work field|Preserve source frequency at the life stage and review field placement before accepting final wording.
F073|Current nonmembership becomes departure|Keep membership state and transition history separate in both life material and prose.
F074|Older age receives inner-peace template|Compare particular relationships and habits instead of assuming serenity or mental sharpness.
F075|Ordinary reading inflated into expertise|Use specific knowledge or demonstrated tasks without turning basic reading into exceptional skill.'''
items = {}
for line in rows.splitlines():
 ident,title,acceptance = line.split('|')
 items[ident] = (title,acceptance)
assert set(items) == {x['id'] for x in old}

sources = {
 'release_config': ('config/release-v4.json', 'Selected release settings: family-birthplaces, editor off, full writer brief, work before life, chronology; migration scenario null.'),
 'identity_implementation': ('src/rich_identity.py', 'Strict family-identity reconstruction and row/profile comparison; a structural contract, not external calibration.'),
 'family_verification': ('reports/name-family-birthplaces-2026-12-01/verification.json', 'Numerical and behavioral verification of the experimental family-birthplace mechanism.'),
 'family_model': ('reports/name-family-birthplaces-2026-12-01/model.json', 'Explicit experimental assumptions, including uncalibrated birthplace likelihoods.'),
 'attendance': ('src/rich_religious_practice.py', 'One attendance draw and derived threshold, with empty conditioning; this is not a full religious joint.'),
 'migration': ('src/rich_migration_joint.py', 'Optional regional association; country-specific association remains unmeasured and this release leaves the option disabled.'),
 'work': ('src/rich_work.py', 'Catalogue-bound established work precedes life; it does not fill every unknown activity status.'),
 'chronology': ('src/rich_birth_chronology.py', 'Birth-age arithmetic normalization; it does not validate all narrative chronology or shared family detail.'),
 'reliability': ('src/rich_reliability.py', 'Origin and fixed-base conflict checks; not a natural-language semantic equivalence proof.'),
 'style': ('research/rich_personas/methods/writer_styleguide_sv_v1.txt', 'Existing instructions for concrete Swedish, source scope, fictional detail and distinct fields; instructions alone are not quality evidence.'),
 'current_review': ('reports/release-v4/historical-findings-inputs/biography-review-at-assessment.json', 'Frozen copy of the current editorial review at this assessment; incomplete cohort coverage and unresolved findings remain explicit.'),
 'pipeline_report': ('docs/PIPELINE_REPORT_V4.md', 'Current explanation of mechanism boundaries and acceptance limits.'),
 'historical_traces': ('reports/review-2026-11-30/stage-traces.json', 'Seven targeted historical traces; do not generalize first-stage attribution to every finding.'),
}
source_records = {k:{'path':p,'sha256':sha(p),'scope':scope} for k,(p,scope) in sources.items()}

category_state = {
'C01': ('population_validation_open','Open population validation','The selected family-birthplace mechanism addresses one missing dependency. It does not establish a complete population joint or country-specific migration/religion calibration.',['release_config','family_verification','family_model','attendance','migration']),
'C02': ('content_evaluation_open','Open content evaluation','The Swedish guide asks for concrete, nonidealized portraits. No accepted matched or cohort-level result closes the historical characterization finding.',['style','current_review']),
'C03': ('source_preserved_narrative_open','Source retained; narrative open','The release preserves the sampled record and checks origin/fixed-base boundaries. Those checks do not prove that natural-language wording preserves measurement meaning.',['release_config','reliability','style','current_review']),
'C04': ('content_evaluation_open','Open content evaluation','Compatible fictional motives remain allowed. Existing guidance and a model change do not establish that stock causal stories have disappeared.',['style','current_review']),
'C05': ('attention_review_open','Open attention review','The full brief and eleven-field interface retain context; they do not prove proportionate prominence, semantic survival or nonrepetition.',['release_config','style','current_review']),
'C06': ('continuity_review_open','Open continuity review','Established life material and birth-age normalization supply constraints. They do not prove complete family arrangements or final-text chronology.',['release_config','chronology','current_review']),
'C07': ('realization_diversity_open','Open realization diversity','Broad activities remain statistical assignments; subtypes, motives and supporting names remain fiction. No measured cohort repertoire result closes this finding.',['style','current_review']),
'C08': ('comparative_evaluation_open','Open comparative evaluation','A retained personality draw and temperament stage do not establish a distinctive effect in final portraits. No new matched-contrast acceptance is cited.',['pipeline_report','current_review']),
'C09': ('editorial_acceptance_open','Open editorial acceptance','Natural Swedish requires final-text review. The current review snapshot contains language findings; schema acceptance and a different model do not close this class.',['style','current_review']),
'C10': ('scope_review_open','Open scope review','Fixed source scope and existing writing guidance constrain claims. Blanket health, developmental and competence interpretations still require content review.',['reliability','style','current_review']),
'C11': ('work_and_language_review_open','Open work/language review','Catalogue-bound work and source-scope guidance supply constraints. Unknown activity status and measurement-language leakage remain distinct open issues.',['release_config','work','style','current_review']),
}
exceptions = {
 'F001': ('structural_mitigation_validation_open','New mechanism; validation open','The selected early joint now draws name-linked person/mother/father birthplaces coherently and is checked numerically. Its associations are experimental, so this is a mechanism change rather than a verified correction of Eva or national combination frequencies.',['release_config','identity_implementation','family_verification','family_model']),
 'F018': ('structural_mitigation_validation_open','New mechanism; validation open','Name/family-birthplace dependence is now selected. Residence ground, refugee status and religion are not thereby established; the release does not infer a migration archetype from the name.',['release_config','identity_implementation','family_model','migration']),
 'F029': ('structural_mitigation_validation_open','Partial mechanism; validation open','The new identity joint addresses name/origin dependence. The optional regional migration association is disabled in this release; even that option does not establish country-specific work/residence-ground frequencies.',['release_config','family_model','migration']),
 'F005': ('population_validation_open','Open religious joint','Attendance and its monthly threshold now share one draw, but the attendance source uses no conditioning. No complete affiliation/belief/prayer/membership/attendance calibration is claimed.',['attendance','release_config']),
 'F016': ('population_validation_open','Open religious joint','The attendance marginal and derived threshold do not resolve age/belief/affiliation dependence or justify an individual social-tradition motive.',['attendance','release_config']),
 'F033': ('population_validation_open','Open migration calibration','The release leaves regional migration association disabled. Country-specific protection-ground frequencies remain unvalidated; a rare individual case is not thereby impossible.',['release_config','migration']),
 'F019': ('work_and_language_review_open','Open activity-status coverage','Pre-life work freezes an established occupation when available. It does not convert an unknown register/activity state into employment, retirement or study, and volunteering cannot fill that gap.',['release_config','work']),
 'F060': ('content_evaluation_open','Open childhood inference','The new joint supplies parent birthplaces, not childhood co-residence or emotional security. The historical causal inference therefore remains a writing concern.',['family_model','style','current_review']),
}
trace_ids = {'F007':0,'F034':1,'F047':2,'F051':3,'F062':4,'F070':5,'F072':6}
findings=[]
for i,f in enumerate(old):
 state,label,note,evidence = exceptions.get(f['id'], category_state[f['category']])
 title,acceptance=items[f['id']]
 entry={'id':f['id'],'title':title,'historical':{
  'person_id':f['person_id'],'person_name':f['person_name'],'person_index':f['person_index'],'jsonl_line':f['jsonl_line'],
  'category':f['category'],'kind':f['kind'],'assessment_by':f['assessment_by'],'interpretation':f['interpretation'],
  'review_anchor':'reports/review-2026-11-30/report.html#'+f['id'],
  'finding_pointer':'reports/review-2026-11-30/findings.json#/'+str(i),
  'pipeline_pointer':'reports/pipeline-anatomy-2026-11-30/report-data.json#/findings/'+str(i),
  'evidence_paths':[e['path'] for e in f['evidence']],
  'quoted_evidence_sha256':[hashlib.sha256(e['quote'].encode()).hexdigest() for e in f['evidence']],
  'sampled_anchor_count':len(f['sampled_anchors']),'stage_status':f['stage_status']},
  'current':{'status':state,'label':label,'assessment':note,'evidence_ids':evidence,'verified_fixed':False,
             'remaining_acceptance':acceptance,'old_portrait_rewritten':False,'same_person_retest_claimed':False}}
 if f['id'] in trace_ids:
  entry['historical']['targeted_stage_trace']='reports/review-2026-11-30/stage-traces.json#/'+str(trace_ids[f['id']])
 findings.append(entry)
counts=Counter(f['current']['status'] for f in findings)
manifest={'schema_version':'historical-findings-v4-1','assessed_utc':datetime.now(timezone.utc).isoformat(),
 'status':'all_historical_findings_mapped_acceptance_not_inferred',
 'historical_sources':{p:sha(p) for p in ['reports/review-2026-11-30/findings.json','reports/review-2026-11-30/manifest.json','reports/pipeline-anatomy-2026-11-30/report-data.json']},
 'scope':{'historical_persons':20,'numbered_findings':75,'categories_with_findings':11,'cross_cutting_category':'C12 has no extra numbered finding','historical_and_anatomy_findings_exactly_equal':True,'historical_html_anchors_verified':75,'verified_fixed_findings':0,
 'current_review_at_assessment':{'status':review['status'],'reviewed_count':review['reviewed_count'],'target_count':review['target_count'],'finding_categories':dict(Counter(x['category'] for p in review['profiles'] for x in p['findings']))}},
 'methodology':['Preserve every original interpretation and its individual evidence pointer; do not convert close-reading judgments into population prevalence.',
 'Compare selected release configuration and inspect relevant implementation/evidence boundaries; existing prompts and validators are only structural mitigations.',
 'Freeze the ongoing current editorial review as evidence of its actual coverage at assessment time; do not imply all100 biographies or historical people have been reread.',
 'Do not mark a historical finding fixed without a specific accepted retest; new identities and model outputs are not a controlled repair of the twenty old people.',
 'Separate arithmetic/source integrity, population calibration, prose semantics and literary diversity; none is a substitute for another.'],
 'status_counts':dict(counts),'evidence':source_records,'findings':findings}
(OUT/'historical-findings.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n')

def link(path,label):return '['+label+'](../'+path+')'
lines=['# Historical findings carried into v4','',
 'All **75 findings** from the twenty-person review are preserved and mapped below. The historical review and pipeline-anatomy report contain exactly the same finding records. **None is marked fixed by this reconciliation.** A new mechanism, successful export or model change is not an accepted retest of an old content finding.','',
 'The [machine register](../reports/release-v4/historical-findings.json) contains the original interpretation, person ID, evidence paths, exact quote hashes, historical anchors, current assessment and a specific remaining acceptance question for every entry. The old portraits and receipts remain unchanged.','',
 '## What has changed, and what remains open','',
 '- The early name/family-birthplace joint is selected and has numerical/behavioral verification. This partially addresses F001, F018 and F029; experimental associations and missing broader dependencies remain explicit.',
 '- The release retains the complete statistical draw with the component editor disabled. This protects the population record; it does not prove that a life note or final sentence preserves a measurement’s meaning.',
 '- Work precedes life where an occupation is established, and birth-age arithmetic is checked. These mechanisms do not certify every activity status, shared-family arrangement or final-text chronology.',
 '- The current Swedish guide and structural validators remain useful constraints. They do not establish natural language quality, varied character, source-faithful wording or observable personality effects.','',
 f'At this assessment the current editorial review had read **{review["reviewed_count"]} of {review["target_count"]}** biographies and was **{review["status"].replace("_"," ")}**. The [frozen review snapshot](../reports/release-v4/historical-findings-inputs/biography-review-at-assessment.json) records language, chronology, family-scope and source-meaning concerns. This is a separate new cohort, not a retest of the original twenty people. Later delivery status belongs in the [acceptance register](RELEASE_V4_STATUS.md) and current [biography review](../reports/release-v4/biography-review.json).','',
 '## Method and evidence','',
 'Each finding links directly to the unchanged historical observation and exact text. Its current status separates implementation from evidence of outcome. Seven historical source-to-life-to-prose traces are retained; the register does not invent a first failure stage for the other findings. The acceptance questions preserve credible unusual people and compatible fiction rather than turning criticism into keyword bans or demands for modal characters.','',
 'The release configuration leaves the optional regional migration model disabled. Its existence would in any case not establish country-specific calibration. Religious attendance and its monthly threshold share a draw, but no complete affiliation/belief/prayer/attendance/membership joint is claimed.','',
 '| Current evidence | What it establishes |','| --- | --- |']
for key in ['release_config','identity_implementation','family_verification','family_model','attendance','migration','work','chronology','reliability','style','current_review']:
 record=source_records[key]
 lines.append('| '+link(record['path'],key.replace('_',' '))+' | '+record['scope']+' |')
lines += ['', '## Finding register','', 'The short descriptions below are navigation labels. The original, more nuanced interpretation remains authoritative in each linked historical finding. “Open” means the acceptance evidence has not been supplied here; it does not assert that every new biography repeats the old issue.','']
for cat, definition in anatomy['categories'].items():
 group=[f for f in findings if f['historical']['category']==cat]
 lines += ['### '+cat+' — '+definition['title'],'']
 if not group:
  lines += ['Cross-cutting evaluation requirement: code checks, source hashes and export integrity answer different questions from portrait quality. It adds no extra numbered finding. No new comparative literary acceptance is claimed here.','']
  continue
 lines += ['| Finding and historical person | Current status | Remaining acceptance question |','| --- | --- | --- |']
 for f in group:
  lines.append('| '+link(f['historical']['review_anchor'],f['id']+' · '+f['historical']['person_name'])+' — '+f['title']+' | '+f['current']['label']+' | '+f['current']['remaining_acceptance']+' |')
 lines += ['']
lines += ['## How an entry can close','',
 'Add a specific current artifact, final-text hash and scoped assessment that answers the entry’s acceptance question. For population claims, include supported conditional evidence and distribution checks; for content claims, inspect the relevant assignment, life material and final wording. Cohort-level repetition and personality transmission need comparative evidence. Preserve the old status and observation as history, and identify whether the new evidence concerns the original person, a controlled contrast or a different release cohort.','',
 'Completing this register closes the documentation task of accounting for all 75 findings. It does not itself close the scientific or editorial findings.','']
(ROOT/'docs/HISTORICAL_FINDINGS_V4.md').write_text('\n'.join(lines))
print(json.dumps({'findings':len(findings),'statuses':dict(counts),'reviewed_current_biographies':review['reviewed_count'],'verified_fixed':0,'historical_anchors_verified':75}))
