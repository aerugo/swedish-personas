"""Versioned request text representation; no truncation or semantic rewriting.

New payloads use compact JSON separators. Saved assistant responses are compacted
lexically only when the entire response is strict, unique-key JSON, optionally
inside a complete multiline JSON fence. Raw receipts remain the caller's record.
"""

from decimal import Decimal, DecimalException
import json
import re

VERSION = "json-whitespace-only-0.1"
_JSON_WHITESPACE = " \t\r\n"
_FENCE = re.compile(
    r"\A(?P<prefix>[ \t\r\n]*```(?:json)?[ \t]*\r?\n)"
    r"(?P<body>.*?)(?P<suffix>\r?\n[ \t]*```[ \t\r\n]*)\Z",
    re.IGNORECASE | re.DOTALL,
)


def _check_version(version):
    if version is not None and version != VERSION:
        raise ValueError(f"Unsupported request representation: {version!r}")


def payload_text(payload, version=VERSION):
    """Serialize a JSON-compatible payload, retaining insertion order and text.

    None reproduces the legacy json.dumps call exactly. This changes separators,
    not the caller's payload, strings, field selection, or output allowance.
    """
    _check_version(version)
    if version is None:
        return json.dumps(payload, ensure_ascii=False)
    return json.dumps(payload, ensure_ascii=False, separators=(",", ":"))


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
    # Decimal avoids binary-float rounding. These parsed objects are never
    # serialized back: number lexemes and string escape spellings stay exact.
    return json.loads(body, object_pairs_hook=_unique, parse_float=Decimal,
                      parse_constant=_invalid_constant)


def assistant_text(text, version=VERSION):
    """Remove only JSON whitespace outside strings; otherwise return raw text.

    Complete multiline fence prefix/suffix bytes are preserved. Duplicate keys
    (including escaped aliases), nonfinite constants, trailing prose, incomplete
    JSON and unrecognised wrappers remain unchanged, without attempting repair.
    None returns the original text even when it could be compacted.
    """
    _check_version(version)
    if not isinstance(text, str):
        raise TypeError("Assistant content must be text")
    if version is None:
        return text
    match = _FENCE.fullmatch(text)
    prefix, body, suffix = (match.group("prefix", "body", "suffix")
                            if match else ("", text, ""))
    try:
        parsed = _validate(body)
    except (ValueError, TypeError, RecursionError, DecimalException):
        return text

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
        elif char not in _JSON_WHITESPACE:
            chars.append(char)
    compact = "".join(chars)
    try:
        unchanged = _validate(compact) == parsed
    except (ValueError, TypeError, RecursionError, DecimalException):
        return text
    if not unchanged:
        raise AssertionError("Whitespace-only representation changed JSON values")
    return prefix + compact + suffix
