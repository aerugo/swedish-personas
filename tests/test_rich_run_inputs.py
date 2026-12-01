"""Frozen context assets cannot drift between preparation, inference and export."""
import copy
import hashlib
import tempfile
import unittest
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from rich_run_inputs import request_policy, freeze_request_inputs, freeze_hashes, validate_request_inputs, validate_source_inputs
from rich_request_budget import MODEL


class RunInputTests(unittest.TestCase):
    def test_recipe_selects_current_or_historical_representation(self):
        current = request_policy("offline-test")
        legacy = copy.deepcopy(current)
        legacy["version"] = "rich-request-policy-0.1"
        del legacy["json_representation"]
        for recipe, policy in (("0.16", legacy), ("0.17", current), ("0.18", current), ("0.19", current), ("0.20", current), ("0.21", current), ("0.22", current), ("0.23", current), ("0.24", current), ("0.25", current), ("0.26", current), ("0.27", current), ("0.28", current), ("0.29", current)):
            manifest = {"recipe": "rich-swedish-development-" + recipe,
                        "model": "offline-test", "request_policy": policy}
            validate_request_inputs("unused", manifest)
            manifest["request_policy"] = current if recipe == "0.16" else legacy
            with self.assertRaisesRegex(ValueError, "declared recipe"):
                validate_request_inputs("unused", manifest)
        for value in (None, "unknown-representation"):
            invalid = copy.deepcopy(current)
            invalid["json_representation"] = value
            with self.assertRaisesRegex(ValueError, "JSON request representation"):
                validate_request_inputs("unused", {"model": "offline-test", "request_policy": invalid})
        legacy["json_representation"] = current["json_representation"]
        with self.assertRaisesRegex(ValueError, "Historical request policy"):
            validate_request_inputs("unused", {"model": "offline-test", "request_policy": legacy})

    def test_exact_assets_and_tamper_rejection(self):
        policy = request_policy(MODEL)
        manifest = {"model": MODEL, "request_policy": policy,
                    "source_code_hashes": policy["context_gate"]["source_hashes"]}
        with tempfile.TemporaryDirectory() as tmp:
            freeze_request_inputs(tmp, policy)
            validate_request_inputs(tmp, manifest)
            freeze_request_inputs(tmp, policy)
            target = Path(tmp) / "request_budget_inputs/research/rich_personas/methods/tokenizer/gemma4/chat_template.jinja"
            target.write_text("changed")
            with self.assertRaisesRegex(ValueError, "hash mismatch"):
                validate_request_inputs(tmp, manifest)
            with self.assertRaisesRegex(ValueError, "Frozen source changed"):
                freeze_request_inputs(tmp, policy)

    def test_configured_model_cannot_omit_gate(self):
        manifest = {"model": MODEL, "request_policy": request_policy("offline-test")}
        with self.assertRaisesRegex(ValueError, "lacks its configured"):
            validate_request_inputs("unused", manifest)

    def test_unconfigured_model_does_not_claim_gemma_limit(self):
        policy = request_policy("offline-test")
        self.assertIsNone(policy["context_gate"])
        validate_request_inputs("unused", {"model": "offline-test", "request_policy": policy})

    def test_source_escape_and_replaced_input_are_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "source"
            root.mkdir()
            (root / "x").write_bytes(b"original")
            expected = hashlib.sha256(b"original").hexdigest()
            with self.assertRaisesRegex(ValueError, "escapes"):
                freeze_hashes(root, Path(tmp) / "output", {"../x": expected})
            (root / "x").write_bytes(b"changed")
            with self.assertRaisesRegex(ValueError, "Source changed"):
                freeze_hashes(root, Path(tmp) / "output", {"x": expected})

    def test_registry_sources_must_be_frozen_and_match(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "x").write_bytes(b"evidence")
            hashes = {"x": hashlib.sha256(b"evidence").hexdigest()}
            freeze_hashes(root, root / "run/source_inputs", hashes)
            manifest, registry = {"source_input_hashes": hashes}, {"input_hashes": hashes}
            validate_source_inputs(root / "run", manifest, registry)
            with self.assertRaisesRegex(ValueError, "inventory"):
                validate_source_inputs(root / "run", {"source_input_hashes": {}}, registry)
            (root / "run/source_inputs/x").write_bytes(b"changed")
            with self.assertRaisesRegex(ValueError, "hash mismatch"):
                validate_source_inputs(root / "run", manifest, registry)


if __name__ == "__main__":
    unittest.main()
