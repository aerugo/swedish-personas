---
license: cc-by-4.0
task_categories:
- text-generation
language:
- de
tags:
- synthetic
- personas
- NVIDIA
- German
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
  - name: migration_background
    dtype: string
  - name: household_type
    dtype: string
  - name: housing_tenure
    dtype: string
  - name: education_level
    dtype: string
  - name: employment_status
    dtype: string
  - name: job_position
    dtype: string
  - name: industry
    dtype: string
  - name: occupation
    dtype: string
  - name: kreis
    dtype: string
  - name: bundesland
    dtype: string
  - name: country
    dtype: string
  splits:
  - name: train
    num_bytes: 4622057563
    num_examples: 1000000
  download_size: 1931953520
  dataset_size: 4622057563
configs:
- config_name: default
  data_files:
  - split: train
    path: data/train-*
---

Nemotron-Personas-Germany
=========================================================================
<center>
  <img src="images/nemotron_personas_germany_approach.png" alt="Nemotron-Personas-Germany" width="400px">
  <p>
    <em>Ein Compound-AI-Ansatz für synthetische Personas auf Basis realer Verteilungen</em><br>
    <em>A compound AI approach to personas grounded in real-world distributions</em>
  </p>
</center>

# Datensatzübersicht (Dataset Overview)

