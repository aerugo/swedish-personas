"""Opt-in budget selection between existing full and canonical writer inputs.

Never changes source rows, drafts, selection decisions or completion allowance.
The ordinary StageRunner gate still blocks a canonical request that cannot fit.
"""
import copy
import hashlib
import json

from rich_request_budget import audit_request_budget
from rich_request_representation import payload_text
from rich_writer_brief import VERSION as CANONICAL_VERSION, build_brief

VERSION = "budget-canonical-writer-0.1"


def digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True,
                                    separators=(",", ":")).encode()).hexdigest()


def choose(client, system, full_payload, *, temperature, max_tokens):
    def budget(payload):
        messages = [{"role": "system", "content": system},
                    {"role": "user", "content": payload_text(payload)}]
        return audit_request_budget(client, messages, temperature, max_tokens)

    full_budget = budget(full_payload)
    use_canonical = full_budget is not None and full_budget["dispatch_allowed"] is False
    selected = build_brief(full_payload) if use_canonical else copy.deepcopy(full_payload)
    canonical_budget = budget(selected) if use_canonical else None
    receipt = {"version": VERSION, "canonical_version": CANONICAL_VERSION,
               "selected": "canonical" if use_canonical else "full",
               "reason": ("full_request_exceeds_budget" if use_canonical else
                          "full_request_fits" if full_budget is not None else "unconfigured_budget_use_full"),
               "full_payload_sha256": digest(full_payload), "selected_payload_sha256": digest(selected),
               "full_budget": full_budget, "canonical_budget": canonical_budget,
               "output_allowance_unchanged": max_tokens,
               "policy": "Choose canonical only on a configured full-budget refusal; final StageRunner budget still applies"}
    return selected, receipt
