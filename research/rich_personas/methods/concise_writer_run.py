"""Frozen four-person, two-arm writer-only comparison. No quality retries."""
import argparse
import copy
import hashlib
import json
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'src'))
from inference_client import GroundedClient
from rich_pipeline import StageRunner, digest, source_code_hashes, write_fixed_json, write_json
from rich_request_representation import payload_text
from rich_request_budget import audit_request_budget
from rich_styleguide import SYSTEM
from rich_writer_interface import normalize_prose, validate_writer_output

VERSION = 'concise-writer-fixed-material-0.1'
MODEL = 'nvidia/google/gemma-4-31b-it'
RECIPE = 'rich-swedish-development-0.28'
ARMS = ('control', 'concise')
MAX_TOKENS, TEMPERATURE = 8192, 0.7
PLAN = Path(__file__).with_name('CONCISE_WRITER_PLAN_2026-11-29.md')
CASES = (
    ('gemma_joint28_matched3', '013bbc7a712af8a0b98ffdea5c02aa11'),
    ('gemma_joint28_matched3', 'ef1fed232ad9ad508452b72d443a7220'),
    ('gemma_styleguide_v1_8k', '095f7fa94d2cfc625caef9e793c87902'),
    ('gemma_styleguide_v1_8k', 'e27c54f48a2e00c1ad7f26a76d3e7f60'),
)

CONCISE = '''Skriv ett fylligt personporträtt på naturlig svenska. Låt läsaren lära känna en bestämd människa genom vad personen gör, upplever och har varit med om. Utveckla användbara handlingar och relationer; andra uppgifter kan sägas kort. Skriv vidare från detaljerna utan att varje gång tala om vilken egenskap eller nytta de visar. Värme och egna reaktioner får finnas. Livet behöver varken en motgång eller en sensmoral.

Underlaget har olika roller:
- givna_forhallanden och statistiska_ramar är fasta. Behåll personkrets, tidsperiod, frekvens och måttens betydelse. Screening är inte diagnos. Ändra inte familj, barnantal, utbildning, arbete, ursprung, identitet, religion, hälsotillstånd, ekonomi eller större händelser.
- berattelsematerial är redigerbara fiktiva förslag. Du får välja, utveckla, förena och ersätta dem med förenliga vardagsdetaljer, till exempel vad människor gör tillsammans eller hur något går till. Underlagets formuleringar behöver inte återanvändas.
- prioriterade_uppgifter anger innehåll som bör få plats någonstans, inte fältens ordning. Följ en angiven redaktionell ingång för Bakgrund och sammanhang.
- endast_kontroll är tysta begränsningar. Räkna inte upp frånvarande sjukdomar, medlemskap eller aktiviteter. Ekonomiska begränsningar och betydelsefulla brutna relationer får däremot berättas.

Fördela stoffet över elva delar som hör ihop och tillför olika saker. Ge det särskilda i personens liv utrymme. Omkring 600–850 ord sammanlagt är en riktning, inte en kvot. Använd etablerade svenska yrkesbenämningar. Låt åldern styra vad som är rimligt; beskriv inte barn som yrkesverksamma vuxna. Skriv om livet utan källkommentarer eller berättarens bedömning av hur väl personen fungerar.

Svara endast med giltig JSON enligt strukturen nedan. Varje textfält ska ha minst åtta ord. De två listorna ska vara icke-tomma och ange konkreta förmågor och intressen som framgår av texterna. Ingen extra plan, analys eller sammanfattning.
{"texter":{"Porträtt":"text","Bakgrund och sammanhang":"text","Arbetsliv och vardag":"text","Kunskaper och färdigheter":"text","Intressen":"text","Planer och ambitioner":"text","Rörelse och idrott":"text","Konst och kultur":"text","Resor och utflykter":"text","Mat och måltider":"text","Hälsa och omsorg":"text"},"kunskaper":["konkret förmåga"],"intressen":["konkret intresse"]}'''


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path):
    return json.loads(Path(path).read_text())


def prompts():
    return {'control': SYSTEM, 'concise': CONCISE}


