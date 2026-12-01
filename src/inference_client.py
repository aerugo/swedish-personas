"""Auditable OpenAI-compatible transport; credentials never enter receipts."""
import hashlib
import json
import os
import re
import socket
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path

NVIDIA_URL = "https://inference-api.nvidia.com/v1"


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def read_key(path):
    raw = Path(path).read_text(encoding="utf-8").strip()
    token_pattern = r"[A-Za-z0-9\-._~+/]+=*"
    # A bare base64-like token can end in '=' or '=='. Recognize complete
    # tokens before considering a NAME=value assignment; never evaluate a file.
    if re.fullmatch(token_pattern, raw):
        return raw
    value = raw.split("=", 1)[1].strip() if re.match(r"^[A-Za-z_][A-Za-z_0-9]*=", raw) else raw
    if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
        value = value[1:-1]
    if not re.fullmatch(token_pattern, value):
        raise ValueError("Credential file must contain a token or one KEY=token assignment")
    return value


def credential_redactor(key):
    """Redact decoded strings and JSON-escaped echoes, including object keys.

    Parse successful JSON before redacting: replacing an escaped substring in
    serialized JSON can otherwise leave an invalid escape. Error bodies need
    not be JSON, so the same string matcher also handles them directly.
    """
    if not key:
        return lambda value: value
    parts = []
    for character in key:
        hex_code = f"{ord(character):04x}"
        hex_pattern = "".join(f"[{c.lower()}{c.upper()}]" if c.isalpha() else c for c in hex_code)
        alternatives = [re.escape(character), r"\\u" + hex_pattern]
        if character == "/":
            alternatives.append(r"\\/")
        parts.append("(?:" + "|".join(alternatives) + ")")
    pattern = re.compile("".join(parts))

    def redact(value):
        if isinstance(value, str):
            return pattern.sub("[REDACTED]", value)
        if isinstance(value, list):
            return [redact(item) for item in value]
        if isinstance(value, dict):
            return {redact(k): redact(v) for k, v in value.items()}
        return value

    return redact


def completion_failure(receipt):
    """Identify terminal generation outcomes without exposing model reasoning.

    A complete HTTP response is still a receipt when it contains no final text.
    Length-limited answers are not candidates for JSON-format repair, including
    the unusual case where the partial text happens to parse successfully.
    """
    response = receipt.get("response")
    choices = response.get("choices") if isinstance(response, dict) else None
    choice = choices[0] if isinstance(choices, list) and choices and isinstance(choices[0], dict) else {}
    if choice.get("finish_reason") == "length":
        return "output limit reached (finish_reason=length)"
    content = receipt.get("text")
    if not isinstance(content, str):
        return "inference response contains no final text"
    if not content.strip():
        return "inference response contains empty final text"
    return None


