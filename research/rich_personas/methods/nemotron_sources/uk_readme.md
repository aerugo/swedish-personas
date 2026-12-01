---
license: cc-by-4.0
task_categories:
- text-generation
language:
- en
tags:
- synthetic
- personas
- NVIDIA
- English
- datadesigner
size_categories:
- 1M<n<10M
dataset_info:
  features:
  - name: uuid
    dtype: string
  - name: professional_persona
    dtype: string
  - name: sports_persona
    dtype: string
  - name: arts_persona
    dtype: string
  - name: travel_persona
    dtype: string
  - name: culinary_persona
    dtype: string
  - name: persona
    dtype: string
  - name: cultural_background
    dtype: string
  - name: skills_and_expertise
    dtype: string
  - name: skills_and_expertise_list
    dtype: string
  - name: hobbies_and_interests
    dtype: string
  - name: hobbies_and_interests_list
    dtype: string
  - name: career_goals_and_ambitions
    dtype: string
  - name: sex
    dtype: string
  - name: age
    dtype: int64
  - name: marital_status
    dtype: string
  - name: household_type
    dtype: string
  - name: education_level
    dtype: string
  - name: occupation
    dtype: string
  - name: industry
    dtype: string
  - name: municipality
    dtype: string
  - name: region
    dtype: string
  - name: country
    dtype: string
  splits:
  - name: train
    num_bytes: 3494456836
    num_examples: 1000000
  download_size: 1490024354
  dataset_size: 3494456836
configs:
- config_name: default
  data_files:
  - split: train
    path: data/train-*
---

Nemotron-Personas-UK
=========================================================================
<center>
  <img src="images/nemotron_personas_uk_approach.png" alt="Nemotron-Personas-UK" width="400px">
  <p>
    <em>A compound AI approach to personas grounded in real-world distributions</em>
  </p>
</center>

# Dataset Overview