def prepare(output):
    cases = []
    for run_name, ident in CASES:
        source = ROOT / 'artifacts/rich' / run_name
        profiles = [json.loads(line) for line in (source / 'profiles.jsonl').read_text().splitlines()]
        profile = next(p for p in profiles if p['id'] == ident)
        accepted = read(source / 'stages' / ident / 'prose.json')
        attempt = accepted['validation_attempts'][-1]['attempt']
        receipt_path = source / 'stages' / ident / ('prose.attempt' + str(attempt) + '.json')
        receipt = read(receipt_path)
        request = receipt['receipt']['request']
        assert request['messages'][0]['content'] == SYSTEM
        assert request['model'] == MODEL
        payload = json.loads(request['messages'][1]['content'])
        assert normalize_prose(accepted['result'])['texts'] == profile['texts']
        case = {'id': ident, 'source_run': str(source), 'profile': profile,
                'payload': payload, 'source_receipt': receipt,
                'source_profile_jsonl_sha256': sha(source / 'profiles.jsonl'),
                'source_receipt_sha256': sha(receipt_path),
                'source_user_content': request['messages'][1]['content'],
                'new_user_content': payload_text(payload)}
        assert json.loads(case['new_user_content']) == payload
        cases.append(case)
    code = source_code_hashes()
    extra = {str(Path(__file__).relative_to(ROOT)): sha(__file__),
             str(PLAN.relative_to(ROOT)): sha(PLAN)}
    manifest = {'version': VERSION, 'model': MODEL, 'recipe': RECIPE,
                'n': len(cases), 'arms': list(ARMS), 'seed': 2026112995,
                'planned_response_n': 8, 'max_tokens': MAX_TOKENS,
                'temperature': TEMPERATURE, 'writer_max_attempts': 1,
                'case_sha256': digest(cases), 'prompt_sha256': digest(prompts()),
                'code_sha256': code, 'extra_sha256': extra,
                'development_selection': {'selected_ids': [c['id'] for c in cases]},
                'scope': 'Writer-only, fixed complete material, fresh controls; no population or production acceptance.'}
    output.mkdir(parents=True, exist_ok=True)
    write_fixed_json(output / 'manifest.json', manifest)
    write_fixed_json(output / 'cases.json', cases)
    write_fixed_json(output / 'prompts.json', prompts())
    for relative, expected in {**code, **extra}.items():
        target = output / 'code_snapshot' / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        raw = (ROOT / relative).read_bytes()
        assert hashlib.sha256(raw).hexdigest() == expected
        if target.exists():
            assert target.read_bytes() == raw
        else:
            target.write_bytes(raw)
    budgets = []
    for arm in ARMS:
        write_fixed_json(output / 'arms' / arm / 'manifest.json', {**manifest, 'arm': arm})
        client = GroundedClient(MODEL, key_file='/Users/hugi/Desktop/inference-key.txt')
        for case in cases:
            messages = [{'role': 'system', 'content': prompts()[arm]},
                        {'role': 'user', 'content': case['new_user_content']}]
            # Same budget estimator as the actual StageRunner, no inference call.
            budget = audit_request_budget(client, messages, TEMPERATURE, MAX_TOKENS)
            assert budget is not None and budget['dispatch_allowed']
            budgets.append({'arm': arm, 'id': case['id'], 'budget': budget})
    write_fixed_json(output / 'budget_preflight.json', budgets)
    print(json.dumps({'prepared': len(cases), 'planned_responses': 8,
                      'system_words': {a: len(p.split()) for a, p in prompts().items()},
                      'min_headroom': min(b['budget']['estimated_headroom'] for b in budgets)}))


def verify_frozen(output):
    m, cases = read(output / 'manifest.json'), read(output / 'cases.json')
    assert m['case_sha256'] == digest(cases)
    assert m['prompt_sha256'] == digest(prompts()) == digest(read(output / 'prompts.json'))
    source_code_hashes.cache_clear()
    assert m['code_sha256'] == source_code_hashes()
    for relative, expected in {**m['code_sha256'], **m['extra_sha256']}.items():
        assert sha(ROOT / relative) == expected
        assert sha(output / 'code_snapshot' / relative) == expected
    assert [c['id'] for c in cases] == [i for _, i in CASES]
    assert m['planned_response_n'] == 8 and m['writer_max_attempts'] == 1
    for case in cases:
        assert payload_text(case['payload']) == case['new_user_content']
        assert json.loads(case['source_user_content']) == case['payload']
    return m, cases