class GroundedClient:
    def __init__(self, model, url=NVIDIA_URL, key_file=None, timeout=180, reasoning_effort=None,
                 enable_thinking=None, max_transport_attempts=3, retry_policy="legacy"):
        if reasoning_effort not in (None, "none", "low", "high"):
            raise ValueError("reasoning_effort must be None, none, low or high")
        if enable_thinking is not None and type(enable_thinking) is not bool:
            raise ValueError("enable_thinking must be None or a bool")
        if type(max_transport_attempts) is not int or not 1 <= max_transport_attempts <= 3:
            raise ValueError("max_transport_attempts must be an integer from 1 to 3")
        if retry_policy not in {"legacy", "safe-rejections"}:
            raise ValueError("Unsupported transport retry policy")
        self.model = model
        self.reasoning_effort = reasoning_effort
        self.enable_thinking = enable_thinking
        self.url = url.rstrip("/")
        parsed = urllib.parse.urlsplit(self.url)
        local = parsed.hostname in {"127.0.0.1", "localhost", "::1"}
        if parsed.username or parsed.password or parsed.query or parsed.fragment:
            raise ValueError("Endpoint must not contain credentials, query or fragment")
        if self.url != NVIDIA_URL and not (local and parsed.scheme in {"http", "https"}):
            raise ValueError("Remote inference is restricted to the authorized NVIDIA endpoint")
        self.key_file = key_file or os.environ.get("PERSONAS_KEY_FILE")
        if not local and not self.key_file:
            raise ValueError("Set --key-file or PERSONAS_KEY_FILE for NVIDIA inference")
        self.timeout = timeout
        self.max_transport_attempts = max_transport_attempts
        self.retry_policy = retry_policy

    def transport_config(self):
        """Local HTTP policy, separate from model/provider request parameters."""
        config = {"max_attempts": self.max_transport_attempts, "timeout_seconds": self.timeout}
        if self.retry_policy != "legacy":
            config["retry_policy"] = self.retry_policy
        return config

    def chat(self, messages, *, temperature=0.7, max_tokens=5000):
        body = {"model": self.model, "messages": messages, "temperature": temperature,
                "max_tokens": max_tokens, "stream": False}
        if self.reasoning_effort is not None:
            body["reasoning_effort"] = self.reasoning_effort
        # Omit the template option by default, preserving historical requests.
        # Explicit false is meaningful and must not be treated as unspecified.
        if self.enable_thinking is not None:
            body["chat_template_kwargs"] = {"enable_thinking": self.enable_thinking}
        payload = json.dumps(body, ensure_ascii=False).encode("utf-8")
        key = read_key(self.key_file) if self.key_file else None
        redact = credential_redactor(key)
        headers = {"Content-Type": "application/json"}
        if key:
            headers["Authorization"] = "Bearer " + key
        started = time.time()
        errors = []
        for attempt in range(self.max_transport_attempts):
            if attempt and getattr(self, "stop_requested", lambda: False)():
                break
            delay = 2 ** (attempt + 1)
            request = urllib.request.Request(self.url + "/chat/completions", payload, headers)
            try:
                with urllib.request.build_opener(NoRedirect()).open(request, timeout=self.timeout) as response:
                    raw = response.read().decode("utf-8")
                # Archive every completed response before interpreting its final
                # content. Reasoning-only and malformed answers can still have
                # billable usage; never substitute reasoning for final text.
                receipt = {"text": None, "model": self.model, "endpoint": self.url,
                           "request": redact(body), "raw_response": redact(raw),
                           "response": None, "usage": {}, "transport_errors": errors,
                           "transport_config": self.transport_config(), "http_attempts": attempt + 1,
                           "request_sha256": hashlib.sha256(payload).hexdigest(),
                           "started_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(started)),
                           "elapsed_seconds": round(time.time() - started, 3)}
                try:
                    data = redact(json.loads(raw))
                except ValueError:
                    receipt["response_error"] = "Response body is not valid JSON"
                else:
                    receipt["response"] = data
                    if isinstance(data, dict):
                        receipt["usage"] = data.get("usage", {})
                        choices = data.get("choices")
                        if isinstance(choices, list) and choices and isinstance(choices[0], dict):
                            message = choices[0].get("message")
                            if isinstance(message, dict):
                                receipt["text"] = message.get("content")
                failure = completion_failure(receipt)
                if failure:
                    receipt["completion_failure"] = failure
                return receipt
            except urllib.error.HTTPError as error:
                detail = error.read().decode("utf-8", "replace")
                detail = redact(detail)
                errors.append({"status": error.code, "detail": detail[:500]})
                if self.retry_policy == "safe-rejections":
                    # Only explicit rate-limit rejection establishes that this
                    # request may be resent. Server errors and missing outcomes
                    # can have consumed generation; never silently duplicate them.
                    if error.code != 429:
                        break
                    header = error.headers.get("Retry-After") if error.headers else None
                    if header:
                        try:
                            wait = float(header)
                        except ValueError:
                            try:
                                date = parsedate_to_datetime(header)
                                if date.tzinfo is None:
                                    date = date.replace(tzinfo=timezone.utc)
                                wait = (date - datetime.now(timezone.utc)).total_seconds()
                            except (ValueError, TypeError, OverflowError):
                                wait = delay
                        # Do not retry sooner than the service asks. A long
                        # cooldown becomes a visible terminal rejection instead
                        # of an unbounded worker sleep.
                        if not 0 <= wait <= 60:
                            break
                        delay = max(delay, wait)
                if error.code not in {429, 500, 502, 503, 504}:
                    break
            except (TimeoutError, socket.timeout, urllib.error.URLError) as error:
                detail = str(error)
                detail = redact(detail)
                errors.append({"status": "transport", "detail": detail[:500]})
                if self.retry_policy == "safe-rejections":
                    break
            if attempt + 1 < self.max_transport_attempts:
                if getattr(self, "stop_requested", lambda: False)():
                    break
                time.sleep(delay)
        raise RuntimeError("Inference failed: " + json.dumps(errors, ensure_ascii=False))
