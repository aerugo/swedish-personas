"""Freeze and verify the operational assets used by recipe 0.16 onward."""
import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VERSION = "rich-request-policy-0.2"
LEGACY_VERSION = "rich-request-policy-0.1"


def request_policy(model):
    from rich_pipeline import StageRunner
    from rich_request_budget import MODEL, budget_metadata
    from rich_request_representation import VERSION as representation
    from rich_model_policy import model_policy
    policy = {"version": VERSION, "dispatch": StageRunner.REQUEST_GUARD_VERSION,
            "json_representation": representation,
            "context_gate": budget_metadata() if model == MODEL else None}
    if model_policy(model) is not None:
        policy["completion_policy"] = model_policy(model)
    return policy


def _safe_path(root, relative):
    path = (Path(root) / relative).resolve()
    if not path.is_relative_to(Path(root).resolve()):
        raise ValueError("Input path escapes its frozen root: " + relative)
    return path


def freeze_hashes(root, target, hashes):
    for relative, expected in hashes.items():
        data = _safe_path(root, relative).read_bytes()
        if hashlib.sha256(data).hexdigest() != expected:
            raise ValueError("Source changed while freezing: " + relative)
        destination = _safe_path(target, relative)
        if destination.exists() and destination.read_bytes() != data:
            raise ValueError("Frozen source changed: " + relative)
        destination.parent.mkdir(parents=True, exist_ok=True)
        if not destination.exists():
            destination.write_bytes(data)


def freeze_request_inputs(run, policy, root=ROOT):
    gate = policy.get("context_gate")
    if gate:
        freeze_hashes(root, Path(run) / "request_budget_inputs", gate["source_hashes"])


def validate_request_inputs(run, manifest):
    """Verify archived assets, without asking the current tokenizer to recount."""
    from rich_pipeline import StageRunner
    from rich_request_budget import MODEL, VERSION as BUDGET_VERSION, PINNED_ASSETS
    from rich_request_representation import VERSION as representation
    policy = manifest.get("request_policy")
    if (not isinstance(policy, dict) or policy.get("version") not in {VERSION, LEGACY_VERSION} or
            policy.get("dispatch") != StageRunner.REQUEST_GUARD_VERSION):
        raise ValueError("Missing or unsupported run request policy")
    expected_version = {"rich-swedish-development-0.16": LEGACY_VERSION,
                        "rich-swedish-development-0.17": VERSION,
                        "rich-swedish-development-0.18": VERSION,
                        "rich-swedish-development-0.19": VERSION,
                        "rich-swedish-development-0.20": VERSION,
                        "rich-swedish-development-0.21": VERSION,
                        "rich-swedish-development-0.22": VERSION,
                        "rich-swedish-development-0.23": VERSION,
                        "rich-swedish-development-0.24": VERSION,
                        "rich-swedish-development-0.25": VERSION,
                        "rich-swedish-development-0.26": VERSION,
                        "rich-swedish-development-0.27": VERSION,
                        "rich-swedish-development-0.28": VERSION,
                        "rich-swedish-development-0.29": VERSION,
                        "rich-swedish-development-0.30": VERSION}.get(manifest.get("recipe"))
    if expected_version is not None and policy["version"] != expected_version:
        raise ValueError("Request policy differs from the declared recipe")
    if policy["version"] == VERSION:
        if policy.get("json_representation") != representation:
            raise ValueError("Missing or unsupported JSON request representation")
    elif "json_representation" in policy:
        raise ValueError("Historical request policy cannot claim a JSON representation")
    from rich_model_policy import model_policy
    expected_completion = model_policy(manifest["model"])
    if policy.get("completion_policy") != expected_completion:
        raise ValueError("Missing or changed model completion policy")
    gate = policy.get("context_gate")
    if manifest["model"] == MODEL:
        if (not isinstance(gate, dict) or gate.get("version") != BUDGET_VERSION or
                gate.get("model") != MODEL):
            raise ValueError("Gemma run lacks its configured context gate")
    elif gate is not None:
        raise ValueError("Unconfigured model claims a Gemma context gate")
    if gate is None:
        return
    hashes = gate.get("source_hashes", {})
    prefix = "research/rich_personas/methods/tokenizer/gemma4/"
    if any(hashes.get(prefix + name) != expected for name, expected in PINNED_ASSETS.items()):
        raise ValueError("Run tokenizer differs from its pinned assets")
    helper = "src/rich_request_budget.py"
    if hashes.get(helper) != manifest.get("source_code_hashes", {}).get(helper):
        raise ValueError("Context gate code differs from the frozen source")
    for relative, expected in hashes.items():
        path = _safe_path(Path(run) / "request_budget_inputs", relative)
        if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
            raise ValueError("Frozen context asset hash mismatch: " + relative)


def validate_source_inputs(run, manifest, registry):
    hashes = manifest.get("source_input_hashes")
    if not isinstance(hashes, dict) or any(hashes.get(k) != v for k, v in registry.get("input_hashes", {}).items()):
        raise ValueError("Frozen source inventory differs from the sampled registry")
    for relative, expected in hashes.items():
        path = _safe_path(Path(run) / "source_inputs", relative)
        if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
            raise ValueError("Frozen source input hash mismatch: " + relative)