Nemotron-Personas-Germany ist ein Open-Source-Datensatz (CC BY 4.0) mit synthetisch generierten Personas, die auf realen demografischen und geografischen Verteilungen in Deutschland basieren, um die Vielfalt der Bevölkerung abzubilden. Es ist der erste deutsche Datensatz dieser Art, der auf Statistiken zu Namen, Geschlecht, Alter, Migrationshintergrund, Familienstand, Haushaltsform, Bildung, Erwerbstätigkeit, Beruf und Wohnort basiert. Die Daten wurden unter Verwendung offizieller Statistiken aus der deutschen Volkszählung 2022 ([Zensus 2022](https://www.destatis.de/DE/Themen/Gesellschaft-Umwelt/Bevoelkerung/Zensus2022/_inhalt.html)) synthetisiert, die vom [Statistischen Bundesamt (Destatis)](https://www.destatis.de/DE/Home/_inhalt.html) und den [Statistischen Ämtern der Bundesländer](https://www.statistikportal.de/de) veröffentlicht wurden. Dieser Datensatz entstand in Zusammenarbeit mit [Soofi](https://www.soofi.info), einem Konsortium deutscher KI-Forschungsinstitute und Start-ups, das souveräne Open-Source-Basismodelle für deutsche und europäische Unternehmen entwickelt.

Nemotron-Personas-Germany unterstützt deutsche Modellentwickler bei der Entwicklung [souveräner KI-Systeme](https://www.nvidia.com/en-us/lp/industries/global-public-sector/sovereign-ai-technical-overview/), die wichtige regionsspezifische, demografische, sprachliche und kulturelle Kontexte einbeziehen. Der Datensatz verbessert die Vielfalt bei der Generierung synthetischer Daten, mindert Verzerrungen in Daten und Modellen und trägt dazu bei, einen [Modellkollaps](https://medium.com/data-science/addressing-concerns-of-model-collapse-from-synthetic-data-in-ai-7cd380208d14) (Leistungsabfall aufgrund unkontrollierten Trainings anhand der Ausgaben eines anderen Modells) zu verhindern, indem er die tatsächlichen geografischen und demografischen Verteilungen in Deutschland über alle 16 Bundesländer und 400 Kreise (Landkreise sowie kreisfreie Städte) hinweg widerspiegelt. Insbesondere ist der Datensatz so konzipiert, dass er die zugrunde liegenden demografischen Verteilungen entlang mehrerer Achsen repräsentativer abbildet als frühere Persona-Datensätze, darunter regionale Vielfalt (z. B. die Stadtstaaten Berlin, Hamburg und Bremen, die bevölkerungsreichen westlichen und südlichen Bundesländer sowie die östlichen Bundesländer), Einwanderungsgeschichte, Haushaltszusammensetzung, Bildungsniveaus und ein breites Spektrum an Berufen. So lassen sich beispielsweise hochwertige Chat-Konversationsdaten mit mehreren Gesprächsrunden erstellen, die realistische Namen, Altersangaben und Hintergründe enthalten und die authentische deutsche Lebensrealität widerspiegeln, wodurch diese Daten einzigartige Perspektiven und regionale Nuancen erhalten.

Der Datensatz wurde mit dem [NeMo Data Designer](https://github.com/NVIDIA-NeMo/DataDesigner/) erstellt, einem Compound-AI-System der Enterprise-Klasse zur Generierung synthetischer Daten. Er nutzt ein proprietäres probabilistisches grafisches Modell (PGM) in Verbindung mit einem unter der Apache-2.0-Lizenz stehenden [google/gemma-4-31B-it](https://huggingface.co/google/gemma-4-31B-it)-Modell sowie einer ständig wachsenden Anzahl von Validatoren und Evaluatoren, die in den Data Designer integriert sind. Eine erweiterte Version von Nemotron-Personas-Germany ist für die Verwendung im NeMo Data Designer verfügbar.

Der Datensatz gestattet die kommerzielle und nicht-kommerzielle Nutzung.

–

Nemotron-Personas-Germany is an open-source (CC BY 4.0) dataset of synthetically-generated personas grounded in real-world demographic and geographic trait distributions in Germany, to capture the diversity and richness of the population. It's the first German dataset of its kind aligned with statistics for names, sex, age, migration background, marital status, household type, education, employment, occupation, and location. All data is synthesized using official statistics from the 2022 German census ([Zensus 2022](https://www.destatis.de/EN/Themes/Society-Environment/Population/Census2022/_node.html)) published by the [Federal Statistical Office of Germany (Destatis)](https://www.destatis.de/EN/Home/_node.html) and the [statistical offices of the Länder](https://www.statistikportal.de/en). This dataset was created in collaboration with [Soofi](https://www.soofi.info), a consortium of German AI research institutes and startups that develops sovereign open-source base models for German and European companies.

Nemotron-Personas-Germany supports German model builders in developing [Sovereign AI](https://www.nvidia.com/en-us/lp/industries/global-public-sector/sovereign-ai-technical-overview/) systems that incorporate important region-specific demographics, language, and cultural context. The dataset improves diversity of synthetic data generation, mitigates data and model biases, and helps prevent [model collapse](https://medium.com/data-science/addressing-concerns-of-model-collapse-from-synthetic-data-in-ai-7cd380208d14) (degradation caused by uncurated training on another model's outputs) by reflecting Germany's real geographic and demographic distributions across all 16 federal states (Bundesländer) and 400 districts (Landkreise and kreisfreie Städte). In particular, the dataset is designed to be more representative of underlying demographic distributions along multiple axes, including regional diversity (e.g., the city-states of Berlin, Hamburg and Bremen, the populous western and southern states, and the eastern states), migration background, household composition, education levels, and a wide array of occupations, as compared to past persona datasets. As an example, one can produce high-quality multi-turn chat conversation data with realistic names, ages, and backgrounds that reflect the authentic German experience, bringing unique perspectives and regional nuances to that data.

Produced using [NeMo Data Designer](https://github.com/NVIDIA-NeMo/DataDesigner/), an enterprise-grade compound AI system for synthetic data generation, the dataset leverages a proprietary Probabilistic Graphical Model (PGM) along with an Apache-2.0-licensed [google/gemma-4-31B-it](https://huggingface.co/google/gemma-4-31B-it) model and an ever-expanding set of validators and evaluators built into Data Designer. An extended version of Nemotron-Personas-Germany is available for use in NeMo Data Designer itself.

This dataset is ready for commercial or non-commercial uses.

## Was NICHT im Datensatz enthalten ist (What is NOT in the dataset)

Da der Schwerpunkt auf Personas liegt, enthält der Datensatz keine weiteren Felder, die im NeMo Data Designer verfügbar sind, z. B. Vor- und Nachnamen, synthetische Adressen, Gesundheits- und Finanz-Personas sowie Big-Five-Persönlichkeitsmerkmale. Bitte [kontaktieren Sie uns](https://www.nvidia.com/en-us/data-center/products/ai-enterprise/contact-sales/), um Anwendungsfälle für Unternehmen zu besprechen.

Alle Daten spiegeln zwar reale Verteilungen wider, sind aber vollständig künstlich erzeugt. Jede Ähnlichkeit von Namen oder Persona-Beschreibungen mit realen Personen, lebend oder verstorben, ist rein zufällig.

–

Given the emphasis on personas, the dataset excludes other fields available in NeMo Data Designer, e.g., first and last names, synthetic addresses, healthcare and finance personas, and Big Five personality traits. Please [reach out](https://www.nvidia.com/en-us/data-center/products/ai-enterprise/contact-sales/) to explore enterprise use-cases.

All data, while mirroring real-world distributions, is completely artificially generated. Any similarity in names or persona descriptions to actual persons, living or dead, is purely coincidental.


# Datensatzersteller (Data Developer)

[Soofi](https://huggingface.co/Soofi-Project) & NVIDIA Corporation

# Veröffentlichungsdatum (Release Date)

Veröffentlicht auf Hugging Face am 20. Oktober 2026

–

Released on Hugging Face on October 20, 2026

https://huggingface.co/datasets/nvidia/Nemotron-Personas-Germany

# Erstellungsdatum (Dataset Creation Date)

20. Oktober 2026

–

October 20, 2026

# Lizenz und Nutzungsbedingungen (License/Terms of Use)

Dieser Datensatz unterliegt der [Creative Commons Attribution 4.0 International License](https://creativecommons.org/licenses/by/4.0/deed.de) (CC BY 4.0).

–

This dataset is licensed under the [Creative Commons Attribution 4.0 International License](https://creativecommons.org/licenses/by/4.0/legalcode) (CC BY 4.0).

# Anwendungsfälle (Use Case)

Entwicklerinnen und Entwickler, die an souveräner KI und am Training von LLMs arbeiten und/oder die Vielfalt synthetisch generierter Daten erhöhen, Verzerrungen in Daten und Modellen mindern und [Modellkollaps](https://medium.com/data-science/addressing-concerns-of-model-collapse-from-synthetic-data-in-ai-7cd380208d14) verhindern wollen.

–

Developers working on Sovereign AI, training LLMs and/or looking to improve diversity of synthetically generated data, mitigate data/model biases, and prevent [model collapse](https://medium.com/data-science/addressing-concerns-of-model-collapse-from-synthetic-data-in-ai-7cd380208d14).

# Datenversion (Data Version)

1.0 (20. Oktober 2026)

–

1.0 (October 20, 2026)

# Vorgesehene Verwendung (Intended Use)

Der Datensatz Nemotron-Personas-Germany soll der Community dienen, offene Modelle weiter zu verbessern und den Stand der Technik voranzubringen. Die Daten dürfen frei zum Training beliebiger Modelle verwendet werden. Wir freuen uns über Rückmeldungen aus der Open-Source-Community und laden Entwicklerinnen und Entwickler, Forschende und Datenbegeisterte ein, den Datensatz zu erkunden und darauf aufzubauen.

Der Datensatz basiert auf den Verteilungen der selbst berichteten demografischen Daten des Zensus 2022. Sein Hauptziel ist es, die Entwicklung souveräner KI zu unterstützen, indem fehlende Daten und/oder mögliche Verzerrungen in heutigen Trainingsdaten ausgeglichen werden – insbesondere bei bestehenden Persona-Datensätzen, die für die Generierung synthetischer Daten verwendet werden. Trotz der verbesserten Datenvielfalt und der höheren Treue zur deutschen Bevölkerung sind wir weiterhin durch die Datenverfügbarkeit und eine vertretbare Modellkomplexität begrenzt. Daraus ergeben sich einige notwendige Unabhängigkeitsannahmen. Ebenso liegen umfassende Statistiken zur Geschlechtsidentität, unabhängig vom biologischen Geschlecht, in der amtlichen Volkszählung nicht in granularer Form vor. Weitere Verbesserungen überlassen wir künftigen Arbeiten. Namen sind eine statistische Näherung, kein Zensus.

Der Datensatz umfasst ausschließlich Erwachsene (ab 18 Jahren).

–

The Nemotron-Personas-Germany dataset is intended to be used by the community to continue to improve open models and push the state of the art. The data may be freely used to train any model. We welcome feedback from the open-source community and invite developers, researchers, and data enthusiasts to explore the dataset and build upon it.

The Nemotron-Personas-Germany dataset is grounded in distributions of self-reported demographic data in the 2022 German census (Zensus 2022). As such, its primary goal is to support Sovereign AI development by combating missing data and/or potential biases present in model training data today, especially when it comes to existing persona datasets used in synthetic data generation. Despite the improved data diversity and fidelity to Germany's population, we are still limited by data availability and reasonable model complexity. This results in some necessary independence assumptions. Similarly, comprehensive statistics on gender identity, independent of biological sex, are not fully available in a granular format from the national census. We leave further efforts to improve fidelity to future work. Names are a proxy, not a census.

Note that the dataset is focused on adults only (18+ years).


# Details zum Datensatz (Dataset Details)

Der Datensatz enthält:

* 6 Mio. Personas in deutscher Sprache in 1 Mio. Datensätzen
* 27 Felder: 6 Persona-Felder, 6 Persona-Attributfelder, 14 Kontextfelder auf Basis amtlicher Bevölkerungs- und Arbeitsmarktstatistik und eine eindeutige Kennung
* 1,24 Mrd. Tokens insgesamt, davon 433 Mio. Persona-Tokens
* 16 Bundesländer und 400 Kreise (Landkreise und kreisfreie Städte)
* 775.000 eindeutige vollständige Namen (15.835 eindeutige Vornamen und 80.853 eindeutige Nachnamen)
* 12.000 Berufe (20.000 geschlechtsspezifische Berufsbezeichnungen) in 1.243 Berufsgattungen (KldB 2010), alle auf Basis realer Verteilungen
* Umfassende Abdeckung der demografischen und geografischen Achsen
* Verschiedene Persona-Typen: Beruf, Sport, Kunst, Reisen und Kulinarik sowie eine kurze Allzweck-Persona
* Persona-Attribute in natürlicher Sprache: kultureller Hintergrund, Fähigkeiten und Fachwissen, Ziele und Ambitionen, Hobbys und Interessen

Nemotron-Personas-Germany wurde so konzipiert, dass es an der amtlichen Bevölkerungs- und Arbeitsmarktstatistik Deutschlands (Zensus 2022) ausgerichtet ist und diese um Bereiche erweitert, die für das KI-Training wichtig sind. Konkret bedeutet das:

* **Feingliedrige geografische Verteilung:** Die Datensätze sind in allen 400 Kreisen (Landkreise und kreisfreie Städte) der 16 Bundesländer verankert und bilden die reale Bevölkerungsdichte und -verteilung in Deutschland ab.
* **Namensgebung:** Auf Basis von Wikidata (P735/P734 × Geburtsjahr) und [stefan-it/d-info-2005-names](https://huggingface.co/datasets/stefan-it/d-info-2005-names) fließen 15.835 eindeutige Vornamen und 80.853 eindeutige Nachnamen in die Persona-Texte ein, die die sprachliche Vielfalt und die Herkunftsvielfalt der Bevölkerung in Deutschland widerspiegeln.
* **Standardisierter Berufsrahmen:** Berufe und Branchen werden intern entlang der Klassifikation der Berufe 2010 (KldB 2010; 1.243 Berufsgattungen mit 20.000 Berufsbezeichnungen) und der Klassifikation der Wirtschaftszweige WZ 2008 gezogen, sodass die Erwerbstätigenstruktur im Datensatz der amtlichen Arbeitsmarktstatistik entspricht. Ausgeliefert werden die Berufsbezeichnung (`occupation`) und der Wirtschaftszweig (`industry`); die KldB-Codes selbst sind nicht Teil des Datensatzes.
* **Demografische Ausrichtung:** Zentrale Merkmale wie Alter, Geschlecht, Familienstand, Haushaltstyp, Einwanderungsgeschichte und Bildungsniveau werden so gezogen, dass sie das demografische Profil Deutschlands im Jahr 2022 abbilden – eine statistisch repräsentative synthetische Bevölkerung.

Diese Erweiterungen bauen auf einer soliden Grundlage öffentlicher Daten auf und ermöglichen Personas, die statistisch fundiert und kulturell repräsentativ sind und dabei synthetisch, datenschutzfreundlich und offen bleiben.

–

The dataset contains:

* 6M personas in German across 1M records
* 27 fields: 6 persona fields, 6 persona-attribute fields, 14 contextual fields grounded in official demographic and labor statistics, and a unique identifier
* 1.24B tokens total, including 433M persona tokens
* 16 federal states (Bundesländer) and 400 districts (Landkreise and kreisfreie Städte)
* 775k unique full names (15,835 unique first names and 80,853 unique last names)
* 12k occupations (20k gender-specific job titles) across 1,243 occupation types (KldB 2010), all grounded in real-world distributions
* Comprehensive coverage across demographic and geographic trait axes
* A variety of persona types: professional, sports, arts, travel and culinary, plus a concise general-purpose persona
* Natural language persona attributes: cultural background, skills & expertise, goals & ambitions, hobbies & interests

Nemotron-Personas-Germany was designed to align with Germany's official demographic and labor statistics (Zensus 2022), while extending them into areas important for AI training. In practice, this meant:

* **Granular Geographic Distribution:** the dataset achieves high fidelity by anchoring records in all 400 districts (Landkreise and kreisfreie Städte) across the 16 federal states, mirroring the real population density and distribution across Germany.
* **Naming Conventions:** by leveraging Wikidata (P735/P734 × birth year) and [stefan-it/d-info-2005-names](https://huggingface.co/datasets/stefan-it/d-info-2005-names), the dataset incorporates 15,835 unique first names and 80,853 unique last names, reflecting the linguistic and ethnic diversity of the German population.
* **Standardized Occupational Framework:** occupations and industries are sampled internally along the German Classification of Occupations 2010 (KldB 2010; 1,243 occupation types with 20k job titles) and the WZ 2008 classification of economic activities, so that the workforce distribution in the dataset matches official labor market statistics. The release ships the job title (`occupation`) and the economic sector (`industry`); the KldB codes themselves are not part of the dataset.
* **Demographic Alignment:** key variables such as age, sex, marital status, household type, migration background and education levels are sampled to reflect the demographic profile of Germany from 2022, providing a statistically representative synthetic population.

These extensions build on a strong foundation of public data, helping create personas that are both statistically grounded and culturally representative, while remaining synthetic, privacy-preserving, and open.


## Ausgangsdaten (Seed Data)

Um die soziodemografische und geografische Vielfalt und Komplexität der Bevölkerung Deutschlands abzubilden, nutzt Nemotron-Personas-Germany:

* Daten der Volkszählung ([Zensus 2022](https://ergebnisse.zensus2022.de/datenbank/online/)), veröffentlicht vom [Statistischen Bundesamt (Destatis)](https://www.destatis.de/DE/Home/_inhalt.html) und den Statistischen Ämtern der Länder
* Die [Klassifikation der Berufe 2010](https://metadaten.bibb.de/en/classification/detail/4) (KldB 2010) der Bundesagentur für Arbeit, einschließlich geschlechtsspezifischer und geschlechtsneutraler Berufsbezeichnungen
* Vor- und Nachnamen aus Namensvokabularen auf Basis von [Wikidata](https://www.wikidata.org/) (CC0; deutsche Vor- und Nachnamen nach Geschlecht und Geburtsjahrzehnt sowie Herkunftspools nach Staatsangehörigkeit), deren Häufigkeiten am [D-Info-2005-Namenshäufigkeitsdatensatz](https://huggingface.co/datasets/stefan-it/d-info-2005-names) kalibriert sind
* Vornamen der ab 2000 geborenen Kohorte aus Geburtsregister-Daten nordrhein-westfälischer Kommunen über [Open.NRW](https://open.nrw/): Stadt Essen und Landeshauptstadt Düsseldorf (Datenlizenz Deutschland – Namensnennung – 2.0) sowie die Kommunen des Rhein-Erft-Kreises und des Kreises Düren über das Portal des KDVZ Rhein-Erft-Rur (CC BY 4.0)

–

In order to capture the socio-demographic and geographic diversity and complexity of Germany's population, Nemotron-Personas-Germany leveraged:

* Population census data ([Zensus 2022](https://ergebnisse.zensus2022.de/datenbank/online/)) published by the [Federal Statistical Office of Germany (Destatis)](https://www.destatis.de/EN/Home/_node.html) and the statistical offices of the Länder
* The German [Classification of Occupations 2010](https://metadaten.bibb.de/en/classification/detail/4) (KldB 2010) published by the Federal Employment Agency (Bundesagentur für Arbeit), including gender-specific and gender-neutral occupation titles
* First and last names are drawn from name vocabularies built from [Wikidata](https://www.wikidata.org/) (CC0; German given names and surnames by sex and decade of birth, plus heritage pools by country of citizenship), with frequencies calibrated to the [D-Info 2005 name-frequency dataset](https://huggingface.co/datasets/stefan-it/d-info-2005-names)
* First names of the cohort born from 2000 onward from municipal birth-register open data in North Rhine-Westphalia via [Open.NRW](https://open.nrw/): Stadt Essen and Landeshauptstadt Düsseldorf (Datenlizenz Deutschland – Namensnennung – 2.0) and the municipalities of the Rhein-Erft and Düren districts via the KDVZ Rhein-Erft-Rur portal (CC BY 4.0)

## Schema

Der Datensatz umfasst 27 Felder: 6 Persona-Felder, 6 Persona-Attributfelder, 14 Kontextfelder und eine eindeutige Kennung, wie unten dargestellt. Der Datensatz enthält einen einzigen Split (`train`). Die zahlreichen Kontextfelder erlauben es Forschenden, gezielt bestimmte Bevölkerungsgruppen zu adressieren – was mit bestehenden Datensätzen nur schwer möglich ist. Die kategorialen Werte sind deutsch, wie im Zensus veröffentlicht.

```
Nemotron-Personas-Germany
  |-- uuid: string                        Global eindeutige Kennung
  |-- professional_persona: string        Berufliche Persona: Tätigkeitsfeld, zentrale Fähigkeiten und Eigenschaften
  |-- sports_persona: string              Sport-Persona: sportliche Interessen, Vereine, Einstellung zu Fitness
  |-- arts_persona: string                Kunst-Persona: Auseinandersetzung mit kreativem Ausdruck und Kunst
  |-- travel_persona: string              Reise-Persona: Reiseinteressen und -stil
  |-- culinary_persona: string            Kulinarische Persona: Essensvorlieben, Koch- und Essgewohnheiten
  |-- persona: string                     Kurze Allzweck-Persona, die das Wesen der Person erfasst
  |-- cultural_background: string         Beschreibung des kulturellen Hintergrunds der Person
  |-- skills_and_expertise: string        Berufliche und persönliche Fähigkeiten in Erzählform
  |-- skills_and_expertise_list: string   Liste der Fähigkeiten und Fachgebiete
  |-- hobbies_and_interests: string       Interessen und Freizeitaktivitäten in Erzählform
  |-- hobbies_and_interests_list: string  Liste der Hobbys und persönlichen Interessen
  |-- career_goals_and_ambitions: string  Berufliche Ziele und langfristige Karrierevorstellungen
  |-- sex: string                         Biologisches Geschlecht (Männlich, Weiblich)
  |-- age: integer                        Alter in Jahren (ab 18)
  |-- marital_status: string              Familienstand bzw. Status der eingetragenen Lebenspartnerschaft
  |-- migration_background: string        Mit / ohne Einwanderungsgeschichte
  |-- household_type: string              Typ des Haushalts, in dem die Person lebt
  |-- housing_tenure: string              Von Eigentümer/-in bewohnt oder vermietet
  |-- education_level: string             Höchster beruflicher oder akademischer Abschluss
  |-- employment_status: string           Erwerbstätig, erwerbslos, im Ruhestand, in Ausbildung oder sonstiges
  |-- job_position: string                Stellung im Beruf (Angestellte, Beamte, Selbstständige, mithelfende Familienangehörige) oder Nicht zutreffend
  |-- industry: string                    Wirtschaftszweig (WZ-2008-Abschnitt) oder Nicht zutreffend
  |-- occupation: string                  Aktuelle Berufsbezeichnung (geschlechtsspezifische Form) oder Nicht zutreffend
  |-- kreis: string                       Kreis (Landkreis oder kreisfreie Stadt)
  |-- bundesland: string                  Bundesland
  |-- country: string                     Land (Deutschland)
```

–

The dataset includes 27 fields: 6 persona fields, 6 persona-attribute fields, 14 contextual fields, and a unique identifier, as shown below. The dataset contains a single split (`train`). Researchers will find many contextual fields useful in zeroing in on specific demographics, which is challenging to do with existing datasets. Categorical values are in German, as published in the census.

```
Nemotron-Personas-Germany
  |-- uuid: string                        Globally unique identifier
  |-- professional_persona: string        Professional persona: field of work, key skills and traits
  |-- sports_persona: string              Sports persona: athletic interests, teams, approach to fitness
  |-- arts_persona: string                Arts persona: engagement with creative expression and the arts
  |-- travel_persona: string              Travel persona: travel interests and style
  |-- culinary_persona: string            Culinary persona: food preferences, cooking and dining habits
  |-- persona: string                     Concise general-purpose persona capturing the person's essence
  |-- cultural_background: string         Description of the person's cultural background
  |-- skills_and_expertise: string        Professional and personal skills in narrative format
  |-- skills_and_expertise_list: string   List of skills and areas of expertise
  |-- hobbies_and_interests: string       Interests and recreational activities in narrative format
  |-- hobbies_and_interests_list: string  List of hobbies and personal interests
  |-- career_goals_and_ambitions: string  Professional aspirations and long-term career objectives
  |-- sex: string                         Biological sex (Männlich, Weiblich)
  |-- age: integer                        Age in years (18+)
  |-- marital_status: string              Marital or registered-partnership status
  |-- migration_background: string        With / without migration history (Einwanderungsgeschichte)
  |-- household_type: string              Type of household the person lives in
  |-- housing_tenure: string              Owner-occupied or rented dwelling
  |-- education_level: string             Highest vocational or academic qualification
  |-- employment_status: string           Employed, unemployed, retired, in training, or other
  |-- job_position: string                Position in employment (employee, civil servant, self-employed, family worker) or Nicht zutreffend
  |-- industry: string                    Economic sector (WZ 2008 section) or Nicht zutreffend
  |-- occupation: string                  Current occupation title (gender-specific form) or Nicht zutreffend
  |-- kreis: string                       District (Landkreis or kreisfreie Stadt)
  |-- bundesland: string                  Federal state (Bundesland)
  |-- country: string                     Country (Deutschland)
```

## Felder und Token-Anzahl (Field & Token Counts)

Der Datensatz umfasst 1,24 Mrd. Tokens (433 Mio. Persona-Tokens) in 1.000.000 Datensätzen und 26 Spalten, ohne die global eindeutige Kennung, gezählt mit dem Tokenizer von GPT-3.5-turbo (tiktoken `cl100k_base`). Die Daten decken alle 16 Bundesländer und 400 Kreise Deutschlands vollständig ab. Die folgende Tabelle zeigt für jede Spalte die Anzahl eindeutiger Werte, fehlender Werte und den Datentyp.

–

The dataset consists of 1.24B tokens (433M persona tokens) across 1,000,000 records and 26 columns, excluding the globally unique identifier, counted with the GPT-3.5-turbo tokenizer (tiktoken `cl100k_base`). Note that the data provides comprehensive coverage across all 16 federal states and 400 districts of Germany. The table below lists, for each column, the number of unique values, missing values and the data type.

| column | num_unique | num_missing | type | avg_tokens | total_tokens |
|---|---:|---:|---|---:|---:|
| `uuid` | 1,000,000 | 0 | string | N/A | N/A |
| `professional_persona` | 1,000,000 | 0 | string | 80.688 | 80,688,492 |
| `sports_persona` | 1,000,000 | 0 | string | 72.208 | 72,208,266 |
| `arts_persona` | 1,000,000 | 0 | string | 71.316 | 71,316,334 |
| `travel_persona` | 1,000,000 | 0 | string | 72.704 | 72,703,800 |
| `culinary_persona` | 1,000,000 | 0 | string | 73.160 | 73,160,453 |
| `persona` | 1,000,000 | 0 | string | 63.188 | 63,188,437 |
| `cultural_background` | 1,000,000 | 0 | string | 146.047 | 146,046,995 |
| `skills_and_expertise` | 1,000,000 | 0 | string | 145.015 | 145,014,688 |
| `skills_and_expertise_list` | 999,952 | 0 | string | 75.365 | 75,364,887 |
| `hobbies_and_interests` | 1,000,000 | 0 | string | 137.551 | 137,551,252 |
| `hobbies_and_interests_list` | 999,999 | 0 | string | 74.790 | 74,790,278 |
| `career_goals_and_ambitions` | 1,000,000 | 0 | string | 133.342 | 133,341,541 |
| `sex` | 2 | 0 | string | 3.000 | 3,000,000 |
| `age` | 91 | 0 | int64 | 1.000 | 1,000,000 |
| `marital_status` | 8 | 0 | string | 3.906 | 3,905,919 |
| `migration_background` | 2 | 0 | string | 8.798 | 8,798,357 |
| `household_type` | 5 | 0 | string | 8.024 | 8,024,190 |
| `housing_tenure` | 2 | 0 | string | 12.983 | 12,983,044 |
| `education_level` | 4 | 0 | string | 10.492 | 10,491,714 |
| `employment_status` | 5 | 0 | string | 4.682 | 4,681,826 |
| `job_position` | 6 | 0 | string | 7.618 | 7,617,787 |
| `industry` | 22 | 0 | string | 8.382 | 8,382,233 |
| `occupation` | 19,914 | 0 | string | 7.792 | 7,792,414 |
| `kreis` | 400 | 0 | string | 5.342 | 5,341,868 |
| `bundesland` | 16 | 0 | string | 4.703 | 4,703,219 |
| `country` | 1 | 0 | string | 3.000 | 3,000,000 |


# Beschreibung des Datensatzes und Qualitätsbewertung (Dataset Description & Quality Assessment)

Die folgende Analyse schlüsselt den Datensatz entlang verschiedener Achsen auf, um die eingebaute Vielfalt und die Musterkomplexität der deutschen demografischen Daten zu verdeutlichen.

–

The analysis below provides a breakdown across various axes of the dataset to emphasize the built-in diversity and pattern complexity of the German demographic data.

## Namen (Names)

Da der Schwerpunkt dieses Datensatzes auf Personas liegt, werden Namen nicht als eigene Felder bereitgestellt. In die Erstellung der Personas fließen jedoch 15.835 eindeutige Vornamen und 80.853 eindeutige Nachnamen ein, wodurch sich 775.000 eindeutige vollständige Namen ergeben. Das Namensvokabular stammt aus Wikidata (CC0); die Häufigkeiten sind an den [Namenshäufigkeitsdatensatz D-Info 2005](https://huggingface.co/datasets/stefan-it/d-info-2005-names) (CC BY 4.0) angepasst. Die Namen werden unter Berücksichtigung von Geschlecht, Geburtskohorte, Staatsangehörigkeit, Kreis und Migrationshintergrund ausgewählt, sodass die Personas realistische Namensgebungsmuster in den verschiedenen Regionen und Gemeinden Deutschlands widerspiegeln.

–

Since the focus of this dataset is on personas, names aren't provided as dedicated fields. However, infused into persona generation are 15,835 unique first names and 80,853 unique last names, forming 775k unique full names. The name vocabulary comes from Wikidata (CC0); frequencies are calibrated to the [D-Info 2005 name-frequency dataset](https://huggingface.co/datasets/stefan-it/d-info-2005-names) (CC BY 4.0). Names are sampled conditional on sex, birth cohort, nationality, district and migration background, so that personas reflect realistic naming patterns across regions and communities in Germany.

## Altersverteilung (Age Distribution)

Die Altersverteilung von Nemotron-Personas-Germany spiegelt die reale demografische Struktur des Landes wider. Die erwachsene Bevölkerung konzentriert sich auf die 50- bis 64-Jährigen – die geburtenstarken Jahrgänge der späten 1950er- und der 1960er-Jahre – mit einem Medianalter von 52 Jahren. Ab 65 nehmen die Zahlen stetig ab, mit einem sichtbaren Einschnitt bei den 75- bis 79-Jährigen, der die geburtenschwachen Jahrgänge am Ende des Zweiten Weltkriegs abbildet. Die Anteile von Männern und Frauen sind bis ins mittlere Alter nahezu gleich, während Frauen in den höheren Altersgruppen zunehmend in der Überzahl sind (1,6 Frauen je Mann ab 80), was die höhere Lebenserwartung von Frauen widerspiegelt.

Minderjährige unter 18 Jahren sind nicht im Datensatz enthalten.

–

The age distribution of Nemotron-Personas-Germany mirrors the country's real demographic structure. The adult population is concentrated between 50 and 64 years, reflecting the large baby-boomer cohorts born in the late 1950s and 1960s, with a median age of 52. After 65, counts decline steadily, with a visible dip at 75–79 that reflects the small birth cohorts at the end of the Second World War. Male and female shares are nearly equal through midlife, while women increasingly outnumber men in older age groups (1.6 women per man aged 80+), reflecting higher female longevity.

Note that minors under 18 are excluded from this dataset.

<center>
  <img src="images/nemotron_personas_germany_age_distribution.png" alt="Age-sex population pyramid" width="700px">
</center>

## Familienstand nach Altersgruppe (Marital Status by Age Group)

Die Heatmap zeigt für jede Alterskohorte den Anteil der Personen nach Familienstand (ledig; verheiratet oder in eingetragener Lebenspartnerschaft; geschieden oder Lebenspartnerschaft aufgehoben; verwitwet oder Lebenspartner/-in verstorben; ohne Angabe – gemäß der Standardaggregation der Zensus-2022-Kategorien durch Destatis). Fast alle 18- bis 24-Jährigen sind ledig; ab Ende 30 wird „verheiratet“ zum häufigsten Status und erreicht bei den 60- bis 74-Jährigen mit rund zwei Dritteln den Höchstwert. Scheidungen sind im mittleren Alter am häufigsten (rund 16 % der 55- bis 64-Jährigen), während Verwitwung ab 70 stark zunimmt und ab Ende 80 dominiert (76 % bei 95+). All dies ist relevant, um authentische Lebenswelten und Personas im deutschen Kontext abzubilden.

–

The heatmap below displays the fraction of people for each age cohort by marital status (single; married or in a registered partnership; divorced or with a dissolved partnership; widowed or with a deceased partner; and not stated, following Destatis' standard aggregation of the Zensus 2022 categories). Almost all 18–24-year-olds are single, and marriage becomes the most common status from the late 30s, peaking at about two thirds of people aged 60–74. Divorce is most common in midlife (about 16% of those aged 55–64), while widowhood rises sharply after 70 and dominates from the late 80s onward (76% at 95+). All of these considerations are relevant to informing authentic life experiences and personas in the German context.

<center>
  <img src="images/nemotron_personas_germany_marital_status_distribution.png" alt="Marital status by age group" width="700px">
</center>

## Haushaltstyp nach Altersgruppe (Household Type by Age Group)

Die Heatmap zeigt für jede Alterskohorte, in welchem Haushaltstyp die Personas leben (beschrieben wird der Haushalt, nicht die eigene Rolle der Persona darin). Die meisten 18- bis 19-Jährigen leben noch bei ihren Eltern: 48 % in einem Paarhaushalt mit Kindern und 37 % bei einem alleinerziehenden Elternteil. Paarhaushalte mit Kindern sind von Anfang 30 bis Anfang 50 erneut am häufigsten, wenn die Personas eigene Familien gründen. Ab Mitte 50 dominieren Paare ohne Kinder, und ab Mitte 80 werden Einpersonenhaushalte zum häufigsten Typ – rund zwei Drittel der über 90-Jährigen.

–

The heatmap below shows, for each age cohort, the type of household personas live in (note that this describes the household, not the persona's own role in it). Most 18–19-year-olds still live with their parents: 48% in a couple-with-children household and 37% with a single parent. Couple-with-children households are again the most common from the early 30s to the early 50s, as personas start their own families. From the mid-50s onward, couples without children dominate, and single-person households become the most common type from the mid-80s, reaching about two thirds of those aged 90+.

<center>
  <img src="images/nemotron_personas_germany_household_type_distribution.png" alt="Household type by age group" width="700px">
</center>

## Bildungsniveau nach Altersgruppe (Education Level by Age Group)

Die Heatmap zeigt die Muster des Bildungsstands (höchster beruflicher oder akademischer Abschluss) über die Alterskohorten in Deutschland. Eine Lehre im dualen Ausbildungssystem ist in jeder Kohorte ab Mitte 20 der häufigste Abschluss, was die zentrale Rolle der beruflichen Bildung in Deutschland widerspiegelt; Fachschulabschlüsse (z. B. Meister oder Techniker) erreichen bei den 55- bis 64-Jährigen ihren Höchstwert. Hochschulabschlüsse sind bei den 25- bis 39-Jährigen am verbreitetsten (31–33 %) und nehmen in den älteren Kohorten stetig ab, in denen der Anteil ohne beruflichen Abschluss wieder steigt. Diese Muster zeigen den historischen Wandel des Bildungszugangs und veränderte gesellschaftliche Normen zu formaler Bildung.

–

The heatmap below captures patterns of educational attainment (highest vocational or academic qualification) across age cohorts in Germany. An apprenticeship in the dual vocational training system is the most common qualification in every cohort from the mid-20s onward, reflecting the central role of vocational training in Germany, while trade and technical school qualifications (e.g., master craftsman or technician) peak among 55–64-year-olds. University degrees are most prevalent among personas aged 25–39 (31–33%) and decline steadily in older cohorts, where the share without a vocational qualification rises again. These patterns highlight historical shifts in access to schooling and changing social norms regarding formal education.

<center>
  <img src="images/nemotron_personas_germany_education_distribution.png" alt="Education level by age group" width="700px">
</center>

## Regionale Unterschiede im Bildungsstand (Geographic Intricacies of Education Attainment)

Dieser Ausschnitt zeigt, wie die Geografie den Bildungsstand und damit die Persona-Beschreibungen prägt. Die Choroplethenkarte zeigt für jeden Kreis den Anteil der Einwohner ab 25 Jahren mit Hochschulabschluss (Bachelor, Master, Diplom oder Promotion) und macht die deutlichen räumlichen Unterschiede zwischen Universitätsstädten und Metropolregionen einerseits und ländlichen Kreisen andererseits sichtbar – bezogen auf den Bundesdurchschnitt von 22,5 %. Universitätsstädte wie Heidelberg (47,0 %), Erlangen (45,9 %), München (45,3 %) und Freiburg im Breisgau (41,8 %) liegen vorn, während der ländliche Kreis Wittmund (7,7 %) sowie die Städte Delmenhorst (10,2 %) und Pirmasens (6,1 %) weit darunter liegen. Auf Länderebene führen die Stadtstaaten Berlin (35,5 %) und Hamburg (35,1 %); Sachsen-Anhalt (16,1 %) bildet das Schlusslicht.

–

This slice of the dataset demonstrates how geography informs education and therefore persona descriptions. The choropleth map shows, for each district (Kreis), the share of residents aged 25 and older who hold a university degree (Bachelor, Master, Diplom or doctorate), revealing marked spatial variation between university cities and metropolitan areas and rural districts, relative to the national average of 22.5%. University cities such as Heidelberg (47.0%), Erlangen (45.9%), Munich (45.3%) and Freiburg (41.8%) lead, while the rural district of Wittmund (7.7%) and the cities of Delmenhorst (10.2%) and Pirmasens (6.1%) sit far below it. At the state level, the city-states of Berlin (35.5%) and Hamburg (35.1%) rank highest and Saxony-Anhalt (16.1%) lowest.

<center>
  <img src="images/nemotron_personas_germany_education_map.png" alt="Share of population 25+ with a university degree by district" width="700px">
</center>

## Berufsgruppen (Occupational Categories)

Das Balkendiagramm zeigt die Verteilung der derzeit erwerbstätigen Personas (597.000, 59,7 % aller Datensätze) auf die großen Berufsgruppen. Diese beruhen auf den zehn Berufsbereichen der Klassifikation der Berufe 2010 (KldB 2010) und werden zusätzlich durch demografische und geografische Verteilungen geprägt. Die Abbildung zeigt die Gewichte der verschiedenen Beschäftigungsbereiche im Datensatz, etwa Gesundheit, Soziales, Lehre und Erziehung (21 %), Unternehmensorganisation, Buchhaltung, Recht und Verwaltung (18 %) sowie Rohstoffgewinnung, Produktion und Fertigung (18 %). Die rechte Tafel zeigt die Bildungsstruktur innerhalb der Bereiche: Hochschulabschlüsse dominieren in Sprach-, Literatur-, Geistes-, Gesellschafts- und Wirtschaftswissenschaften, Medien, Kunst und Kultur (59 %) sowie in Naturwissenschaft, Geografie und Informatik (51 %), während in Produktion, Bau, Verkehr und kaufmännischen Berufen rund die Hälfte der Beschäftigten eine Lehre hat.

–

The bar chart below reflects the professional distribution of the currently employed personas (597k, 59.7% of all records) across major occupation categories. These categories are grounded in the ten occupational areas (Berufsbereiche) of the German Classification of Occupations 2010 (KldB 2010) and are further informed by demographic and geographic trait distributions. This figure illustrates the prevalence of different workforce sectors in the dataset, such as health, social services, teaching and education (21%), business organisation, accounting, law and administration (18%), and production and manufacturing (18%). The right-hand panel shows the education mix within each area: university degrees dominate in the humanities, media and arts (59%) and in the natural sciences and IT (51%), while apprenticeships account for about half of all workers in production, construction, transport and commercial occupations.

<center>
  <img src="images/nemotron_personas_germany_occupation_education_distribution.png" alt="Occupational areas and education" width="700px">
</center>

## Vielfalt der Personas (Persona Diversity)

Die genannten Attribute (und viele weitere) bestimmen letztlich die Vielfalt der generierten synthetischen Personas. Beispielhaft zeigt die folgende Analyse eine Vielzahl von Clustern in den beruflichen Persona-Beschreibungen. Sie wurden durch Clustering von Embeddings und Dimensionsreduktion auf 2D ermittelt: 20.000 zufällig ausgewählte berufliche Personas wurden mit einem mehrsprachigen Sentence-Transformer (paraphrase-multilingual-MiniLM-L12-v2) eingebettet, mit HDBSCAN geclustert und mit UMAP projiziert. Die acht größten Cluster sind mit ihrem dominierenden Berufsbereich und ihrer zentralsten Persona beschriftet (deutsches Original mit englischer maschineller Übersetzung).

–

The attributes above (and many more) ultimately affect the diversity of the synthetic personas being generated. As an example, the analysis below highlights a multitude of clusters within professional persona descriptions. These clusters are identified by clustering embeddings and reducing dimensionality to 2D: 20,000 randomly sampled professional personas were embedded with a multilingual sentence-transformer (paraphrase-multilingual-MiniLM-L12-v2), clustered with HDBSCAN and projected with UMAP. The eight largest clusters are labeled with their dominant occupational area and most central persona (German original with an English machine translation).

<center>
  <img src="images/nemotron_personas_germany_professional_personas_clustering.png" alt="Clusters of professional personas" width="700px">
</center>


# Verwendung (How to use it)

Der Datensatz lässt sich mit den folgenden Zeilen laden.

–

You can load the dataset with the following lines of code.

```python
from datasets import load_dataset

# Deutsche Personas – German personas
nemotron_personas = load_dataset("nvidia/Nemotron-Personas-Germany", split="train")
```

# Charakterisierung des Datensatzes (Dataset Characterization)

## Methode der Datenerhebung (Data Collection Method)
* Hybrid: menschlich, synthetisch, automatisiert (Hybrid: Manually-Collected, Synthetic, Automated)

## Methode der Annotation (Labeling Method)
* Nicht zutreffend (Not Applicable)

## Datenformat (Dataset Format)
* Zeichenketten und ganze Zahlen. Die vollständige Datenstruktur findet sich im Abschnitt „Schema“. (Strings and integers. The full data structure is provided in the Schema section.)

## Umfang des Datensatzes (Dataset Quantification)
* Anzahl der Datensätze: 1.000.000 Datensätze, 6.000.000 Personas (Record counts: 1,000,000 records, 6,000,000 personas)
* Gesamtspeicher: 1,9 GB in 10 Parquet-Shards (Total data storage: 1.9 GB in 10 Parquet shards)


# Ethische Überlegungen (Ethical Considerations)

NVIDIA ist überzeugt, dass [vertrauenswürdige KI](https://www.nvidia.com/en-us/ai-data-science/trustworthy-ai/) eine gemeinsame Verantwortung ist, und hat Richtlinien und Verfahren etabliert, die die Entwicklung eines breiten Spektrums von KI-Anwendungen ermöglichen. Beim Herunterladen oder bei der Nutzung gemäß unseren Nutzungsbedingungen sollten Entwicklerinnen und Entwickler gemeinsam mit ihren internen Teams sicherstellen, dass dieser Datensatz die Anforderungen der jeweiligen Branche und des Anwendungsfalls erfüllt und unvorhergesehener Missbrauch berücksichtigt wird.

Bitte melden Sie Qualitäts-, Risiko- und Sicherheitsprobleme oder sonstige Bedenken zu NVIDIA AI [hier](https://www.nvidia.com/en-us/support/submit-security-vulnerability/).

–

NVIDIA believes [Trustworthy AI](https://www.nvidia.com/en-us/ai-data-science/trustworthy-ai/) is a shared responsibility and we have established policies and practices to enable development for a wide array of AI applications. When downloaded or used in accordance with our terms of service, developers should work with their internal teams to ensure this dataset meets requirements for the relevant industry and use case and addresses unforeseen product misuse.

Please report quality, risk, security vulnerabilities or NVIDIA AI Concerns [here](https://www.nvidia.com/en-us/support/submit-security-vulnerability/).

# Zitation (Citation)

Wenn Sie die Daten nützlich finden, zitieren Sie bitte:

–

If you find the data useful, please cite:

```
@software{nvidia/Nemotron-Personas-Germany,
  author = {Fromm, Michael and Khan, Abbas and Jude, Alex and Schweter, Stefan and Singh, Sarandeep and Habert, Severine and Sharabiani, Ashton and Jennings, Will and Meyer, Yev},
  title = {{Nemotron-Personas-Germany}: Synthetic Personas Aligned to Real-World Distributions for Germany},
  month = {October},
  year = {2026},
  url = {https://huggingface.co/datasets/nvidia/Nemotron-Personas-Germany}
}
```
