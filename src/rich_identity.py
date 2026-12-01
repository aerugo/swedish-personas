"""Frozen-source verification for early joint names and family birthplaces."""
import hashlib
from pathlib import Path

KEY = "name_family_birthplaces"
MODE = "family-birthplaces"


def reconstruct(run, manifest, registry):
    declared = manifest.get("generation_contract", {}).get(KEY)
    if declared is None:
        if KEY in registry or manifest.get("name_model") == MODE:
            raise ValueError("Family birthplace sampling has no declared generation contract")
        return None
    from rich_name_birthplaces import FamilyBirthplaceSampler, VERSION
    if declared != VERSION or manifest.get("name_model") != MODE:
        raise ValueError("Unsupported family birthplace sampling contract")
    model = FamilyBirthplaceSampler(Path(run) / "source_inputs")
    if registry.get(KEY) != model.metadata():
        raise ValueError("Family birthplace registry differs from frozen source/code inputs")
    for relative, expected in {**model.input_hashes, **model.code_hashes}.items():
        if (registry.get("input_hashes", {}).get(relative) != expected or
                manifest.get("source_input_hashes", {}).get(relative) != expected):
            raise ValueError("Family birthplace source changed: " + relative)
    for relative, expected in model.code_hashes.items():
        if manifest.get("source_code_hashes", {}).get(relative) != expected:
            raise ValueError("Family birthplace code snapshot differs: " + relative)
        current = Path(__file__).resolve().parents[1] / relative
        if hashlib.sha256(current.read_bytes()).hexdigest() != expected:
            raise ValueError("Use the frozen implementation to verify this identity draw: " + relative)
    if any(registry.get("sources", {}).get(k) != v for k, v in model.sources.items()):
        raise ValueError("Family birthplace source metadata changed")
    return model


def validate_row(row, profile, model):
    receipt = row["base"].get("family_birthplace_receipt")
    if model is None:
        if receipt is not None:
            raise ValueError("Undeclared early family birthplace receipt")
        return
    if profile.get("base") != row["base"]:
        raise ValueError("Profile changed an early identity or demographic assignment")
    from grounded_population import PopulationSampler
    if not hasattr(model, "base_sampler"):
        model.base_sampler = PopulationSampler(model.root)
    expected = model.base_sampler.sample_one(row["seed"], row["index"], identity_sampler=model)
    if row["base"] != expected:
        raise ValueError("Early identity differs from exact source/seed reconstruction")
    selected = receipt["selected"]
    for assignments in (row["components"]["assignments"], profile.get("selected_components", [])):
        birth = [a for a in assignments if a["id"] == "foreign_birth_country"]
        if selected["background_code"] == "08":
            if (len(birth) != 1 or birth[0]["value"] != selected["person"]["code"] or
                    birth[0].get("editable") is not False):
                raise ValueError("Downstream birthplace changed or lost its early assignment lock")
        elif birth:
            raise ValueError("Swedish-born identity gained a foreign birthplace assignment")
