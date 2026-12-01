"""Offline representation checks; no model calls or receipt changes."""

import copy
import hashlib
import json
from pathlib import Path
import re
import sys
from types import SimpleNamespace
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from rich_request_representation import VERSION, assistant_text, payload_text

RUN = ROOT / "artifacts/rich/gemma_v1_broad48_checkpoint"
_STRINGS = re.compile(r'"(?:[^"\\]|\\.)*"', re.DOTALL)


class RequestRepresentationTests(unittest.TestCase):
    def test_payload_preserves_all_nested_values_order_and_source_text(self):
        payload = {"sist": {"negativ": False, "noll": 0, "okänt": None},
                   "stoff": ["  Å\tö\n🐕  ", {"z": 1.0, "a": "1"}],
                   "instruction": 'Skriv "hej". Behåll  två mellanslag.'}
        before = copy.deepcopy(payload)
        legacy = json.dumps(payload, ensure_ascii=False)
        compact = payload_text(payload)
        self.assertEqual(compact, json.dumps(payload, ensure_ascii=False,
                                            separators=(",", ":")))
        self.assertEqual(payload_text(payload, version=None), legacy)
        self.assertEqual(json.loads(compact), payload)
        self.assertEqual(list(json.loads(compact)), list(payload))
        self.assertEqual(list(json.loads(compact)["stoff"][1]), ["z", "a"])
        self.assertIs(type(json.loads(compact)["sist"]["negativ"]), bool)
        self.assertIs(type(json.loads(compact)["sist"]["noll"]), int)
        self.assertIs(type(json.loads(compact)["stoff"][1]["z"]), float)
        self.assertEqual(_STRINGS.findall(compact), _STRINGS.findall(legacy))
        self.assertEqual(payload, before)

    def test_assistant_preserves_original_string_lexemes_and_utf8_bytes(self):
        original = r'{ "literal": "Å  ö 🐕", "escape": "\u00e5", "line": "a\nb\tc", "quoted": "say \"hej\"", "slash": "c:\\tmp", "end": "\\" }'
        compact = assistant_text(original)
        self.assertEqual(compact, r'{"literal":"Å  ö 🐕","escape":"\u00e5","line":"a\nb\tc","quoted":"say \"hej\"","slash":"c:\\tmp","end":"\\"}')
        self.assertEqual([s.encode("utf-8") for s in _STRINGS.findall(compact)],
                         [s.encode("utf-8") for s in _STRINGS.findall(original)])

    def test_number_lexemes_key_order_and_typed_values_remain_exact(self):
        original = ' { "z": [ 90071992547409931234567890, -0, -0.0, 1e+003, 0.123456789012345678901234567890 ], "a": [ true, false, null, 0, "0" ] } '
        expected = '{"z":[90071992547409931234567890,-0,-0.0,1e+003,0.123456789012345678901234567890],"a":[true,false,null,0,"0"]}'
        self.assertEqual(assistant_text(original), expected)
        self.assertEqual(list(json.loads(expected)), ["z", "a"])
        self.assertIs(type(json.loads(expected)["a"][0]), bool)
        self.assertIs(type(json.loads(expected)["a"][3]), int)

    def test_fence_prefix_suffix_are_exact_and_idempotent(self):
        for tag in ("", "json", "JSON"):
            prefix, suffix = f' \r\n```{tag} \r\n', '\r\n  ``` \r\n'
            with self.subTest(tag=tag):
                original = prefix + '{\n "a" : [ 1, 2 ]\n}' + suffix
                expected = prefix + '{"a":[1,2]}' + suffix
                self.assertEqual(assistant_text(original), expected)
                self.assertEqual(assistant_text(expected), expected)

    def test_top_level_arrays_and_scalars_are_valid(self):
        for original, expected in [(' [ 2, 1 ] ', '[2,1]'), (' true ', 'true'),
                                   (' " a " ', '" a "'), (' null ', 'null')]:
            with self.subTest(original=original):
                self.assertEqual(assistant_text(original), expected)

    def test_duplicate_keys_including_nested_and_escaped_aliases_fall_back(self):
        for original in (' {"a":1,"a":2} ', r'{ "a": 1, "\u0061": 2 }',
                         '{ "list": [{"x": 0, "x": false}] }',
                         r'{ "𝄞": 1, "\ud834\udd1e": 2 }'):
            with self.subTest(original=original):
                self.assertEqual(assistant_text(original), original)

    def test_nonfinite_trailing_incomplete_or_ambiguous_text_stays_raw(self):
        cases = ['{ "a": NaN }', '[ Infinity ]', '[-Infinity]', '{"a": 1,}',
                 '{"a":', '{} trailing text', '{} {}',
                 '```json\n{}\n```\ncomment', '```json {} ```',
                 '```javascript\n{ "a": 1 }\n```',
                 '{"a":"literal\nnewline"}', '{\u00a0"a":1}', '',
                 '<think>notes</think> { "a": 1 }',
                 ' [ 01 ] ', ' [ 1e ] ', ' [ +1 ] ']
        for original in cases:
            with self.subTest(original=repr(original)):
                self.assertEqual(assistant_text(original), original)

    def test_unsupported_depth_or_decimal_range_falls_back_without_repair(self):
        for original in ('[' * 2000 + ' 0 ' + ']' * 2000,
                         ' [ 1e999999999999999999999999999999 ] '):
            self.assertEqual(assistant_text(original), original)

    def test_legacy_assistant_is_always_original_and_unknown_version_rejected(self):
        for original in (' { "a" : 1 } ', '```json\n{ "x": [] }\n```', 'bad'):
            self.assertIs(assistant_text(original, version=None), original)
        for version in ('other', '', False, 0):
            with self.subTest(version=version):
                with self.assertRaises(ValueError):
                    payload_text({}, version=version)
                with self.assertRaises(ValueError):
                    assistant_text('{}', version=version)
        for invalid in (None, {}, b'{}'):
            with self.assertRaises(TypeError):
                assistant_text(invalid)
        self.assertEqual(VERSION, 'json-whitespace-only-0.1')

    @unittest.skipUnless((RUN / 'stages/9155bca38a801fbe2650717a65b0be49/prose.budget1.json').exists(),
                         'Archived over-budget requests not available')
    def test_actual_blocked_initial_and_retry_requests_fit_without_losing_content(self):
        from rich_request_budget import audit_request_budget
        from inference_client import NVIDIA_URL
        fixtures = [('9155bca38a801fbe2650717a65b0be49', 'prose.budget1.json'),
                    ('9f0b631d7ac580aa1345b6fd0b5a0ee0', 'life.budget2.json'),
                    ('54cefb874bebf847beee3b9e998dbbe1', 'life.budget2.json')]
        for person, name in fixtures:
            with self.subTest(person=person):
                path = RUN / 'stages' / person / name
                before = path.read_bytes()
                saved = json.loads(before)
                original = saved['request']
                represented = copy.deepcopy(original)
                user = represented['messages'][1]
                payload = json.loads(user['content'])
                user['content'] = payload_text(payload)
                self.assertEqual(json.loads(user['content']), payload)
                self.assertEqual(_STRINGS.findall(user['content']),
                                 _STRINGS.findall(original['messages'][1]['content']))
                if len(represented['messages']) > 2:
                    represented['messages'][2]['content'] = assistant_text(
                        original['messages'][2]['content'])
                    self.assertEqual(represented['messages'][3:], original['messages'][3:])
                self.assertEqual(represented['messages'][0], original['messages'][0])
                self.assertEqual({k:v for k,v in represented.items() if k != 'messages'},
                                 {k:v for k,v in original.items() if k != 'messages'})
                if person == '54cefb874bebf847beee3b9e998dbbe1':
                    # Ali's duplicate event keys must remain visible to the retry.
                    self.assertEqual(represented['messages'][2]['content'],
                                     original['messages'][2]['content'])
                client = SimpleNamespace(model=original['model'], url=NVIDIA_URL,
                                         enable_thinking=None, reasoning_effort=None)
                check = audit_request_budget(client, represented['messages'],
                                             original['temperature'], original['max_tokens'])
                self.assertFalse(saved['budget']['dispatch_allowed'])
                self.assertTrue(check['dispatch_allowed'])
                self.assertEqual(check['max_tokens'], 8192)
                self.assertEqual(check['safety_reserve'], 64)
                self.assertEqual(hashlib.sha256(path.read_bytes()).digest(),
                                 hashlib.sha256(before).digest())


if __name__ == '__main__':
    unittest.main()
