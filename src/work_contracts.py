"""Work schemas and taxonomy lookup used by the current pre-life work stage.

Storage shapes remain stable; work generation lives in rich_work.py.
"""

COMPUTER = ("helt", "delvis", "nej")

SENIORITY = ("ny i yrket", "några års erfarenhet", "erfaren", "mycket erfaren", "arbetsledande")

TEXT = {"type": "string"}


def strings(low, high):
    return {"type": "array", "items": TEXT, "minItems": low, "maxItems": high}


def obj(props):
    return {"type": "object", "properties": props, "required": list(props), "additionalProperties": False}


def profile_schema(task_ids, titles):
    return obj({
        "job_title": TEXT, "workplace": TEXT, "seniority": {"type": "string", "enum": list(SENIORITY)},
        "tasks": {"type": "array", "minItems": 4, "maxItems": 7, "items": obj({
            "task_id": {"type": "string", "enum": task_ids}, "share_percent": {"type": "integer", "minimum": 5, "maximum": 70}, "detail": TEXT})},
        "tools": strings(2, 8),
    })


def group(taxonomy, code):
    """Official text for an occupation group. SCB splits manager groups by level (1211, 1212) where the
    taxonomy has one group (1210), and a few groups differ in the last digit."""
    for key in (code, code[:3] + "0"):
        if key in taxonomy:
            return taxonomy[key]
    near = sorted(k for k in taxonomy if k[:3] == code[:3])
    return taxonomy[near[0]] if near else {"label": "", "definition": "", "titles": [], "skills": []}
