"""Offline context gate for the configured hosted Gemma text-chat route.

The provider's reported usage remains authoritative. No message or completion
allowance is changed. Other models/endpoints have no configured estimate here.
"""
import hashlib
import json
import math
from functools import lru_cache
from importlib.metadata import version as package_version
from pathlib import Path

from inference_client import NVIDIA_URL

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "research/rich_personas/methods/tokenizer/gemma4"
VERSION = "rich-request-budget-0.1"
MODEL = "nvidia/google/gemma-4-31b-it"
TOKENIZER_REVISION = "842da3794eaa0b77d5f08bae87a17459d91ff475"
CONTEXT_LIMIT = 32768
SAFETY_RESERVE = 64
PROVIDER_OFFSET = 1
PINNED_ASSETS = {
    "tokenizer.json": "cc8d3a0ce36466ccc1278bf987df5f71db1719b9ca6b4118264f45cb627bfe0f",
    "tokenizer_config.json": "9f4fec4b1dc6ecddf8f4a92e9caea5971c0e67d81309f3f9066a2bee8c362633",
    "chat_template.jinja": "ae53464bf3be25802b3a5b37def7fd89667067d7577049b3b2d74c4d8de4c6d4",
}


def _digest(value):
    # Match GroundedClient's actual insertion-ordered UTF-8 serialization.
    return hashlib.sha256(json.dumps(value, ensure_ascii=False).encode("utf-8")).hexdigest()


@lru_cache(maxsize=1)
def _assets():
    # Lazy imports keep unconfigured model routes usable without this tokenizer.
    from jinja2.sandbox import ImmutableSandboxedEnvironment
    from tokenizers import Tokenizer

    documents, hashes = {}, {}
    for name in (*PINNED_ASSETS, "receipt.json", "calibration.json"):
        path = ASSETS / name
        data = path.read_bytes()
        digest = hashlib.sha256(data).hexdigest()
        if name in PINNED_ASSETS and digest != PINNED_ASSETS[name]:
            raise ValueError("Pinned Gemma asset hash mismatch: " + name)
        hashes[str(path.relative_to(ROOT))] = digest
        documents[name] = data
    receipt = json.loads(documents["receipt.json"])
    if receipt.get("revision") != TOKENIZER_REVISION or any(
            receipt.get("files", {}).get(name, {}).get("sha256") != expected
            for name, expected in PINNED_ASSETS.items()):
        raise ValueError("Gemma asset receipt differs from the pinned revision")
    calibration = json.loads(documents["calibration.json"])
    if calibration.get("provider_offset") != PROVIDER_OFFSET:
        raise ValueError("Gemma calibration offset differs from configured offset")
    config = json.loads(documents["tokenizer_config.json"])
    environment = ImmutableSandboxedEnvironment(trim_blocks=True, lstrip_blocks=True)
    template = environment.from_string(documents["chat_template.jinja"].decode("utf-8"))
    # Load the exact bytes whose hash was checked, avoiding a second file read.
    tokenizer = Tokenizer.from_str(documents["tokenizer.json"].decode("utf-8"))
    runtime = {name: package_version(name) for name in ("tokenizers", "jinja2")}
    return tokenizer, template, config, hashes, runtime


def asset_hashes():
    """Hashes of loaded tokenizer assets plus this helper, for run manifests.

    Assets are loaded and validated once per process. Returned hashes describe
    those loaded bytes even if a caller later alters a file; restart to reload.
    """
    hashes = dict(_assets()[3])
    hashes[str(Path(__file__).relative_to(ROOT))] = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    return hashes


def budget_metadata():
    """JSON-safe estimator/source identity; no credentials or message content."""
    return {"version": VERSION, "model": MODEL, "endpoint": NVIDIA_URL,
            "tokenizer_revision": TOKENIZER_REVISION, "source_hashes": asset_hashes(),
            "runtime_versions": dict(_assets()[4]), "context_limit": CONTEXT_LIMIT,
            "safety_reserve": SAFETY_RESERVE, "calibrated_provider_offset": PROVIDER_OFFSET,
            "provider_exact": False,
            "limitation": "Pinned template count plus an observed one-token provider offset. Initial direct/thinking requests have matched saved provider receipts. Retry conversations use the same full template; their offset is not independently guaranteed. This is a conservative operational gate, not a service limit guarantee."}


def audit_request_budget(client, messages, temperature, max_tokens):
    """Return a budget, or None for an unconfigured model/endpoint.

    Ordinary oversize returns ``dispatch_allowed=False`` so a caller can archive
    the check before blocking dispatch. Malformed inputs or unavailable/pin-
    mismatched assets raise. Only role/content text chat is covered, including
    the full assistant and user turns in formatting-retry conversations.
    """
    if getattr(client, "model", None) != MODEL or getattr(client, "url", None) != NVIDIA_URL:
        return None
    if not isinstance(messages, list) or not messages:
        raise ValueError("Gemma budget requires a nonempty text-message list")
    for message in messages:
        if (not isinstance(message, dict) or set(message) != {"role", "content"}
                or message["role"] not in {"system", "user", "assistant"}
                or not isinstance(message["content"], str)):
            raise ValueError("Gemma budget supports only system/user/assistant role/content text messages")
    if type(max_tokens) is not int or max_tokens <= 0:
        raise ValueError("max_tokens must be a positive integer")
    if (isinstance(temperature, bool) or not isinstance(temperature, (int, float))
            or not math.isfinite(temperature) or temperature < 0):
        raise ValueError("temperature must be a finite nonnegative number")
    thinking = getattr(client, "enable_thinking", None)
    if thinking is not None and type(thinking) is not bool:
        raise ValueError("enable_thinking must be None or a bool")
    reasoning = getattr(client, "reasoning_effort", None)
    if reasoning not in (None, "none", "low", "high"):
        raise ValueError("Unsupported reasoning_effort")

    request = {"model": client.model, "messages": messages, "temperature": temperature,
               "max_tokens": max_tokens, "stream": False}
    if reasoning is not None:
        request["reasoning_effort"] = reasoning
    if thinking is not None:
        request["chat_template_kwargs"] = {"enable_thinking": thinking}
    tokenizer, template, config, _, _ = _assets()
    parameters = {**config, "messages": messages, "tools": None, "add_generation_prompt": True}
    if thinking is not None:
        parameters["enable_thinking"] = thinking
    rendered = template.render(**parameters)
    local = len(tokenizer.encode(rendered, add_special_tokens=False).ids)
    estimate = local + PROVIDER_OFFSET
    headroom = CONTEXT_LIMIT - max_tokens - estimate
    allowed = headroom >= SAFETY_RESERVE
    return {**budget_metadata(), "method": "pinned-gemma4-full-text-conversation-plus-offset-1",
            "request_sha256": _digest(request), "messages_sha256": _digest(messages),
            "message_count": len(messages), "roles": [m["role"] for m in messages],
            "requested_enable_thinking": thinking, "effective_template_enable_thinking": thinking is True,
            "reasoning_effort": reasoning, "temperature": temperature,
            "local_template_tokens": local, "estimated_prompt_tokens": estimate,
            "max_tokens": max_tokens, "estimated_headroom": headroom,
            "dispatch_allowed": allowed,
            "blocking_reason": None if allowed else "Full request and unchanged output allowance exceed the configured context budget with safety reserve",
            "messages_truncated": False, "output_allowance_reduced": False}
