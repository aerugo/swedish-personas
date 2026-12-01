"""Versioned Swedish model response, mapped losslessly to the public v3 fields.

Raw stage results and inference receipts retain their Swedish keys. Normalization
only changes keys for the exported profile; it does not edit generated prose or
decide whether a portrait is factually sound, natural or population calibrated.
This module deliberately has no pipeline imports.
"""

VERSION = "swedish-writer-interface-1.0"
FIELD_MAP = {
    "Porträtt": "persona",
    "Bakgrund och sammanhang": "cultural_background",
    "Arbetsliv och vardag": "professional_persona",
    "Kunskaper och färdigheter": "skills_and_expertise",
    "Intressen": "hobbies_and_interests",
    "Planer och ambitioner": "career_goals_and_ambitions",
    "Rörelse och idrott": "sports_persona",
    "Konst och kultur": "arts_persona",
    "Resor och utflykter": "travel_persona",
    "Mat och måltider": "culinary_persona",
    "Hälsa och omsorg": "healthcare_persona",
}
FIELD_NAMES = tuple(FIELD_MAP)
LIST_MAP = {"kunskaper": "skills_and_expertise_list", "intressen": "hobbies_and_interests_list"}


def validate_writer_output(raw):
    """Return contract errors; this is a shape/substance check, not a critique."""
    if not isinstance(raw, dict):
        return ["Expected a Swedish writer JSON object"]
    errors = []
    if set(raw) != {"texter", *LIST_MAP}:
        errors.append("Expected exactly the top-level keys texter, kunskaper, intressen")
    texts = raw.get("texter")
    if not isinstance(texts, dict) or set(texts) != set(FIELD_MAP):
        errors.append("Expected exactly all eleven Swedish text labels in texter")
    if isinstance(texts, dict):
        for label in FIELD_MAP:
            if label in texts and (not isinstance(texts[label], str) or len(texts[label].split()) < 8):
                errors.append("Empty or skeletal field (at least eight words required): " + label)
    for key in LIST_MAP:
        value = raw.get(key)
        if not isinstance(value, list) or not value or not all(isinstance(x, str) and x.strip() for x in value):
            errors.append("Missing concrete list of nonempty strings: " + key)
    return errors


def normalize_prose(raw):
    """Validate then copy the Swedish response into the existing export schema."""
    errors = validate_writer_output(raw)
    if errors:
        raise ValueError("; ".join(errors))
    return {"texts": {field: raw["texter"][label] for label, field in FIELD_MAP.items()},
            **{field: list(raw[label]) for label, field in LIST_MAP.items()}}
