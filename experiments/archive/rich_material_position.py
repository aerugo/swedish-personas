"""Research-only input-position intervention for the Swedish v1 writer.

All content, internal order, priorities and measurement meanings stay intact.
The candidate moves one top-level member to the end of the writer's user JSON.
No production default, narrative selection or generated text is changed.
"""
import copy
import json

VERSION = "writer-material-position-0.1"
ARMS = ("control", "material_last")
MATERIAL = "berattelsematerial"


def reorder_payload(payload):
    if not isinstance(payload, dict) or not isinstance(payload.get(MATERIAL), list):
        raise ValueError("Expected the full Swedish writer payload with detail material")
    result = copy.deepcopy(payload)
    material = result.pop(MATERIAL)
    result[MATERIAL] = material
    # No pruning, lexical rewriting, selection changes or internal reordering.
    if result != payload:
        raise ValueError("Input positioning must preserve every supplied value")
    return result


def request_variant(request, arm):
    if arm not in ARMS:
        raise ValueError("Unsupported material-position arm")
    if not isinstance(request, dict) or len(request.get("messages", [])) != 2:
        raise ValueError("Expected the archived two-message writer request")
    if [m.get("role") for m in request["messages"]] != ["system", "user"]:
        raise ValueError("Expected system then user roles")
    result = copy.deepcopy(request)
    payload = json.loads(request["messages"][1]["content"])
    if not isinstance(payload, dict) or next(iter(payload), None) != MATERIAL:
        raise ValueError("Control must start with story material")
    if json.dumps(payload, ensure_ascii=False) != request["messages"][1]["content"]:
        raise ValueError("Control serialization must match candidate serialization exactly")
    if arm == "material_last":
        result["messages"][1]["content"] = json.dumps(reorder_payload(payload), ensure_ascii=False)
    return result