Nemotron-Personas-UK is an open-source (CC BY 4.0) dataset of synthetically-generated personas grounded in real-world demographic, geographic, and personality trait distributions in the United Kingdom, to capture the diversity and richness of the population. This dataset was built in collaboration with [Locai Labs](https://locailabs.com/), the sovereign AI computer company based in London. It's the first UK dataset of its kind aligned with statistics for names, sex, age, ethnicity, religion, marital status, household type, education, employment, occupation, industry, pay, health, language (including Welsh, Gaelic, Scots, Irish and Ulster-Scots), carer status and location. Not all of these are published as fields; see [What is NOT in the dataset](#what-is-not-in-the-dataset). The dataset covers all four nations. England and Wales are grounded in [Census 2021](https://www.ons.gov.uk/census) from the [Office for National Statistics (ONS)](https://www.ons.gov.uk/), Scotland in [Scotland's Census 2022](https://www.scotlandscensus.gov.uk/) from [National Records of Scotland (NRS)](https://www.nrscotland.gov.uk/), and Northern Ireland in [Census 2021](https://www.nisra.gov.uk/statistics/census) from the [Northern Ireland Statistics and Research Agency (NISRA)](https://www.nisra.gov.uk/). Each census has its own probabilistic graphical model (PGM), and the three are combined into one dataset.

Nemotron-Personas-UK supports UK model builders in developing [Sovereign AI](https://www.nvidia.com/en-us/lp/industries/global-public-sector/sovereign-ai-technical-overview/) systems that incorporate important region-specific demographics, language, and cultural context. The dataset improves diversity of synthetic data generation, mitigates data and model biases, and helps prevent [model collapse](https://medium.com/data-science/addressing-concerns-of-model-collapse-from-synthetic-data-in-ai-7cd380208d14) (degradation caused by uncurated training on another model's outputs) by reflecting the UK's real geographic and demographic distributions across England and Wales' 329 local authority districts, Scotland's 32 council areas, and Northern Ireland's 11 local government districts. In particular, the dataset is designed to be more representative of underlying demographic distributions along multiple axes, including regional diversity (e.g., major cities, rural areas, and the four nations), ethnicity, religious affiliation, household composition, education levels, and a wide array of occupations, as compared to past persona datasets. As an example, one can produce high-quality multi-turn chat conversation data with realistic names, ages, and backgrounds that reflect the authentic experience of people across the UK, bringing unique perspectives and regional nuances to that data.

Produced using [NeMo Data Designer](https://github.com/NVIDIA-NeMo/DataDesigner/), an enterprise-grade compound AI system for synthetic data generation, the dataset leverages a Probabilistic Graphical Model (PGM) for each census, along with the Apache-2.0-licensed [google/gemma-4-31B-it](https://huggingface.co/google/gemma-4-31B-it) model and an ever-expanding set of validators and evaluators built into Data Designer. The dataset was generated using 18 NVIDIA GPUs, hosted across a hybrid set-up of cloud and local compute, using Locai Labs' own AI computer, the [Locai 1](https://locailabs.com/locai-one). An extended version of Nemotron-Personas-UK will be available for use in NeMo Data Designer itself.

This dataset is ready for commercial or non-commercial uses.

## What is NOT in the dataset

Given the emphasis on personas, the dataset excludes other fields available in NeMo Data Designer, e.g., first and last names, detailed personas, Big Five personality traits and synthetic addresses, as well as more sensitive fields such as ethnicity, religion, country of birth and disability. Also excluded are personas generally of relevance to enterprise clients, such as finance and healthcare. Please [reach out](https://www.nvidia.com/en-us/data-center/products/ai-enterprise/contact-sales/) to explore enterprise use cases.

All data, while mirroring real-world distributions, is completely artificially generated. Any similarity in names or persona descriptions to actual persons, living or dead, is purely coincidental.


# Data Developer

[Locai Labs](https://huggingface.co/locailabs) & NVIDIA Corporation

# Release Date

Released on Hugging Face on October 20, 2026

https://huggingface.co/datasets/nvidia/Nemotron-Personas-UK

# Dataset Creation Date

October 12, 2026

# License/Terms of Use

This dataset is licensed under the [Creative Commons Attribution 4.0 International License](https://creativecommons.org/licenses/by/4.0/legalcode) (CC BY 4.0).

The personas are synthetic, built from the public sources below under each source's license.

Under the [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/):

* Source: [Office for National Statistics](https://www.ons.gov.uk/) licensed under the Open Government Licence v.3.0 (Census 2021; Annual Survey of Hours and Earnings; Annual Population Survey and Labour Force Survey; Rural Urban Classification 2021; Index of Place Names, July 2024; baby names).
* © Crown copyright. Data supplied by [National Records of Scotland](https://www.nrscotland.gov.uk/) (Scotland's Census 2022; name statistics).
* Source: NISRA: Website: [www.nisra.gov.uk](https://www.nisra.gov.uk/) (Census 2021; Annual Survey of Hours and Earnings 2024; name statistics).
* Contains OS data © Crown copyright and database right 2024.
* Contains Royal Mail data © Royal Mail copyright and database right 2024.

Under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/legalcode):

* Name statistics from the [Central Statistics Office, Ireland](https://www.cso.ie/en/).
* Big Five trait means: Rentfrow, P. J., Jokela, M., and Lamb, M. E. (2015). Regional personality differences in Great Britain. PLOS ONE 10(3): e0122245. [doi:10.1371/journal.pone.0122245](https://doi.org/10.1371/journal.pone.0122245)
* Names from other [Nemotron-Personas](https://huggingface.co/collections/nvidia/nemotron-personas) datasets (NVIDIA).

Other sources:

* Contains information from [Companies House: People with Significant Control data](https://download.companieshouse.gov.uk/en_pscdata.html), aggregated name counts only.
* US first names from the [Social Security Administration](https://www.ssa.gov/oact/babynames/) (public domain).

# Use Case

Developers working on Sovereign AI, training LLMs, seeding user simulations to test and evaluate AI agents, and/or looking to improve diversity of synthetically generated data, mitigate data/model biases, and prevent [model collapse](https://medium.com/data-science/addressing-concerns-of-model-collapse-from-synthetic-data-in-ai-7cd380208d14).

# Data Version

1.0 (October 20, 2026)

# Intended Use

The Nemotron-Personas-UK dataset is intended to be used by the community to continue to improve open models and push the state of the art. The data may be freely used to train any model. We welcome feedback from the open-source community and invite developers, researchers, and data enthusiasts to explore the dataset and build upon it.

The Nemotron-Personas-UK dataset is grounded in distributions of self-reported demographic data in Census 2021 for England and Wales, Scotland's Census 2022, and Census 2021 for Northern Ireland. As such, its primary goal is to support Sovereign AI development by combating missing data and/or potential biases present in model training data today, especially when it comes to existing persona datasets used in synthetic data generation. Despite the improved data diversity and fidelity to the UK's population, we are still limited by data availability and reasonable model complexity. This results in some necessary independence assumptions. The three censuses use different questions and categories, and some, such as qualifications, do not map exactly between nations. These categories were harmonised through mapping to a coarser set of categories for each of the relevant fields; marital status was mapped to a unified 5-category scheme, household type to 13 categories, and qualifications to 6. Published census tables also suppress small counts to protect privacy, which prevents the tail of the distribution of census data from being represented. We mitigate this issue through Iterative Proportional Fitting (IPF) of the fine-grained individual census tables to match the broader cross tables which are otherwise suppressed. Sensitive attributes such as ethnicity, religion and disability status are synthetic, sampled from published census distributions, and describe no real person. They are used to condition the persona text but are not published as fields in this release. They must not be used to infer, profile, or make decisions about real individuals or groups. Where age-related signals are derived from public records (for example, Companies House nationality name statistics), only decade-level aggregates are used; no individual dates of birth are retained. We leave further efforts to improve fidelity to future work.

Note that the dataset is focused on adults only (18+ years).


# Dataset Details

The dataset contains:

* 6M personas in English across 1M records (889k records for England and Wales, 83k for Scotland and 28k for Northern Ireland)
* 23 fields: 6 persona fields, 6 persona-attribute fields, 10 contextual fields grounded in official demographic and labour statistics, and a unique identifier
* 618M tokens total, including 242M persona tokens
* 4 nations, 12 regions and 372 local authorities
* 467k unique full names (27k unique first names and 25k unique last names)
* 104 occupation groups (SOC 2020 minor groups) across 86 industry categories (SIC 2007 divisions), all grounded in real-world distributions
* Comprehensive coverage across demographic, geographic, and personality trait axes
* A variety of persona types: professional, sports, arts, travel and culinary, plus a concise general-purpose persona
* Natural language persona attributes: cultural background, skills & expertise, goals & ambitions, hobbies & interests

Nemotron-Personas-UK was designed to align with the UK's official demographic and labour statistics (ONS Census 2021, Scotland's Census 2022, and NISRA Census 2021), while extending them into areas important for AI training. In practice, this meant:

* **Granular Geographic Distribution:** the dataset anchors records in 372 local authorities across England, Wales, Scotland, and Northern Ireland, mirroring the real population density and distribution across the UK.
* **Naming Conventions:** by leveraging first-name and surname statistics from ONS, NRS, and NISRA, plus Companies House People with Significant Control (PSC) first names and surnames by nationality, the Central Statistics Office of Ireland, US Social Security Administration names, and names from other Nemotron-Personas datasets, all of which were classified using gemma-4-31B-it by which country the name is likely to be from, the dataset incorporates 27k unique first names and 25k unique last names, reflecting the linguistic and ethnic diversity of the UK population.
* **Standardised Occupational Framework:** professional data is aligned with the ONS [Standard Occupational Classification 2020](https://www.ons.gov.uk/methodology/classificationsandstandards/standardoccupationalclassificationsoc/soc2020) (SOC 2020) and the [UK Standard Industrial Classification 2007](https://www.ons.gov.uk/methodology/classificationsandstandards/ukstandardindustrialclassificationofeconomicactivities/uksic2007) (SIC 2007), ensuring that the workforce distribution in the dataset matches official labour market statistics. Weekly pay is drawn from the ONS [Annual Survey of Hours and Earnings](https://www.ons.gov.uk/employmentandlabourmarket/peopleinwork/earningsandworkinghours/bulletins/annualsurveyofhoursandearnings/latest) (ASHE) and Annual Population Survey / Labour Force Survey tables, as well as [NISRA ASHE 2024](https://www.nisra.gov.uk/statistics/labour-market-and-social-welfare/annual-survey-hours-and-earnings) tables.
* **Demographic Alignment:** key variables such as age, sex, ethnicity, religion, marital status, household type, education level, economic activity, occupation, industry and long-term health and disability are sampled to reflect the current demographic profile of each nation, providing a statistically representative synthetic population.
* **Multi-Census Integration:** the England and Wales, Scotland, and Northern Ireland PGMs each follow their own census schema, with counts in proportion to the real adult population share of each nation within the UK (84.3% England, 8.32% Scotland, 4.63% Wales, and 2.75% Northern Ireland).
* **Personality Traits:** Big Five (OCEAN) T-scores by local area are drawn from [Rentfrow, Jokela and Lamb (2015)](https://doi.org/10.1371/journal.pone.0122245), in particular the S2 table. Northern Ireland, which was excluded from the paper, uses the average of the other nations' T-scores. The traits condition the persona text but are not published as fields.
* **Sampling:** all 1M generated records are released. Regeneration of the prose was performed on records found to have issues through manual and automatic review.

These extensions build on a strong foundation of public data, helping create personas that are both statistically grounded and culturally representative, while remaining synthetic, privacy-preserving, and open.


## Seed Data

In order to capture the socio-demographic and geographic diversity and complexity of the UK's population, Nemotron-Personas-UK leveraged:

* [Census 2021 for England and Wales](https://www.ons.gov.uk/census), published by the [Office for National Statistics (ONS)](https://www.ons.gov.uk/)
* [Scotland's Census 2022](https://www.scotlandscensus.gov.uk/), published by [National Records of Scotland (NRS)](https://www.nrscotland.gov.uk/)
* [Census 2021 for Northern Ireland](https://www.nisra.gov.uk/statistics/census), published by the [Northern Ireland Statistics and Research Agency (NISRA)](https://www.nisra.gov.uk/)
* All census data from the sources above is from their respective table builders ([ONS](https://www.ons.gov.uk/datasets/create), [Scotland's Census](https://www.scotlandscensus.gov.uk/webapi/jsf/dataCatalogueExplorer.xhtml), [NISRA](https://build.nisra.gov.uk/en/)), which allow a user to download any cross table which is not subject to confidentiality controls
* Earnings data from the ONS [Annual Survey of Hours and Earnings](https://www.ons.gov.uk/employmentandlabourmarket/peopleinwork/earningsandworkinghours/bulletins/annualsurveyofhoursandearnings/latest) (ASHE) and published Annual Population Survey / Labour Force Survey tables
* First and last name distributions from ONS, NRS, and NISRA name statistics, plus [Companies House People with Significant Control](https://download.companieshouse.gov.uk/en_pscdata.html) (PSC) first names and surnames by nationality, the [Central Statistics Office of Ireland](https://www.cso.ie/en/), US [Social Security Administration](https://www.ssa.gov/oact/babynames/) names, and names from other Nemotron-Personas datasets
* Big Five personality trait means by local area from [Rentfrow, Jokela and Lamb (2015), PLOS ONE](https://doi.org/10.1371/journal.pone.0122245)
* ONS Census 2021 custom cross-tabulation tables (English proficiency by industry/occupation; religion and main language by country of birth), England and Wales
* NISRA Census 2021 [Flexible Table Builder](https://build.nisra.gov.uk/en/), Northern Ireland (English proficiency by industry/occupation)
* ONS [Rural Urban Classification 2021](https://www.ons.gov.uk/methodology/geography/geographicalproducts/ruralurbanclassifications) (holiday-destination weighting)
* ONS Index of Place Names in Great Britain, July 2024 (place-name validation in travel text)
* ONS [baby names](https://www.ons.gov.uk/peoplepopulationandcommunity/birthsdeathsandmarriages/livebirths/bulletins/babynamesenglandandwales/latest), Wales tables 1997 to 2005 (Welsh first names)
* Companies House People with Significant Control (Welsh-origin first names and surname consistency; counts only, aggregated)

## Schema

The dataset includes 23 fields: 6 persona fields, 6 persona-attribute fields, 10 contextual fields, and a unique identifier, as shown below. Researchers will find many contextual fields useful in zeroing in on specific demographics, which is challenging to do with existing datasets. Categorical values use harmonised UK-wide labels rather than each census' published labels where the field categories differ between countries; otherwise they follow the published labels.

```
Nemotron-Personas-UK
  |-- uuid: string                        Globally unique identifier
  |-- professional_persona: string        Professional persona: field of work, key skills and traits
  |-- sports_persona: string              Sports persona: athletic interests, teams, approach to fitness
  |-- arts_persona: string                Arts persona: engagement with creative expression and the arts
  |-- travel_persona: string              Travel persona: travel interests and style
  |-- culinary_persona: string            Culinary persona: food preferences, cooking and dining habits
  |-- persona: string                     Concise general-purpose persona capturing the person's essence
  |-- cultural_background: string         Description of the person's cultural background
  |-- skills_and_expertise: string        Professional and personal skills in narrative format
  |-- skills_and_expertise_list: string   List of skills and areas of expertise (JSON-encoded list)
  |-- hobbies_and_interests: string       Interests and recreational activities in narrative format
  |-- hobbies_and_interests_list: string  List of hobbies and personal interests (JSON-encoded list)
  |-- career_goals_and_ambitions: string  Professional aspirations and long-term career objectives
  |-- sex: string                         Sex (Male, Female)
  |-- age: integer                        Age in years (18+)
  |-- marital_status: string              Legal partnership status (5 harmonised categories)
  |-- household_type: string              Type of household the person lives in (13 harmonised categories)
  |-- education_level: string             Highest level of qualification (6 UK-wide levels)
  |-- occupation: string                  SOC 2020 minor group (code and title) or Does not apply
  |-- industry: string                    SIC 2007 division (code and title) or Does not apply
  |-- municipality: string                Local authority of residence: local authority district (England and Wales),
  |                                       council area (Scotland) or local government district (Northern Ireland)
  |-- region: string                      One of 12: the 9 English regions, plus Wales, Scotland and Northern Ireland
  |-- country: string                     Constant: United Kingdom
```

## Field & Token Counts

The dataset consists of 618M tokens (242M persona tokens) across 1,000,000 records and 22 columns, excluding the globally unique identifier, counted with the GPT-3.5-turbo tokenizer (tiktoken `cl100k_base`). Note that the data provides comprehensive coverage across England, Wales, Scotland, and Northern Ireland and 372 local authorities (329 local authority districts in England and Wales, 32 council areas in Scotland and 11 local government districts in Northern Ireland). The table below lists, for each column, the number of unique values, missing values, the data type, and average and total tokens.

| column | num_unique | num_missing | type | avg_tokens | total_tokens |
|---|---:|---:|---|---:|---:|
| `uuid` | 1,000,000 | 0 | string | N/A | N/A |
| `professional_persona` | 1,000,000 | 0 | string | 44.256 | 44,255,556 |
| `sports_persona` | 1,000,000 | 0 | string | 38.428 | 38,428,235 |
| `arts_persona` | 999,998 | 0 | string | 42.025 | 42,025,218 |
| `travel_persona` | 1,000,000 | 0 | string | 42.171 | 42,170,572 |
| `culinary_persona` | 999,996 | 0 | string | 42.877 | 42,877,183 |
| `persona` | 1,000,000 | 0 | string | 32.029 | 32,028,540 |
| `cultural_background` | 1,000,000 | 0 | string | 73.166 | 73,166,077 |
| `skills_and_expertise` | 1,000,000 | 0 | string | 68.800 | 68,800,080 |
| `skills_and_expertise_list` | 981,660 | 0 | string | 29.404 | 29,404,321 |
| `hobbies_and_interests` | 1,000,000 | 0 | string | 76.606 | 76,606,349 |
| `hobbies_and_interests_list` | 999,413 | 0 | string | 32.169 | 32,169,193 |
| `career_goals_and_ambitions` | 999,996 | 0 | string | 60.086 | 60,085,832 |
| `sex` | 2 | 0 | string | 1.000 | 1,000,000 |
| `age` | 82 | 0 | int64 | 1.000 | 1,000,000 |
| `marital_status` | 5 | 0 | string | 3.878 | 3,878,310 |
| `household_type` | 13 | 0 | string | 8.359 | 8,358,736 |
| `education_level` | 6 | 0 | string | 4.186 | 4,186,300 |
| `occupation` | 105 | 0 | string | 4.565 | 4,564,669 |
| `industry` | 87 | 0 | string | 5.823 | 5,822,823 |
| `municipality` | 372 | 0 | string | 3.224 | 3,223,963 |
| `region` | 12 | 0 | string | 2.207 | 2,207,388 |
| `country` | 1 | 0 | string | 2.000 | 2,000,000 |


# Dataset Description & Quality Assessment

The analysis below provides a breakdown across various axes of the dataset to emphasize the built-in diversity and pattern complexity of the UK demographic data.

## Names

Since the focus of this dataset is on personas, names aren't provided as dedicated fields. However, infused into persona generation are 27,100 unique first names and 24,929 unique last names, forming 466,865 unique full names, grounded in ONS, NRS, and NISRA name statistics, Companies House People with Significant Control (PSC) first names and surnames by nationality, the Central Statistics Office of Ireland, US Social Security Administration names, and names from other Nemotron-Personas datasets. First names are drawn by sex, decade of birth and country of birth; people born abroad or of non-British heritage draw from their birth country's names, filtered to fit their stated religion. Surnames are drawn by country of birth or heritage and conditioned on the first name using Companies House first-name by surname pairs. Every name is held by at least 10 Companies House holders. Names are a proxy, not a census.

Welsh-born Welsh speakers can receive Welsh-origin names. Rare names suppressed in published statistics are not restored; supplementary sources cover them.

## Age Distribution

The age distribution of Nemotron-Personas-UK mirrors the country's real demographic structure. The median age is 48. The adult population is spread evenly from 25 to 64, at 16–17% per ten-year band; 18–24 makes up 10.6%, 65–74 12.6% and 85+ 3.0%. Women are 51.7% overall, rising to 54.9% at 75–84 and 62.8% at 85+.

Note that minors under 18 are excluded from this dataset.

<center>
  <img src="images/nemotron_personas_uk_age_distribution.png" alt="Age distribution by sex" width="700px">
</center>

## Marital Status by Age Group

The heatmap below displays the fraction of people for each age cohort by marital or civil partnership status, out of Never married, Married or civil partnership, Separated, Divorced or dissolved, and Widowed or surviving partner. Marriage becomes the most common status at 35–44 (53.6%) and peaks at 65–74 (64.4%); divorce peaks at 55–64 (17.0%); widowhood dominates from 85 (59.3%). All of these considerations are relevant to informing authentic life experiences and personas in the UK context.

<center>
  <img src="images/nemotron_personas_uk_marital_status_distribution.png" alt="Marital status by age group" width="700px">
</center>

## Household Type by Age Group

The heatmap below shows, for each age cohort, the type of household personas live in (note that this describes the household, not the persona's own role in it). 18–34-year-olds mostly live in 'other' households (sharers or adults living with parents) or as couples; married couples with dependent children are most common at 35–54 (40.9% at 35–44); from 55, couples whose children have left home dominate; from 65, pensioner families; at 85+, half live alone (50.2%) and 11.3% live in communal establishments.

<center>
  <img src="images/nemotron_personas_uk_household_type_distribution.png" alt="Household type by age group" width="700px">
</center>

## Education Level by Age Group

The heatmap below captures patterns of educational attainment (highest level of qualification) across age cohorts in the UK. Degree-level qualifications peak at 25–34 (49.0%) and fall with age; 'no qualifications' rises from 8.5% at 25–34 to 54.4% at 85+. Each census' qualifications are mapped to six UK-wide levels; Scottish qualifications use the nearest England and Wales level, with HNC/HND counted as degree level.

<center>
  <img src="images/nemotron_personas_uk_education_distribution.png" alt="Education level by age group" width="700px">
</center>

## Geographic Intricacies of Education Attainment

This slice of the dataset demonstrates how geography informs education and therefore persona descriptions. The choropleth map shows, for each municipality, the share of residents aged 25 and older who hold a degree-level qualification, relative to the national average of 37.1%. The highest areas are Richmond upon Thames (65.9%), Wandsworth (65.4%) and Camden (64.5%), and the lowest are Great Yarmouth (19.0%), Fenland (19.6%) and Boston (20.0%). By region, London is highest (49.3%) and the North East lowest (29.9%).

<center>
  <img src="images/nemotron_personas_uk_education_map.png" alt="Share of population 25+ with a degree or other higher education by local authority" width="350px">
</center>

## Occupational Categories

The bar chart below reflects the professional distribution of the personas in work (612,488, 61.2% of all records) across major occupation groups. These groups are grounded in the nine major groups of SOC 2020 and are further informed by demographic and geographic distributions. The largest groups are Professional occupations at 21.1%, Associate professional and technical occupations at 12.8%, and Managers, directors and senior officials at 11.6%. 87% of professionals hold a degree-level qualification, against 16% in elementary occupations and 15% of process, plant and machine operatives, where approximately 25% have no qualifications.

<center>
  <img src="images/nemotron_personas_uk_occupation_education_distribution.png" alt="Occupation (SOC 2020 major group) and education level within each group" width="700px">
</center>

## Persona Diversity

The attributes above (and many more) ultimately affect the diversity of the synthetic personas being generated. As an example, the analysis below highlights a multitude of clusters within professional persona descriptions. These clusters are identified by clustering embeddings and reducing dimensionality to 2D (HDBSCAN clustering, UMAP projection).

<center>
  <img src="images/nemotron_personas_uk_professional_personas_clustering.png" alt="Clusters of professional personas" width="700px">
</center>


# How to use it

You can load the dataset with the following lines of code.

```python
from datasets import load_dataset

nemotron_personas = load_dataset("nvidia/Nemotron-Personas-UK", split="train")
```

# Dataset Characterization

## Data Collection Method
* Hybrid: Human, Synthetic, Automated

## Labeling Method
* Not Applicable

## Dataset Format
* All fields are strings except `age` (integer); `skills_and_expertise_list` and `hobbies_and_interests_list` are JSON-encoded lists. The full data structure is provided in the Schema section.

## Dataset Quantification
* Record counts: 1,000,000 records (6,000,000 personas)
* Total data storage: 1.5 GB (7 Parquet shards)


# Limitations

In Northern Ireland and west-central Scotland, sports personas may reflect the general association between some football clubs and community background. No data source of club support by religion or community is used, and no claim is made about any individual.

# Ethical Considerations

NVIDIA believes [Trustworthy AI](https://www.nvidia.com/en-us/ai-data-science/trustworthy-ai/) is a shared responsibility and we have established policies and practices to enable development for a wide array of AI applications. When downloaded or used in accordance with our terms of service, developers should work with their internal teams to ensure this dataset meets requirements for the relevant industry and use case and addresses unforeseen product misuse.

Please report quality, risk, security vulnerabilities or NVIDIA AI Concerns [here](https://www.nvidia.com/en-us/support/submit-security-vulnerability/).

# Citation

If you find the data useful, please cite:

```
@software{nvidia/Nemotron-Personas-UK,
  author = {Stephens, Samuel and Drayson, George and Herr, Nathan and Drayson, James and Drayson, Paul and {Kabiri Chimeh}, Mozhgan and Sharabiani, Ashton and Sadeghi, Bardiya and Jennings, Will and Meyer, Yev},
  title = {{Nemotron-Personas-UK}: Synthetic Personas Aligned to Real-World Distributions for the United Kingdom},
  month = {October},
  year = {2026},
  url = {https://huggingface.co/datasets/nvidia/Nemotron-Personas-UK}
}
```
