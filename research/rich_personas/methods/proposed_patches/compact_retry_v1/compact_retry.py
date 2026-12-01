"""Research-only whitespace representation for a future formatting retry.

No production import, file write, inference or budget bypass. Original receipts
remain immutable; callers must archive this representation separately.
"""
import copy
from decimal import Decimal
import hashlib
import json
import re

VERSION = "json-whitespace-only-retry-0.1"
JSON_WHITESPACE = " \t\r\n"
_FENCE = re.compile(
    r"\A(?P<prefix>[ \t\r\n]*```(?:json)?[ \t]*\r?\n)"
    r"(?P<body>.*?)(?P<suffix>\r?\n[ \t]*```[ \t\r\n]*)\Z",
    re.IGNORECASE | re.DOTALL,
)


def _sha(text):
    return hashlib.sha256(text.encode("utf-8", errors="surrogatepass")).hexdigest()


def _unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON key")
        result[key] = value
    return result


def _invalid_constant(value):
    raise ValueError("Non-JSON numeric constant")


def _validate(body):
    # Decimal avoids binary-float rounding during validation. Parsed objects are
    # never serialized back into the request; every numeric lexeme stays intact.
    return json.loads(body, object_pairs_hook=_unique, parse_float=Decimal,
                      parse_constant=_invalid_constant)


def compact_assistant_text(text):
    """Return (text, provenance), unchanged on non-strict/ambiguous JSON.

    Optional complete multiline JSON fences are retained byte-for-byte. Duplicate
    keys (including escaped aliases), NaN/Infinity, trailing prose, incomplete
    documents and unrecognised wrappers all remain unchanged for the next model.
    """
    if not isinstance(text, str):
        raise TypeError("Assistant content must be text")
    match = _FENCE.fullmatch(text)
    prefix, body, suffix = (match.group("prefix", "body", "suffix")
                            if match else ("", text, ""))
    wrapper = "json_fence" if match else "plain_json"
    try:
        parsed = _validate(body)
    except (ValueError, TypeError, RecursionError):
        result, reason = text, "not_strict_unique_json"
        wrapper = None
    else:
        chars, in_string, escaped = [], False, False
        for char in body:
            if in_string:
                chars.append(char)
                if escaped:
                    escaped = False
                elif char == "\\":
                    escaped = True
                elif char == '"':
                    in_string = False
            elif char == '"':
                chars.append(char)
                in_string = True
            elif char not in JSON_WHITESPACE:
                chars.append(char)
        compact = "".join(chars)
        # Defensive revalidation; lexical preservation is stronger than equality
        # of these decoded objects (e.g. bool/int, signed zero or escape spelling).
        if _validate(compact) != parsed:
            raise AssertionError("Whitespace-only rewrite changed JSON values")
        result = prefix + compact + suffix
        reason = "only_json_whitespace_removed" if result != text else "already_compact"
    return result, {
        "version": VERSION, "changed": result != text, "reason": reason,
        "wrapper": wrapper, "input_text_sha256": _sha(text),
        "output_text_sha256": _sha(result),
        "removed_characters": len(text) - len(result),
        "nonwhitespace_json_tokens_preserved": True,
        "all_string_bytes_preserved": True,
        "raw_receipt_changed": False,
    }


def prepare_retry_request(request):
    """Prototype request-level adapter; only a final assistant/user pair changes.

    Initial system/user requests return an equal independent copy. All other
    turns and request settings stay exact, including the final validation error.
    This does not create retry feedback or discard earlier conversation turns.
    """
    if not isinstance(request, dict) or not isinstance(request.get("messages"), list):
        raise TypeError("A request with a messages list is required")
    messages = request["messages"]
    output = copy.deepcopy(request)
    metadata = {"version": VERSION, "changed": False,
                "reason": "no_final_assistant_feedback_pair", "assistant_index": None}
    if (len(messages) >= 3 and isinstance(messages[-2], dict)
            and isinstance(messages[-1], dict)
            and messages[-2].get("role") == "assistant"
            and messages[-1].get("role") == "user"):
        text, metadata = compact_assistant_text(messages[-2]["content"])
        output["messages"][-2]["content"] = text
        metadata["assistant_index"] = len(messages) - 2
    metadata.update({
        "original_request_sha256": _sha(json.dumps(request, ensure_ascii=False)),
        "represented_request_sha256": _sha(json.dumps(output, ensure_ascii=False)),
        "other_messages_unchanged": True, "request_settings_unchanged": True,
        "output_allowance_reduced": False, "message_or_value_dropped": False,
    })
    return output, metadata
