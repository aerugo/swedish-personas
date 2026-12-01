"""Stable dataset schemas shared by current and historical generators.

These contracts preserve released-v3 field ordering, Arrow integer widths, list
representations and nullability. They describe storage, not evidence strength.
Legacy generation and export modules re-export these names for existing callers.
"""

import pyarrow as pa

# Original structured table and its condition/seed companion tables.
SCHEMA = pa.schema([
    ("uuid", pa.string()),
    ("professional_persona", pa.string()),
    ("healthcare_persona", pa.string()),
    ("sports_persona", pa.string()),
    ("arts_persona", pa.string()),
    ("travel_persona", pa.string()),
    ("culinary_persona", pa.string()),
    ("persona", pa.string()),
    ("cultural_background", pa.string()),
    ("skills_and_expertise", pa.string()),
    ("skills_and_expertise_list", pa.string()),
    ("hobbies_and_interests", pa.string()),
    ("hobbies_and_interests_list", pa.string()),
    ("career_goals_and_ambitions", pa.string()),
    ("sex", pa.string()),
    ("age", pa.int64()),
    ("marital_status", pa.string()),
    ("household_type", pa.string()),
    ("education_level", pa.string()),
    ("occupation", pa.string()),
    ("occupation_code", pa.string()),
    ("industry", pa.string()),
    ("employment_status", pa.string()),
    ("country_of_birth", pa.string()),
    ("background", pa.string()),
    ("kommun", pa.string()),
    ("lan", pa.string()),
    ("country", pa.string()),
])

CONDITION_SCHEMA = pa.schema([("uuid", pa.string()), ("source", pa.string()), ("code", pa.string()), ("condition", pa.string())])

SEED_SCHEMA = pa.schema([
    ("uuid", pa.string()), ("first_name", pa.string()), ("last_name", pa.string()), ("name_heritage", pa.string()),
    ("parents_country_of_birth", pa.string()), ("birth_year", pa.int64()),
    ("openness", pa.int64()), ("conscientiousness", pa.int64()), ("extraversion", pa.int64()),
    ("agreeableness", pa.int64()), ("neuroticism", pa.int64()),
])

# Released-v3 combined export field groups; TEXT includes the two list fields.
STRUCTURED = ("sex", "age", "marital_status", "household_type", "education_level", "occupation", "occupation_code", "industry",
              "employment_status", "country_of_birth", "background", "kommun", "lan", "country")

SEED = ("name_heritage", "parents_country_of_birth", "birth_year", "openness", "conscientiousness", "extraversion", "agreeableness", "neuroticism")

TEXT = ("persona", "cultural_background", "professional_persona", "skills_and_expertise", "skills_and_expertise_list",
        "hobbies_and_interests", "hobbies_and_interests_list", "career_goals_and_ambitions", "sports_persona", "arts_persona",
        "travel_persona", "culinary_persona", "healthcare_persona")

INTS = {"age", "birth_year", "openness", "conscientiousness", "extraversion", "agreeableness", "neuroticism"}
