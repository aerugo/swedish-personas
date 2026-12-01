"""Offline Gemma text-chat budget estimate, calibrated against saved API receipts.

Provider usage remains authoritative. This is not a server tokenizer guarantee.
Uses the official pinned tokenizer/template; the observed one-token server offset
is recorded separately and a 64-token safety reserve is required before dispatch.
"""
import hashlib
import json
from functools import lru_cache
from pathlib import Path

from jinja2.sandbox import ImmutableSandboxedEnvironment
from tokenizers import Tokenizer

ROOT = Path(__file__).resolve().parents[3]
ASSETS = Path(__file__).parent / 'tokenizer/gemma4'
METHOD = 'official-gemma4-text-template-plus-calibrated-offset-1.0'
PROVIDER_OFFSET = 1
SAFETY_RESERVE = 64
CONTEXT_LIMIT = 32768


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


@lru_cache(maxsize=1)
def tokenizer_and_template():
    config = json.loads((ASSETS / 'tokenizer_config.json').read_text())
    environment = ImmutableSandboxedEnvironment(trim_blocks=True, lstrip_blocks=True)
    template = environment.from_string((ASSETS / 'chat_template.jinja').read_text())
    return Tokenizer.from_file(str(ASSETS / 'tokenizer.json')), template, config


def count_messages(messages):
    if not messages or any(m.get('role') not in ('system', 'user') or
                           not isinstance(m.get('content'), str) for m in messages):
        raise ValueError('Calibrated only for system/user text chat, without tools')
    tokenizer, template, config = tokenizer_and_template()
    rendered = template.render(messages=messages, tools=None,
                               add_generation_prompt=True, **config)
    return len(tokenizer.encode(rendered, add_special_tokens=False).ids)


def estimate_budget(messages, max_tokens=8192, context_limit=CONTEXT_LIMIT):
    local = count_messages(messages)
    estimate = local + PROVIDER_OFFSET
    headroom = context_limit - max_tokens - estimate
    return {'method': METHOD, 'local_template_tokens': local,
            'calibrated_provider_offset': PROVIDER_OFFSET,
            'estimated_prompt_tokens': estimate, 'max_tokens': max_tokens,
            'context_limit': context_limit, 'estimated_headroom': headroom,
            'safety_reserve': SAFETY_RESERVE,
            'dispatch_allowed': headroom >= SAFETY_RESERVE,
            'provider_exact': False}


def asset_hashes():
    return {str(p.relative_to(ROOT)): sha(p) for p in sorted(ASSETS.iterdir())
            if p.is_file()} | {str(Path(__file__).relative_to(ROOT)): sha(__file__)}


def calibrate():
    paths = list((ROOT / 'artifacts/rich/gemma_notes_work_v1_replay8/stages').glob('*/*.attempt1.json'))
    paths += list((ROOT / 'artifacts/rich/gemma_portrait_composition_v1_probe3/arms').glob('*/stages/*/prose.attempt1.json'))
    rows = []
    for path in sorted(paths):
        if path.name not in ('life.attempt1.json', 'prose.attempt1.json'):
            continue
        receipt = json.loads(path.read_text())['receipt']
        actual = receipt['usage']['prompt_tokens']
        local = count_messages(receipt['request']['messages'])
        rows.append({'path': str(path.relative_to(ROOT)), 'sha256': sha(path),
                     'local_tokens': local, 'provider_prompt_tokens': actual,
                     'observed_offset': actual-local})
    assert len(rows) == 28 and all(r['observed_offset'] == PROVIDER_OFFSET for r in rows)
    return {'method': METHOD, 'calibration_n': len(rows), 'provider_offset': PROVIDER_OFFSET,
            'scope': 'Sixteen archived life/writer requests plus twelve composition requests. Exact agreement with offset on these receipts does not guarantee future provider behavior.',
            'safety_reserve': SAFETY_RESERVE, 'receipts': rows,
            'tokenizer_revision': json.loads((ASSETS / 'receipt.json').read_text()),
            'asset_sha256': {k: v for k, v in asset_hashes().items() if not k.endswith('calibration.json')}}


if __name__ == '__main__':
    result = calibrate()
    (ASSETS / 'calibration.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps({'calibration_n': result['calibration_n'],
                      'observed_provider_offset': PROVIDER_OFFSET, 'inference_calls': 0}))