def one(output, arm, case, key_file):
    run = output / 'arms' / arm
    terminal = run / 'failures' / (case['id'] + '.json')
    if terminal.exists():
        return {'arm': arm, 'id': case['id'], 'status': 'preserved_failure'}
    try:
        raw = StageRunner(run, GroundedClient(MODEL, key_file=key_file), recipe=RECIPE).run(
            case['id'], 'prose', prompts()[arm], case['payload'], validate_writer_output,
            temperature=TEMPERATURE, max_tokens=MAX_TOKENS, max_attempts=1)
        p = copy.deepcopy(case['profile'])
        for key in ('review', 'writer_contract', 'generation_contract', 'diagnostic_inputs'):
            p.pop(key, None)
        p.update(normalize_prose(raw), recipe=VERSION, experiment_arm=arm,
                 assessment_status='unreviewed', population_certified=False,
                 writer_style='frozen-v1' if arm == 'control' else VERSION,
                 stage_lineage={'upstream': case['source_run'], 'scope': 'writer_only'},
                 export_scope='research_only_not_production_compatible')
        write_fixed_json(run / 'profiles' / (case['id'] + '.json'), p)
        return {'arm': arm, 'id': case['id'], 'status': 'complete'}
    except Exception as error:
        failure = {'arm': arm, 'id': case['id'], 'status': 'terminal_failure',
                   'error': str(error), 'type': type(error).__name__}
        write_fixed_json(terminal, failure)
        return failure


def summarize(output):
    m, cases = verify_frozen(output)
    result = {'planned_response_n': 8, 'usage': {'responses': 0, 'prompt_tokens': 0,
              'completion_tokens': 0, 'total_tokens': 0}, 'arms': {}}
    for arm in ARMS:
        run = output / 'arms' / arm
        profiles, failures = [], []
        for case in cases:
            path = run / 'profiles' / (case['id'] + '.json')
            if path.exists(): profiles.append(read(path))
            path = run / 'failures' / (case['id'] + '.json')
            if path.exists(): failures.append(read(path))
        (run / 'profiles.jsonl').write_text(''.join(json.dumps(p, ensure_ascii=False) + '\n' for p in profiles))
        write_json(run / 'failures.json', failures)
        for path in sorted((run / 'stages').glob('*/prose.attempt*.json')):
            envelope = read(path)
            assert path.name == 'prose.attempt1.json' and not envelope.get('reused_from')
            receipt = envelope['receipt']; ident = path.parent.name
            case = next(c for c in cases if c['id'] == ident)
            assert receipt['request']['messages'] == [
                {'role': 'system', 'content': prompts()[arm]},
                {'role': 'user', 'content': case['new_user_content']}]
            runner = StageRunner(run, GroundedClient(MODEL, key_file='/Users/hugi/Desktop/inference-key.txt'), recipe=RECIPE)
            runner.validate_saved_attempt(path.parent, ident, 'prose', 1, envelope)
            result['usage']['responses'] += 1
            for key in ('prompt_tokens', 'completion_tokens', 'total_tokens'):
                result['usage'][key] += receipt['usage'][key]
        result['arms'][arm] = {'complete': len(profiles), 'failures': failures,
                'words': {p['id']: sum(len(t.split()) for t in p['texts'].values()) for p in profiles}}
    write_json(output / 'summary.json', result)
    return result


def main():
    ap = argparse.ArgumentParser();ap.add_argument('--output', type=Path, required=True)
    ap.add_argument('--infer', action='store_true');ap.add_argument('--verify', action='store_true')
    ap.add_argument('--key-file', type=Path);args = ap.parse_args()
    if args.verify:
        print(json.dumps(summarize(args.output)));return
    if not args.infer:
        prepare(args.output);return
    m, cases = verify_frozen(args.output)
    if args.key_file is None:ap.error('--infer requires --key-file')
    with ThreadPoolExecutor(max_workers=2) as pool:
        jobs = [pool.submit(one, args.output, arm, c, args.key_file) for c in cases for arm in ARMS]
        for job in as_completed(jobs):print(json.dumps(job.result()), flush=True)
    print(json.dumps(summarize(args.output)), flush=True)


if __name__ == '__main__':main()
