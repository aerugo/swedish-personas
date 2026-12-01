"""Offline tests, including the two archived blocked retry conversations."""
import copy
import hashlib
import json
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "src"))
from compact_retry import compact_assistant_text, prepare_retry_request, VERSION
from rich_request_budget import audit_request_budget

RUN = ROOT / "artifacts/rich/gemma_v1_broad48_checkpoint"
FAILED = ("16f2f2bac8ac5c102fc2e8586b593e26", "9f0b631d7ac580aa1345b6fd0b5a0ee0")
ACTUAL = []


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


class CompactRetryTest(unittest.TestCase):
    def test_nested_arrays_and_typed_values(self):
        original = ' { "b": true, "n": 1, "a": [ null, false, 0, 1.0, { "s": "1" } ] } '
        result, audit = compact_assistant_text(original)
        self.assertEqual(result, '{"b":true,"n":1,"a":[null,false,0,1.0,{"s":"1"}]}')
        decoded = json.loads(result)
        self.assertIs(type(decoded["b"]), bool)
        self.assertIs(type(decoded["n"]), int)
        self.assertIs(type(decoded["a"][3]), float)
        self.assertEqual(list(decoded), ["b", "n", "a"])
        self.assertTrue(audit["changed"])

    def test_numeric_lexemes_precision_and_negative_zero(self):
        original = '[ 90071992547409931234567890, -0, -0.0, 1e+003, 0.123456789012345678901234567890 ]'
        result, _ = compact_assistant_text(original)
        self.assertEqual(result, '[90071992547409931234567890,-0,-0.0,1e+003,0.123456789012345678901234567890]')

    def test_unicode_escape_and_quoted_whitespace_are_exact(self):
        original = r'{ "literal": "Å  ö 🐕", "escape": "\u00e5", "line": "a\nb\tc", "quoted": "say \"hej\"", "slash": "c:\\tmp" }'
        expected = r'{"literal":"Å  ö 🐕","escape":"\u00e5","line":"a\nb\tc","quoted":"say \"hej\"","slash":"c:\\tmp"}'
        self.assertEqual(compact_assistant_text(original)[0], expected)

    def test_fence_prefix_and_suffix_remain_exact(self):
        prefix, suffix = ' \r\n```JSON \r\n', '\r\n  ``` \r\n'
        result, audit = compact_assistant_text(prefix + '{\n "a" : 1\n}' + suffix)
        self.assertEqual(result, prefix + '{"a":1}' + suffix)
        self.assertEqual(audit["wrapper"], "json_fence")

    def test_top_level_arrays_and_scalars_valid(self):
        for original, expected in [(' [ 2, 1 ] ', '[2,1]'), (' true ', 'true'), (' " a " ', '" a "')]:
            with self.subTest(original=original):
                self.assertEqual(compact_assistant_text(original)[0], expected)

    def test_duplicates_nonfinite_and_malformed_fall_back_unchanged(self):
        cases = ['{"a":1,"a":2}', r'{"a":1,"\u0061":2}', '{"a":NaN}',
                 '[Infinity]', '[-Infinity]', '{"a": 1,}', '{"a":',
                 '{} trailing text', '```json\n{}\n```\ncomment', '```json {} ```',
                 '{"a":"literal\nnewline"}', '{\u00a0"a":1}', '']
        for original in cases:
            with self.subTest(original=repr(original)):
                result, audit = compact_assistant_text(original)
                self.assertEqual(result, original)
                self.assertEqual(audit["reason"], "not_strict_unique_json")
                self.assertFalse(audit["changed"])

    def test_idempotent(self):
        first, _ = compact_assistant_text('```json\n{ "a": [ 1, 2 ] }\n```')
        second, audit = compact_assistant_text(first)
        self.assertEqual(first, second)
        self.assertFalse(audit["changed"])

    def test_initial_request_identical_and_no_mutation(self):
        request = {"model": "x", "messages": [{"role": "system", "content": " system  "},
                    {"role": "user", "content": '{ "facts" : [ 1, 2 ] }'}],
                   "temperature": .7, "max_tokens": 8192, "stream": False}
        before = copy.deepcopy(request)
        result, audit = prepare_retry_request(request)
        self.assertEqual(result, before)
        self.assertEqual(request, before)
        self.assertIsNot(result, request)
        self.assertFalse(audit["changed"])
        self.assertEqual(audit["original_request_sha256"], audit["represented_request_sha256"])

    def test_only_latest_assistant_changes(self):
        messages = [{"role": "system", "content": ' system '},
                    {"role": "user", "content": ' facts '},
                    {"role": "assistant", "content": '{ "old" : 2 }'},
                    {"role": "user", "content": ' previous error '},
                    {"role": "assistant", "content": '{ "new" : 1 }'},
                    {"role": "user", "content": ' exact final feedback ' }]
        request = {"model": "x", "messages": messages, "max_tokens": 8192,
                   "temperature": .7, "chat_template_kwargs": {"enable_thinking": False}}
        original = copy.deepcopy(request)
        result, audit = prepare_retry_request(request)
        expected = copy.deepcopy(request)
        expected["messages"][-2]["content"] = '{"new":1}'
        self.assertEqual(result, expected)
        self.assertEqual(request, original)
        self.assertEqual(audit["assistant_index"], 4)

    def test_invalid_assistant_request_stays_identical(self):
        request = {"messages": [{"role": "system", "content": "s"},
                    {"role": "assistant", "content": '{"bad":'},
                    {"role": "user", "content": "fix"}], "max_tokens": 8192}
        result, audit = prepare_retry_request(request)
        self.assertEqual(result, request)
        self.assertEqual(audit["reason"], "not_strict_unique_json")

    def test_misuse_raises(self):
        with self.assertRaises(TypeError):
            compact_assistant_text(None)
        with self.assertRaises(TypeError):
            prepare_retry_request({})

    def test_two_real_blocked_responses_without_dispatch(self):
        from rich_pipeline import parse_json
        for person_id in FAILED:
            with self.subTest(person_id=person_id):
                folder = RUN / "stages" / person_id
                paths = [folder / name for name in ('life.attempt1.json', 'life.budget1.json',
                         'life.budget2.json', 'life.failure2.json')]
                before = {str(path.relative_to(ROOT)): sha(path) for path in paths}
                receipt = json.loads(paths[0].read_text())["receipt"]
                blocked = json.loads(paths[2].read_text())
                request = blocked["request"]
                self.assertEqual(request["messages"][2]["content"], receipt["text"])
                result, representation = prepare_retry_request(request)
                self.assertTrue(representation["changed"])
                self.assertEqual(parse_json(result["messages"][2]["content"]), parse_json(receipt["text"]))
                self.assertEqual(result["messages"][:2], request["messages"][:2])
                self.assertEqual(result["messages"][3:], request["messages"][3:])
                self.assertEqual({k:v for k,v in result.items() if k != 'messages'},
                                 {k:v for k,v in request.items() if k != 'messages'})
                client = SimpleNamespace(model=request["model"], url=receipt["endpoint"],
                                         enable_thinking=None, reasoning_effort=None)
                old = audit_request_budget(client, request["messages"], request["temperature"], request["max_tokens"])
                new = audit_request_budget(client, result["messages"], result["temperature"], result["max_tokens"])
                self.assertEqual(old["estimated_prompt_tokens"], blocked["budget"]["estimated_prompt_tokens"])
                self.assertFalse(old["dispatch_allowed"])
                self.assertTrue(new["dispatch_allowed"])
                self.assertEqual(new["max_tokens"], 8192)
                self.assertEqual(new["safety_reserve"], 64)
                self.assertEqual(prepare_retry_request(receipt["request"])[0], receipt["request"])
                self.assertEqual(before, {str(path.relative_to(ROOT)): sha(path) for path in paths})
                ACTUAL.append({"person_id": person_id, "source_hashes": before,
                    "representation": representation,
                    "original_estimated_prompt_tokens": old["estimated_prompt_tokens"],
                    "compact_estimated_prompt_tokens": new["estimated_prompt_tokens"],
                    "estimated_prompt_token_saving": old["estimated_prompt_tokens"] - new["estimated_prompt_tokens"],
                    "original_estimated_headroom": old["estimated_headroom"],
                    "compact_estimated_headroom": new["estimated_headroom"],
                    "max_tokens": new["max_tokens"], "safety_reserve": new["safety_reserve"],
                    "offline_budget_would_allow_dispatch": new["dispatch_allowed"],
                    "dispatch_performed": False, "raw_artifacts_unchanged": True})


if __name__ == '__main__':
    outcome = unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(CompactRetryTest))
    if outcome.wasSuccessful():
        receipt = {"status": "offline_prototype_checks_passed", "version": VERSION,
            "tests_run": outcome.testsRun, "actual_blocked_conversations_checked": len(ACTUAL),
            "inference_requests": 0, "production_integration": False, "cases": ACTUAL,
            "code_hashes": {str(path.relative_to(ROOT)): sha(path) for path in
                [HERE/'compact_retry.py', Path(__file__), ROOT/'src/rich_pipeline.py', ROOT/'src/rich_request_budget.py']},
            "limits": ["Whitespace preservation does not guarantee identical model behaviour.",
                       "Offline retry template/provider offset is calibrated but not guaranteed.",
                       "No response has been corrected; original schema failures remain."]}
        (HERE/'offline_validation.json').write_text(json.dumps(receipt, ensure_ascii=False, indent=2)+'\n')
    sys.exit(0 if outcome.wasSuccessful() else 1)
