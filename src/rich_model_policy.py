"""Explicit reasoning-model allowances, independent of desired prose length."""
KIMI_K31 = "nvidia/moonshotai/kimi-k3.1-pro"
VERSION = "kimi-k3.1-completion-1.1"


def model_policy(model):
    if model != KIMI_K31:
        return None
    return {"version": VERSION, "model": model, "reasoning_effort": "low",
            "short_stage_completion_floor": 8192,
            "life_and_prose_completion_floor": 16384,
            "life_and_prose_stages": ["life", "prose", "prose_repair"],
            "desired_text_length_changed": False,
            "reference": "https://build.nvidia.com/moonshotai/kimi-k3_1-pro/apireference"}


def stage_tokens(model, stage, requested):
    policy = model_policy(model)
    if policy is None:
        return requested
    key = "life_and_prose_completion_floor" if stage in policy["life_and_prose_stages"] else "short_stage_completion_floor"
    return max(requested, policy[key])


def client_options(model):
    return {"reasoning_effort": "low", "timeout": 600} if model == KIMI_K31 else {"timeout": 240}
