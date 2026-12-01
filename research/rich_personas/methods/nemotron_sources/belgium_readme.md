---
license: cc-by-4.0
language:
- nl
- fr
- de
- en
task_categories:
- text-generation
tags:
- synthetic
- personas
- NVIDIA
- datadesigner
- belgium
- Dutch
- French
- German
- English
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
  - name: nl_BE
    num_bytes: 1873625826
    num_examples: 300000
  - name: fr_BE
    num_bytes: 1958505143
    num_examples: 300000
  - name: de_BE
    num_bytes: 1971787955
    num_examples: 300000
  - name: en_BE
    num_bytes: 1755138347
    num_examples: 300000
  download_size: 4021395697
  dataset_size: 7559057271
configs:
- config_name: default
  data_files:
  - split: nl_BE
    path: data/nl_BE.parquet
  - split: fr_BE
    path: data/fr_BE.parquet
  - split: de_BE
    path: data/de_BE.parquet
  - split: en_BE
    path: data/en_BE.parquet
---

<!-- NOTE: All German (DE) text below is a machine-generated draft pending human review. -->

Nemotron-Personas-Belgium
=========================================================================
<center>
  <img src="images/nemotron_personas_belgium_approach.png" alt="Nemotron-Personas-Belgium" width="400px">
  <p>
    <em>(NL) Een compound-AI-benadering van meertalige Belgische persona's, verankerd in reële verdelingen</em><br>
    <em>(FR) Une approche d'IA composée pour des personas belges multilingues, ancrés dans des distributions réelles</em><br>
    <em>(DE) Ein Compound-KI-Ansatz für mehrsprachige belgische Personas, verankert in realen Verteilungen</em><br>
    <em>(EN) A compound AI approach to multilingual Belgian personas grounded in real-world distributions</em>
  </p>
</center>

# Overzicht van de dataset / Vue d'ensemble du jeu de données / Datensatzübersicht (Dataset Overview)

**(NL)** Nemotron-Personas-Belgium is een open dataset (CC BY 4.0) van synthetisch gegenereerde persona's. De dataset is verankerd in reële demografische, geografische en taalkundige verdelingen van België om de diversiteit en rijkdom van de Belgische bevolking te weerspiegelen. Het is een onderdeel van de [Nemotron-Personas-collectie](https://huggingface.co/collections/nvidia/nemotron-personas) en een variant van [Nemotron-Personas-USA](https://huggingface.co/datasets/nvidia/Nemotron-Personas-USA), en de eerste open Belgische dataset in zijn soort, afgestemd op statistieken over geslacht, leeftijd, taalgebied, burgerlijke staat, gezinssamenstelling, opleiding, beroep en geografie. Uniek aan deze dataset is haar meertaligheid: elke persona wordt volledig vertaald aangeleverd in het Nederlands, Frans, Duits en Engels. Deze versie van de dataset werd ontwikkeld in samenwerking met [Pleias](https://pleias.fr/) en [KU Leuven](https://www.kuleuven.be). De dataset levert hoogwaardige persona's voor uiteenlopende modelleringstoepassingen in de talen van België.

Nemotron-Personas-Belgium ondersteunt Belgische en Europese modelontwikkelaars bij het bouwen van [Soevereine AI](https://www.nvidia.com/en-us/lp/industries/global-public-sector/sovereign-ai-technical-overview/)-systemen die regiospecifieke demografische gegevens en culturele context integreren. De dataset verbetert de diversiteit van synthetisch gegenereerde data, vermindert bias en voorkomt [model collaps](https://medium.com/data-science/addressing-concerns-of-model-collapse-from-synthetic-data-in-ai-7cd380208d14) (degradatie veroorzaakt door ongecureerde training op de uitvoer van een ander model) door de werkelijke geografische, demografische en taalkundige verdelingen van België te weerspiegelen — inclusief de drie gewesten, de vier taalgebieden en alle 581 gemeenten (op basis van de Census 2021). De dataset is in het bijzonder ontworpen om representatiever te zijn voor de onderliggende demografische verdelingen langs meerdere assen — waaronder leeftijd, geografie, taal, opleiding en beroep — dan andere persona-datasets. Zo kan men bijvoorbeeld hoogwaardige, meerdelige chatgesprekken genereren met realistische namen, leeftijden, talen en culturele en educatieve achtergronden, die elk unieke perspectieven en invalshoeken aan die data toevoegen.

Geproduceerd met [NeMo Data Designer](https://github.com/NVIDIA-NeMo/DataDesigner), een compound AI-systeem van ondernemingsniveau voor de generatie van synthetische data, maakt de dataset gebruik van een eigen Probabilistisch Grafisch Model (PGM) samen met het Apache-2.0-gelicentieerde model [`google/gemma-4-31B-it`](https://huggingface.co/google/gemma-4-31B-it) en een steeds groeiende set validators en evaluators die in Data Designer zijn ingebouwd. Een uitgebreide versie van Nemotron-Personas-Belgium is beschikbaar voor gebruik in NeMo Data Designer zelf.

Deze dataset is klaar voor commercieel gebruik.

**(FR)** Nemotron-Personas-Belgium est un jeu de données en libre accès (CC BY 4.0) composé de personas synthétiques. Il s'appuie sur les distributions démographiques, géographiques et linguistiques réelles de la Belgique afin de refléter la diversité et la richesse de la population belge. Il est membre de la [collection Nemotron-Personas](https://huggingface.co/collections/nvidia/nemotron-personas) et une variante de [Nemotron-Personas-USA](https://huggingface.co/datasets/nvidia/Nemotron-Personas-USA), et le premier jeu de données belge ouvert de ce type, aligné sur des statistiques de sexe, âge, région linguistique, état civil, composition de ménage, éducation, profession et géographie. Ce jeu de données se distingue par son multilinguisme : chaque persona est fourni intégralement traduit en néerlandais, français, allemand et anglais. Cette version a été développée en collaboration avec [Pleias](https://pleias.fr/) et la [KU Leuven](https://www.kuleuven.be). Le jeu de données fournit des personas de haute qualité pour une variété de cas d'usage de modélisation dans les langues de la Belgique.

Nemotron-Personas-Belgium accompagne les développeurs de modèles belges et européens dans la création de systèmes d'[IA Souveraine](https://www.nvidia.com/en-us/lp/industries/global-public-sector/sovereign-ai-technical-overview/) intégrant des données démographiques et un contexte culturel propres à la région. Le jeu de données améliore la diversité des données générées synthétiquement, atténue les biais et prévient l'[effondrement de modèle](https://medium.com/data-science/addressing-concerns-of-model-collapse-from-synthetic-data-in-ai-7cd380208d14) (dégradation causée par l'entraînement non filtré sur les sorties d'un autre modèle) en reflétant les distributions géographiques, démographiques et linguistiques réelles de la Belgique — y compris les trois régions, les quatre régions linguistiques et l'ensemble des 581 communes (sur la base du Census 2021). Il est en particulier conçu pour être plus représentatif des distributions démographiques sous-jacentes selon plusieurs axes — notamment l'âge, la géographie, la langue, l'éducation et la profession — que d'autres jeux de données de personas. Par exemple, il est possible de produire des données conversationnelles multi-tours de haute qualité avec des noms, âges, langues et parcours culturels et éducatifs réalistes, apportant des perspectives uniques et variées à ces données.

Produit à l'aide de [NeMo Data Designer](https://github.com/NVIDIA-NeMo/DataDesigner), un système d'IA composée de niveau entreprise pour la génération de données synthétiques, le jeu de données s'appuie sur un modèle graphique probabiliste (PGM) propriétaire ainsi que sur le modèle [`google/gemma-4-31B-it`](https://huggingface.co/google/gemma-4-31B-it) sous licence Apache 2.0 et un ensemble en constante expansion de validateurs et d'évaluateurs intégrés à Data Designer. Une version étendue de Nemotron-Personas-Belgium est disponible pour utilisation dans NeMo Data Designer lui-même.

Ce jeu de données est prêt pour un usage commercial.

**(DE)** Nemotron-Personas-Belgium ist ein quelloffener Datensatz (CC BY 4.0) aus synthetisch generierten Personas. Er ist in den realen demografischen, geografischen und sprachlichen Verteilungen Belgiens verankert, um die Vielfalt und den Reichtum der belgischen Bevölkerung abzubilden. Er ist Teil der [Nemotron-Personas-Sammlung](https://huggingface.co/collections/nvidia/nemotron-personas) und eine Variante von [Nemotron-Personas-USA](https://huggingface.co/datasets/nvidia/Nemotron-Personas-USA) sowie der erste offene belgische Datensatz seiner Art, der auf Statistiken zu Geschlecht, Alter, Sprachgebiet, Familienstand, Haushaltszusammensetzung, Bildung, Beruf und Geografie abgestimmt ist. Ein besonderes Merkmal dieses Datensatzes ist seine Mehrsprachigkeit: Jede Persona wird vollständig übersetzt in Niederländisch, Französisch, Deutsch und Englisch bereitgestellt. Diese Version wurde in Zusammenarbeit mit [Pleias](https://pleias.fr/) und der [KU Leuven](https://www.kuleuven.be) erstellt. Der Datensatz liefert hochwertige Personas für vielfältige Modellierungsanwendungen in den Sprachen Belgiens.

Nemotron-Personas-Belgium unterstützt belgische und europäische Modellentwickler beim Aufbau von [souveränen KI](https://www.nvidia.com/en-us/lp/industries/global-public-sector/sovereign-ai-technical-overview/)-Systemen, die regionsspezifische demografische Daten und kulturellen Kontext einbeziehen. Der Datensatz verbessert die Vielfalt synthetisch generierter Daten, mindert Verzerrungen und verhindert den [Modellkollaps](https://medium.com/data-science/addressing-concerns-of-model-collapse-from-synthetic-data-in-ai-7cd380208d14) (Degradation durch unkuratiertes Training auf den Ausgaben eines anderen Modells), indem er die realen geografischen, demografischen und sprachlichen Verteilungen Belgiens widerspiegelt — einschließlich der drei Regionen, der vier Sprachgebiete und aller 581 Gemeinden (auf Basis des Census 2021). Er ist insbesondere darauf ausgelegt, die zugrunde liegenden demografischen Verteilungen entlang mehrerer Achsen — darunter Alter, Geografie, Sprache, Bildung und Beruf — repräsentativer abzubilden als andere Persona-Datensätze. So lassen sich beispielsweise hochwertige, mehrstufige Chat-Konversationsdaten mit realistischen Namen, Altersangaben, Sprachen sowie kulturellen und bildungsbezogenen Hintergründen erzeugen, die diesen Daten jeweils einzigartige Perspektiven verleihen.

Erstellt mit [NeMo Data Designer](https://github.com/NVIDIA-NeMo/DataDesigner), einem Compound-KI-System auf Unternehmensniveau für die Generierung synthetischer Daten, nutzt der Datensatz ein proprietäres probabilistisches grafisches Modell (PGM) zusammen mit dem Apache-2.0-lizenzierten Modell [`google/gemma-4-31B-it`](https://huggingface.co/google/gemma-4-31B-it) und einer ständig wachsenden Reihe von Validatoren und Evaluatoren, die in Data Designer integriert sind. Eine erweiterte Version von Nemotron-Personas-Belgium steht zur Nutzung in NeMo Data Designer selbst zur Verfügung.

Dieser Datensatz ist für die kommerzielle Nutzung bereit.

**(EN)** Nemotron-Personas-Belgium is an open-source (CC BY 4.0) dataset of synthetically-generated personas. It is grounded in real-world demographic, geographic and linguistic distributions in Belgium to capture the diversity and richness of the Belgian population. It is a member of the [Nemotron-Personas collection](https://huggingface.co/collections/nvidia/nemotron-personas) and a variant of [Nemotron-Personas-USA](https://huggingface.co/datasets/nvidia/Nemotron-Personas-USA), and the first open Belgian dataset of its kind aligned with statistics for sex, age, language area, marital status, household composition, education, occupation and geography. A distinguishing feature of this dataset is its multilingualism: every persona is delivered fully translated into Dutch, French, German and English. This version of the dataset was built in collaboration with [Pleias](https://pleias.fr/) and [KU Leuven](https://www.kuleuven.be). The dataset provides high-quality personas for a variety of modeling use-cases across Belgium's languages.

Nemotron-Personas-Belgium supports Belgian and European model builders in developing [Sovereign AI](https://www.nvidia.com/en-us/lp/industries/global-public-sector/sovereign-ai-technical-overview/) systems that incorporate important region-specific demographics and cultural context. The dataset improves diversity of synthetically-generated data, mitigates biases, and prevents [model collapse](https://medium.com/data-science/addressing-concerns-of-model-collapse-from-synthetic-data-in-ai-7cd380208d14) (degradation caused by uncurated training on another model's outputs) by reflecting Belgium's real geographic, demographic and linguistic distributions — including all three regions, the four language areas, and all 581 communes (based on the 2021 Census). In particular, the dataset is designed to be more representative of underlying demographic distributions along multiple axes — including age, geography, language, education and occupation — as compared to other persona datasets. As an example, one can produce high-quality, multi-turn chat conversation data with realistic names, ages, languages, cultural and education backgrounds, all of which bring unique perspectives and angles to that data.

Produced using [NeMo Data Designer](https://github.com/NVIDIA-NeMo/DataDesigner), an enterprise-grade compound AI system for synthetic data generation, the dataset leverages a proprietary Probabilistic Graphical Model (PGM) along with an Apache-2.0-licensed [`google/gemma-4-31B-it`](https://huggingface.co/google/gemma-4-31B-it) model and an ever-expanding set of validators and evaluators built into Data Designer. An extended version of Nemotron-Personas-Belgium is available for use in NeMo Data Designer itself.

This dataset is ready for commercial use.

## Wat is NIET inbegrepen / Ce qui n'est pas inclus / Was NICHT enthalten ist (What is NOT in the dataset)

**(NL)** Gezien de focus op persona's bevat de dataset geen namen, inkomens, persoonlijkheidskenmerken of andere tussenliggende modelleringsvelden (zoals de culturele herkomst van namen of taalwaarschijnlijkheden per naam) die in NeMo Data Designer beschikbaar zijn. Ook persona's die doorgaans relevant zijn voor zakelijke klanten (bv. financiën, gezondheidszorg) zijn uitgesloten. [Neem contact met ons op](https://www.nvidia.com/en-us/data-center/products/ai-enterprise/contact-sales/) om zakelijke toepassingen te verkennen.

Hoewel alle data reële verdelingen weerspiegelen, zijn ze volledig kunstmatig gegenereerd. Elke gelijkenis tussen namen of beschrijvingen van persona's en echte personen, levend of overleden, berust op louter toeval.

**(FR)** Étant donné l'accent mis sur les personas, le jeu de données ne contient ni noms, ni revenus, ni traits de personnalité, ni autres champs de modélisation intermédiaires (tels que l'origine culturelle des noms ou les probabilités linguistiques par nom) disponibles dans NeMo Data Designer. Sont également exclus les personas généralement pertinents pour les clients entreprises (par ex. finance, santé). [Contactez-nous](https://www.nvidia.com/en-us/data-center/products/ai-enterprise/contact-sales/) pour explorer les cas d'usage entreprises.

Toutes les données, bien que reflétant les distributions du monde réel, sont entièrement générées artificiellement. Toute ressemblance entre les noms ou descriptions de personas et des personnes réelles, vivantes ou décédées, est purement fortuite.

**(DE)** Aufgrund des Fokus auf Personas enthält der Datensatz weder Namen, Einkommen, Persönlichkeitsmerkmale noch andere zwischengeschaltete Modellierungsfelder (wie die kulturelle Herkunft von Namen oder sprachliche Wahrscheinlichkeiten pro Name), die in NeMo Data Designer verfügbar sind. Ebenfalls ausgeschlossen sind Personas, die in der Regel für Unternehmenskunden relevant sind (z. B. Finanzen, Gesundheitswesen). [Kontaktieren Sie uns](https://www.nvidia.com/en-us/data-center/products/ai-enterprise/contact-sales/), um Anwendungsfälle für Unternehmen zu erkunden.

Alle Daten spiegeln zwar reale Verteilungen wider, sind jedoch vollständig künstlich generiert. Jede Ähnlichkeit von Namen oder Persona-Beschreibungen mit tatsächlichen Personen, lebend oder verstorben, ist rein zufällig.

**(EN)** Given the emphasis on personas, the dataset excludes names, income, personality traits, and other intermediate modeling fields available in NeMo Data Designer (e.g., name cultural-heritage labels and per-name language probabilities). Also excluded are personas generally of relevance to enterprise clients (e.g., finance, healthcare). Please [reach out](https://www.nvidia.com/en-us/data-center/products/ai-enterprise/contact-sales/) to explore enterprise use-cases.

All data, while mirroring real-world distributions, is completely artificially generated. Any similarity in names or persona descriptions to actual persons, living or dead, is purely coincidental.

# Dataontwikkelaar / Développeur des données / Datenentwickler (Data Developer)

[Pleias](https://pleias.fr/) & NVIDIA Corporation & [KU Leuven](https://www.kuleuven.be)

# Publicatiedatum / Date de publication / Veröffentlichungsdatum (Release Date)

Hugging Face June 16, 2026 via https://huggingface.co/datasets/nvidia/Nemotron-Personas-Belgium

# Aanmaakdatum / Date de création / Erstellungsdatum (Dataset Creation Date)

June 15, 2026

# Licentie / Licence / Lizenz (License/Terms of Use)

**(NL)** Deze dataset wordt verspreid onder de [Creative Commons Attribution 4.0 International-licentie](https://creativecommons.org/licenses/by/4.0/deed.en) (CC BY 4.0).

**(FR)** Ce jeu de données est distribué sous la [licence internationale Creative Commons Attribution 4.0](https://creativecommons.org/licenses/by/4.0/deed.en) (CC BY 4.0).

**(DE)** Dieser Datensatz wird unter der [Creative Commons Attribution 4.0 International-Lizenz](https://creativecommons.org/licenses/by/4.0/deed.en) (CC BY 4.0) bereitgestellt.

**(EN)** This dataset is licensed under the [Creative Commons Attribution 4.0 International License](https://creativecommons.org/licenses/by/4.0/deed.en) (CC BY 4.0).

# Gebruiksscenario / Cas d'utilisation / Anwendungsfall (Use Case)

**(NL)** Ontwikkelaars die werken aan Soevereine AI, het trainen van LLM's en/of het verbeteren van de diversiteit van synthetisch gegenereerde data, het verminderen van data- en modelvertekening en het voorkomen van model collaps.

**(FR)** Les développeurs travaillant sur l'IA Souveraine, l'entraînement de LLM et/ou cherchant à améliorer la diversité des données générées synthétiquement, à atténuer les biais de données et de modèles, et à prévenir l'effondrement de modèle.

**(DE)** Entwickler, die an souveräner KI arbeiten, LLMs trainieren und/oder die Vielfalt synthetisch generierter Daten verbessern, Daten- und Modellverzerrungen mindern und den Modellkollaps verhindern möchten.

**(EN)** Developers working on Sovereign AI, training LLMs, and/or looking to improve diversity of synthetically generated data, mitigate data/model biases, and prevent model collapse.

# Dataversie / Version des données / Datenversion (Data Version)

1.0 (June 16, 2026)

# Beoogd gebruik / Utilisation prévue / Vorgesehene Verwendung (Intended Use)

**(NL)** De Nemotron-Personas-Belgium dataset is bedoeld om door de gemeenschap gebruikt te worden om open modellen verder te verbeteren en de state-of-the-art vooruit te helpen. De data mag vrij gebruikt worden om elk model te trainen. We verwelkomen feedback van de open-sourcegemeenschap en nodigen ontwikkelaars, onderzoekers en data-enthousiastelingen uit om de dataset te verkennen en erop verder te bouwen.

De dataset is verankerd in de verdelingen van de Belgische Census 2021, gepubliceerd door [Statbel](https://statbel.fgov.be/en), het Belgische statistiekbureau, aangevuld met recentere bevolkings- en naamstatistieken. Het primaire doel is het ondersteunen van Soevereine AI door ontbrekende data en/of mogelijke vertekeningen in huidige trainingsdata aan te pakken, in het bijzonder bij bestaande persona-datasets voor synthetische datageneratie. Ondanks de verbeterde diversiteit en getrouwheid aan de Belgische bevolking blijven we beperkt door de beschikbaarheid van data, mogelijke veroudering ervan en een beheersbare modelcomplexiteit.

De dataset richt zich uitsluitend op volwassenen (18+ jaar volgens Belgische wetgeving).

**(FR)** Le jeu de données Nemotron-Personas-Belgium est destiné à être utilisé par la communauté pour continuer à améliorer les modèles ouverts et faire progresser l'état de l'art. Les données peuvent être librement utilisées pour entraîner tout modèle. Nous accueillons les retours de la communauté open source et invitons les développeurs, chercheurs et passionnés de données à explorer le jeu de données et à construire à partir de celui-ci.

Le jeu de données s'appuie sur les distributions issues du Census 2021 belge, publié par [Statbel](https://statbel.fgov.be/en), l'office belge de statistique, complété par des statistiques plus récentes de population et de noms. Son objectif principal est de soutenir le développement de l'IA Souveraine en palliant le manque de données et/ou les biais potentiels présents dans les données d'entraînement actuelles, notamment en ce qui concerne les jeux de données de personas existants utilisés pour la génération de données synthétiques. Malgré l'amélioration de la diversité et de la fidélité des données par rapport à la population belge, nous restons limités par la disponibilité des données, leur éventuelle obsolescence et la complexité raisonnable du modèle.

Le jeu de données se concentre uniquement sur les adultes (+18 ans selon le droit belge).

**(DE)** Der Datensatz Nemotron-Personas-Belgium ist dafür gedacht, von der Gemeinschaft genutzt zu werden, um offene Modelle weiter zu verbessern und den Stand der Technik voranzubringen. Die Daten dürfen frei verwendet werden, um jedes beliebige Modell zu trainieren. Wir begrüßen Rückmeldungen aus der Open-Source-Gemeinschaft und laden Entwickler, Forschende und Datenbegeisterte ein, den Datensatz zu erkunden und darauf aufzubauen.

Der Datensatz ist in den Verteilungen des belgischen Census 2021 verankert, der von [Statbel](https://statbel.fgov.be/en), dem belgischen Statistikamt, veröffentlicht wurde, und wird durch aktuellere Bevölkerungs- und Namensstatistiken ergänzt. Sein vorrangiges Ziel ist die Förderung souveräner KI, indem fehlende Daten und/oder mögliche Verzerrungen in heutigen Trainingsdaten angegangen werden, insbesondere bei bestehenden Persona-Datensätzen für die synthetische Datengenerierung. Trotz der verbesserten Vielfalt und Wirklichkeitstreue gegenüber der belgischen Bevölkerung sind wir weiterhin durch die Verfügbarkeit der Daten, ihre mögliche Veralterung und eine vertretbare Modellkomplexität eingeschränkt.

Der Datensatz konzentriert sich ausschließlich auf Erwachsene (18+ Jahre gemäß belgischem Recht).

**(EN)** The Nemotron-Personas-Belgium dataset is intended to be used by the community to continue to improve open models and push the state of the art. The data may be freely used to train any model. We welcome feedback from the open-source community and invite developers, researchers, and data enthusiasts to explore the dataset and build upon it.

The dataset is grounded in distributions from the 2021 Belgian Census published by [Statbel](https://statbel.fgov.be/en), the Belgian statistical office, complemented with more recent population and name statistics. Its primary goal is to support Sovereign AI development by combating missing data and/or potential biases present in model training data today, especially when it comes to existing persona datasets used in synthetic data generation. Despite the improved data diversity and fidelity to Belgium's population, we are still limited by data availability, current staleness of data, and reasonable model complexity.

Note that the dataset is focused on adults only (18+ years by Belgian Law).

# Details van de dataset / Détails du jeu de données / Details des Datensatzes (Dataset Details)

**(NL)** De dataset bevat:
- 1,8M Belgische persona's in 4 talen (Nederlands, Frans, Duits, Engels)
- 1,2M records in totaal: 300k records per taal, met 6 persona's per record, alle verankerd in geografische en culturele context
- 23 velden: 6 persona-velden, 16 contextvelden verankerd in officiële statistieken en één unieke identificator
- 1,9 miljard tokens in totaal (867 miljoen persona-tokens)
- 260k unieke namen
- 581 gemeenten, verdeeld over 3 gewesten (Vlaanderen, Brussel, Wallonië) en 4 taalgebieden, inclusief de faciliteitengemeenten en de Duitstalige Gemeenschap, op basis van de Census 2021
- 12 beroepscategorieën en 24 sectorcategorieën
- Uitgebreide dekking over demografische, geografische en persoonlijkheidsassen
- Een verscheidenheid aan persona-types: professioneel, sportief, artistiek, reizen en culinair
- Natuurlijke-taalattributen: culturele achtergrond, vaardigheden en expertise, carrièredoelen en ambities, hobby's en interesses

**(FR)** Le jeu de données contient :
- 1,8M de personas belges en 4 langues (néerlandais, français, allemand, anglais)
- 1,2M d'enregistrements au total : 300k enregistrements par langue, avec 6 personas par enregistrement, tous ancrés dans un contexte géographique et culturel
- 23 champs : 6 champs de persona, 16 champs contextuels ancrés dans les statistiques officielles et un identifiant unique
- 1,9 milliard de tokens au total (867 millions de tokens de personas)
- 260k noms uniques
- 581 communes réparties sur 3 régions (Flandre, Bruxelles, Wallonie) et 4 régions linguistiques, y compris les communes à facilités et la Communauté germanophone, sur la base du Census 2021
- 12 catégories de profession et 24 catégories de secteur d'activité
- Une couverture complète des axes démographiques, géographiques et de traits de personnalité
- Une variété de types de personas : professionnel, sportif, artistique, voyage et culinaire
- Des attributs en langage naturel : parcours culturel, compétences et expertise, objectifs de carrière et ambitions, loisirs et centres d'intérêt

**(DE)** Der Datensatz enthält:
- 1,8 Mio. belgische Personas in 4 Sprachen (Niederländisch, Französisch, Deutsch, Englisch)
- 1,2 Mio. Datensätze insgesamt: 300k Datensätze pro Sprache, mit 6 Personas pro Datensatz, alle verankert in geografischem und kulturellem Kontext
- 23 Felder: 6 Persona-Felder, 16 in offiziellen Statistiken verankerte Kontextfelder und ein eindeutiger Identifikator
- 1,9 Milliarden Tokens insgesamt (867 Millionen Persona-Tokens)
- 260k einzigartige Namen
- 581 Gemeinden, verteilt auf 3 Regionen (Flandern, Brüssel, Wallonien) und 4 Sprachgebiete, einschließlich der Fazilitätengemeinden und der Deutschsprachigen Gemeinschaft, auf Basis des Census 2021
- 12 Berufskategorien und 24 Branchenkategorien
- Umfassende Abdeckung über demografische, geografische und Persönlichkeitsmerkmal-Achsen
- Eine Vielfalt an Persona-Typen: beruflich, sportlich, künstlerisch, Reisen und kulinarisch
- Attribute in natürlicher Sprache: kultureller Hintergrund, Fähigkeiten und Fachwissen, Karriereziele und Ambitionen, Hobbys und Interessen

**(EN)** The dataset contains:
- 1.8M Belgian personas in 4 languages (Dutch, French, German, English)
- 1.2M records total: 300k records per language, with 6 personas per record, all grounded in geographic and cultural context
- 23 fields: 6 persona fields, 16 contextual fields grounded in official statistics, and one unique identifier
- 1.9B tokens total (867M persona tokens)
- 260k unique names
- 581 communes across 3 regions (Flanders, Brussels, Wallonia) and 4 language areas, including the facility communes and the German-speaking Community, based on the 2021 Census
- 12 occupation categories and 24 industry categories
- Comprehensive coverage across demographic, geographic, and personality trait axes
- A variety of persona types: professional, sports, arts, travel, and culinary
- Natural-language persona attributes: cultural background, skills & expertise, career goals & ambitions, hobbies & interests

## Brondata / Données sources / Quelldaten (Seed Data)

**(NL)** Om de sociaaldemografische, geografische en taalkundige diversiteit en complexiteit van de Belgische bevolking in kaart te brengen, steunt Nemotron-Personas-Belgium op de volgende bronnen, alle gepubliceerd door [Statbel](https://statbel.fgov.be/en), het Belgische statistiekbureau:
- **[Census 2021](https://statbel.fgov.be/en/themes/census)**: opleidingsniveau, positie in het huishouden, wettelijke burgerlijke staat en arbeidsmarktsituatie (beroep en sector) per gemeente, naar leeftijd en geslacht
- **Bevolkingsstructuur 2025**: bevolking per gemeente, leeftijd, geslacht en burgerlijke staat
- **Voornamen**: voornamen van de totale bevolking per gemeente en per provincie (2025)
- **Familienamen**: meest voorkomende familienamen per provincie (2021/2022)

**(FR)** Afin de capturer la diversité et la complexité sociodémographiques, géographiques et linguistiques de la population belge, Nemotron-Personas-Belgium a exploité les ressources suivantes, toutes publiées par [Statbel](https://statbel.fgov.be/en), l'office belge de statistique :
- **[Census 2021](https://statbel.fgov.be/en/themes/census)** : niveau d'instruction, position dans le ménage, état civil légal et situation sur le marché du travail (profession et secteur) par commune, selon l'âge et le sexe
- **Structure de la population 2025** : population par commune, âge, sexe et état civil
- **Prénoms** : prénoms de la population totale par commune et par province (2025)
- **Noms de famille** : noms de famille les plus fréquents par province (2021/2022)

**(DE)** Um die soziodemografische, geografische und sprachliche Vielfalt und Komplexität der belgischen Bevölkerung abzubilden, nutzt Nemotron-Personas-Belgium die folgenden Ressourcen, die alle von [Statbel](https://statbel.fgov.be/en), dem belgischen Statistikamt, veröffentlicht wurden:
- **[Census 2021](https://statbel.fgov.be/en/themes/census)**: Bildungsniveau, Stellung im Haushalt, rechtlicher Familienstand und Arbeitsmarktstatus (Beruf und Branche) pro Gemeinde, nach Alter und Geschlecht
- **Bevölkerungsstruktur 2025**: Bevölkerung nach Gemeinde, Alter, Geschlecht und Familienstand
- **Vornamen**: Vornamen der Gesamtbevölkerung pro Gemeinde und pro Provinz (2025)
- **Familiennamen**: häufigste Familiennamen pro Provinz (2021/2022)

**(EN)** In order to capture the socio-demographic, geographic and linguistic diversity and complexity of Belgium's population, Nemotron-Personas-Belgium leveraged the following resources, all published by [Statbel](https://statbel.fgov.be/en), the Belgian statistical office:
- **[Census 2021](https://statbel.fgov.be/en/themes/census)**: educational attainment, position in the household, legal marital status, and labour-market status (occupation and industry) per commune, by age and sex
- **Population structure 2025**: population by commune, age, sex and marital status
- **First names**: first names of the total population, per commune and per province (2025)
- **Family names**: most common family names per province (2021/2022)

## Structuur van de data / Structure des données / Datenstruktur (Schema)

**(NL)** De dataset omvat 23 velden: 6 persona-velden, 16 contextvelden en een unieke identificator, zoals hieronder weergegeven. De rijke set contextvelden stelt onderzoekers in staat om specifieke persona's nauwkeurig te conditioneren en doelgericht te selecteren — een mogelijkheid die met bestaande persona-datasets moeilijk te realiseren is. De waarden in de onderstaande tabel tonen de Engelstalige editie; in elke split zijn de categorische waarden gelokaliseerd in de taal van die split (bv. `region`: Flanders / Flandre / Flandern / Vlaanderen), met als uitzondering `municipality`, dat één canonieke naamvorm aanhoudt.

**(FR)** Le jeu de données comprend 23 champs : 6 champs de persona, 16 champs contextuels et un identifiant unique, comme illustré ci-dessous. L'ensemble riche d'attributs contextuels permet aux chercheurs de cibler et de conditionner précisément des personas spécifiques, une capacité difficile à obtenir avec les jeux de données existants. Les valeurs du tableau ci-dessous correspondent à l'édition anglaise ; dans chaque split, les valeurs catégorielles sont localisées dans la langue du split (par ex. `region` : Flanders / Flandre / Flandern / Vlaanderen), à l'exception de `municipality`, qui conserve une forme de nom canonique unique.

**(DE)** Der Datensatz umfasst 23 Felder: 6 Persona-Felder, 16 Kontextfelder und einen eindeutigen Identifikator, wie unten dargestellt. Der reichhaltige Satz an Kontextattributen ermöglicht es Forschenden, spezifische Personas präzise zu konditionieren und gezielt auszuwählen — eine Fähigkeit, die mit bestehenden Persona-Datensätzen schwer zu erreichen ist. Die Werte in der untenstehenden Tabelle entsprechen der englischen Ausgabe; in jedem Split sind die kategorialen Werte in die Sprache des Splits lokalisiert (z. B. `region`: Flanders / Flandre / Flandern / Vlaanderen), mit Ausnahme von `municipality`, das eine einzige kanonische Namensform beibehält.

**(EN)** The dataset includes 23 fields, comprising 6 persona fields, 16 contextual fields, and a unique identifier, as shown below. The rich set of contextual attributes enables researchers to precisely condition and target specific personas, a capability that is difficult to achieve with existing persona datasets. The values in the table below show the English edition; in each split, categorical values are localized into that split's language (e.g., `region`: Flanders / Flandre / Flandern / Vlaanderen), with the exception of `municipality`, which keeps a single canonical name form.

| Field | Type | Description |
|-------|------|-------------|
| uuid | string | Globally unique identifier |
| professional_persona | string | Professional persona capturing primary field of work, key professional skills, traits and behavior |
| sports_persona | string | Sports persona describing athletic interests, sport team affiliations, and approach to fitness and exercise |
| arts_persona | string | Arts persona characterizing engagement with creative expression and how the arts shape their identity |
| travel_persona | string | Travel persona capturing travel interests and style |
| culinary_persona | string | Culinary persona describing food/cuisine preferences, cooking skill level, and approach to dining experiences |
| persona | string | A concise general-purpose persona capturing the essence of a person's perspective and approach to life |
| cultural_background | string | Description of the person's cultural background |
| skills_and_expertise | string | Professional and personal skills in narrative format |
| skills_and_expertise_list | string | List of skills and areas of expertise (JSON-encoded list) |
| hobbies_and_interests | string | Personal interests and recreational activities in narrative format |
| hobbies_and_interests_list | string | List of hobbies and personal interests (JSON-encoded list) |
| career_goals_and_ambitions | string | Professional aspirations and long-term career objectives |
| sex | string | Sex (Female, Male) |
| age | integer | Age in years (18–99) |
| marital_status | string | Legal marital status: Never married, Partnered, Divorced, Widowed |
| household_type | string | Household position/type: Living alone, Partnered couple, Cohabiting partner, Single parent, Child of couple, Child of single parent, Outside nucleus, Institutional |
| education_level | string | Highest level of education completed: Primary or none, Lower secondary, Upper secondary, Higher education, Still in education, Not stated |
| occupation | string | Occupation category (12): ISCO major groups (e.g., Managers, Professionals, Technicians, Clerical, Services & sales, Skilled agricultural, Craft & trades, Plant & machine op., Elementary occ.) plus Student, Retired and Unemployed |
| industry | string | Industry / economic activity (24): NACE sections (e.g., Manufacturing, Construction, Finance & insurance, Health & social, Education, Wholesale & retail) plus Student, Retired and Unemployed |
| municipality | string | Municipality (commune) of residence — the smallest administrative division of Belgium (one of 581) |
| region | string | Region of residence (Flanders, Brussels, Wallonia) |
| country | string | Country of residence (Belgium) |

## Aantal velden en tokens / Nombre de champs et de tokens / Anzahl der Felder und Tokens (Field & Token Counts)

**(NL)** 1,9 miljard tokens (867 miljoen persona-tokens) over de vier taaledities, verdeeld over 1,2M persona-records (300.000 per split) en 22 kolommen, exclusief de unieke identificator. De data dekt alle 581 gemeenten van België.

**(FR)** 1,9 milliard de tokens (867 millions de tokens de personas) sur les quatre éditions linguistiques, répartis sur 1,2M d'enregistrements de personas (300 000 par split) et 22 colonnes, hors identifiant unique. Les données couvrent l'ensemble des 581 communes de Belgique.

**(DE)** 1,9 Milliarden Tokens (867 Millionen Persona-Tokens) über die vier Sprachausgaben, verteilt auf 1,2 Mio. Persona-Datensätze (300.000 pro Split) und 22 Spalten, ohne den eindeutigen Identifikator. Die Daten decken alle 581 Gemeinden Belgiens ab.

**(EN)** 1.9B tokens (867M persona tokens) across the four language editions, spanning 1.2M persona-records (300,000 per split) and 22 columns, excluding the globally unique identifier. The data provides comprehensive coverage across all 581 communes of Belgium.

<center>
  <img src="images/nemotron_personas_belgium_field_stats.png" width="400px">
</center>

# Beschrijving en kwaliteitsbeoordeling / Description et évaluation de la qualité / Beschreibung und Qualitätsbewertung (Dataset Description & Quality Assessment)

**(NL)** De onderstaande analyse geeft een opsplitsing volgens verschillende assen van de dataset om de ingebouwde diversiteit en de complexiteit van de dataverdelingen te benadrukken.

**(FR)** L'analyse ci-dessous fournit une ventilation selon plusieurs axes du jeu de données afin de souligner la diversité intégrée et la complexité des distributions des données.

**(DE)** Die nachstehende Analyse bietet eine Aufschlüsselung des Datensatzes entlang verschiedener Achsen, um die eingebaute Vielfalt und die Komplexität der Datenverteilungen hervorzuheben.

**(EN)** The analysis below provides a breakdown across various axes of the dataset to emphasize the built-in diversity and pattern complexity of data.

## Namen / Noms / Namen (Names)

**(NL)** Aangezien de focus van deze dataset op persona's ligt, worden namen niet als afzonderlijke velden aangeleverd. Wel wordt de persona-generatie doordrongen van 28.037 unieke voornamen en 9.529 unieke familienamen uit de officiële naamstatistieken van Statbel. Een uitdaging bij het construeren van naamverdelingen is dat het naamgebruik in België sterk varieert per taalgebied en per herkomstgroep. Om dit aan te pakken werden taalwaarschijnlijkheden P(taal | naam) afgeleid uit de geografische spreiding van elke naam over de provincies en gemeenten — waarbij gemeentelijke data de Duitstalige Gemeenschap, de faciliteitengemeenten en Brussel beter differentiëren, die op provincieniveau niet te onderscheiden zijn. Daarnaast werden namen geclassificeerd in 16 culturele-herkomstcategorieën en werd een transitiematrix P(voornaamherkomst | familienaamherkomst) toegepast, samen met regionale priors, om realistische culturele en generationele patronen te vatten — van Vlaamse en Waalse namen tot namen van Maghrebijnse, Turkse, Italiaanse, Congolese en andere herkomst. De individuele naamvelden worden niet in de uiteindelijke dataset blootgesteld, om het risico op memorisatie te verkleinen en heridentificatie te voorkomen.

**(FR)** Le jeu de données étant centré sur les personas, les noms ne sont pas fournis en tant que champs dédiés. Cependant, la génération des personas est imprégnée de 28 037 prénoms uniques et 9 529 noms de famille uniques issus des statistiques officielles de noms de Statbel. L'un des défis dans la construction de distributions de noms est que l'usage des noms en Belgique varie fortement selon la région linguistique et l'origine. Pour y remédier, des probabilités linguistiques P(langue | nom) ont été dérivées de la répartition géographique de chaque nom à travers les provinces et communes — les données communales permettant de modéliser la Communauté germanophone, les communes à facilités et Bruxelles, indiscernables au niveau provincial. En outre, les noms ont été classés en 16 catégories d'origine culturelle et une matrice de transition P(origine du prénom | origine du nom de famille) a été appliquée, avec des distributions a priori régionales, afin de capturer des schémas culturels et générationnels réalistes — des noms flamands et wallons aux noms d'origine maghrébine, turque, italienne, congolaise et autres. Les champs de noms individuels ne sont pas exposés dans le jeu de données final, afin de réduire le risque de mémorisation et de prévenir la réidentification.

**(DE)** Da der Fokus dieses Datensatzes auf Personas liegt, werden Namen nicht als eigene Felder bereitgestellt. Die Persona-Generierung ist jedoch von 28.037 einzigartigen Vornamen und 9.529 einzigartigen Familiennamen aus den offiziellen Namensstatistiken von Statbel durchdrungen. Eine Herausforderung beim Aufbau von Namensverteilungen besteht darin, dass der Namensgebrauch in Belgien stark nach Sprachgebiet und Herkunftsgruppe variiert. Um dem zu begegnen, wurden Sprachwahrscheinlichkeiten P(Sprache | Name) aus der geografischen Verteilung jedes Namens über Provinzen und Gemeinden abgeleitet — wobei die gemeindlichen Daten die Deutschsprachige Gemeinschaft, die Fazilitätengemeinden und Brüssel besser unterscheiden, die auf Provinzebene nicht zu trennen sind. Darüber hinaus wurden die Namen in 16 kulturelle Herkunftskategorien eingeteilt und eine Übergangsmatrix P(Vornamensherkunft | Familiennamensherkunft) zusammen mit regionalen Priors angewandt, um realistische kulturelle und generationelle Muster abzubilden — von flämischen und wallonischen Namen bis zu Namen maghrebinischer, türkischer, italienischer, kongolesischer und anderer Herkunft. Die einzelnen Namensfelder werden im endgültigen Datensatz nicht offengelegt, um das Memorisierungsrisiko zu verringern und eine Re-Identifizierung zu verhindern.

**(EN)** Since the focus of this dataset is on personas, names aren't provided as dedicated fields. However, infused into persona generation are 28,037 unique first names and 9,529 unique family names obtained from Statbel's official name statistics. One challenge in constructing name distributions is that name usage in Belgium varies strongly by language area and by heritage group. To address this, language probabilities P(language | name) were derived from each name's geographic distribution across provinces and communes — with commune-level data resolving the German-speaking Community, the facility communes and Brussels, which cannot be distinguished at province level. In addition, names were classified into 16 cultural-heritage categories and a transition matrix P(first-name heritage | surname heritage) was applied, together with regional priors, to capture realistic cultural and generational patterns — from Flemish and Walloon names to names of Maghrebi, Turkish, Italian, Congolese and other heritage. Individual name fields are not exposed in the final dataset to reduce memorization risk and prevent re-identification.

## Taalverdeling / Distribution linguistique / Sprachverteilung (Language Distribution)

**(NL)** De hoofdtaal van elke persona wordt bepaald door de officiële taal van de woongemeente, de taalwaarschijnlijkheden van de naam en de culturele herkomst. Het resultaat weerspiegelt de Belgische taalrealiteit: 58% Nederlandstalige, 39% Franstalige en 1% Duitstalige persona's, plus 2% persona's met een andere thuistaal. In plaats van een afzonderlijk taalveld op te slaan, wordt elke persona volledig vertaald aangeleverd in alle vier de talen (de splits `nl_BE`, `fr_BE`, `de_BE` en `en_BE`). De kaart van de taalgebieden toont het Nederlandse taalgebied in het noorden, het Franse taalgebied in het zuiden, het tweetalige Brussels Hoofdstedelijk Gewest en het Duitse taalgebied (de Oostkantons) in het oosten, inclusief de faciliteitengemeenten langs de taalgrens.

**(FR)** La langue principale de chaque persona est déterminée par la langue officielle de la commune de résidence, les probabilités linguistiques du nom et l'origine culturelle. Le résultat reflète la réalité linguistique belge : 58 % de personas néerlandophones, 39 % francophones et 1 % germanophones, plus 2 % de personas ayant une autre langue maternelle. Plutôt que de stocker un champ de langue distinct, chaque persona est fourni intégralement traduit dans les quatre langues (les splits `nl_BE`, `fr_BE`, `de_BE` et `en_BE`). La carte des régions linguistiques montre la région de langue néerlandaise au nord, la région de langue française au sud, la Région bilingue de Bruxelles-Capitale et la région de langue allemande (les cantons de l'Est) à l'est, y compris les communes à facilités le long de la frontière linguistique.

**(DE)** Die Hauptsprache jeder Persona wird durch die Amtssprache der Wohngemeinde, die Sprachwahrscheinlichkeiten des Namens und die kulturelle Herkunft bestimmt. Das Ergebnis spiegelt die belgische Sprachrealität wider: 58 % niederländischsprachige, 39 % französischsprachige und 1 % deutschsprachige Personas sowie 2 % Personas mit einer anderen Muttersprache. Anstatt ein separates Sprachfeld zu speichern, wird jede Persona vollständig übersetzt in allen vier Sprachen bereitgestellt (die Splits `nl_BE`, `fr_BE`, `de_BE` und `en_BE`). Die Karte der Sprachgebiete zeigt das niederländische Sprachgebiet im Norden, das französische Sprachgebiet im Süden, die zweisprachige Region Brüssel-Hauptstadt und das deutsche Sprachgebiet (die Ostkantone) im Osten, einschließlich der Fazilitätengemeinden entlang der Sprachgrenze.

**(EN)** Each persona's primary language is determined by the official language of its commune of residence, the language probabilities of its name, and its cultural heritage. The result mirrors Belgium's linguistic reality: 58% Dutch-speaking, 39% French-speaking and 1% German-speaking personas, plus 2% of personas with another home language. Rather than storing a separate language field, every persona is delivered fully translated into all four languages (the `nl_BE`, `fr_BE`, `de_BE` and `en_BE` splits). The language-area map shows the Dutch language area in the north, the French language area in the south, the bilingual Brussels-Capital Region, and the German language area (the East Cantons) in the east, including the facility communes along the language border.

<center>
  <img src="images/nemotron_personas_belgium_language_map.png" width="600px">
</center>

## Leeftijdsverdeling / Distribution par âge / Altersverteilung (Age Distribution)

**(NL)** De persona's zijn beperkt tot volwassenen (18+), met de overgrote meerderheid van de bevolking tussen 20 en 65 jaar. De leeftijdsverdeling van Nemotron-Personas-Belgium weerspiegelt de reële demografische structuur van het land, met leeftijden tot en met 99 jaar. Na 70 jaar nemen de aantallen geleidelijk af, al blijven ouderen en hoogbejaarden zichtbaar vertegenwoordigd. De aantallen mannen en vrouwen blijven vergelijkbaar tijdens de actieve leeftijd, terwijl vrouwen iets sterker vertegenwoordigd zijn in de oudste leeftijdsgroepen, wat de hogere levensverwachting van vrouwen weerspiegelt.

**(FR)** Les personas sont limités aux adultes (18+), la majorité de la population se concentrant entre 20 et 65 ans. La distribution par âge de Nemotron-Personas-Belgium reflète la structure démographique réelle du pays, avec des âges allant jusqu'à 99 ans. Après 70 ans, les effectifs diminuent régulièrement, et les personnes âgées et très âgées restent représentées. Les effectifs masculins et féminins restent comparables durant la vie active, tandis que la représentation féminine devient légèrement plus importante dans les tranches d'âge supérieures, reflétant la plus grande longévité des femmes.

**(DE)** Die Personas sind auf Erwachsene (18+) beschränkt, wobei der Großteil der Bevölkerung zwischen 20 und 65 Jahren liegt. Die Altersverteilung von Nemotron-Personas-Belgium spiegelt die reale demografische Struktur des Landes wider, mit Altersangaben bis 99 Jahre. Nach dem 70. Lebensjahr nehmen die Zahlen stetig ab, ältere und hochbetagte Menschen bleiben jedoch sichtbar vertreten. Die Zahlen von Männern und Frauen bleiben im erwerbsfähigen Alter vergleichbar, während Frauen in den ältesten Altersgruppen etwas stärker vertreten sind, was die höhere Lebenserwartung von Frauen widerspiegelt.

**(EN)** Personas are limited to adults (18+), with the bulk of the population concentrated between 20–65 years. The age distribution of Nemotron-Personas-Belgium mirrors the country's real demographic structure, with ages up to 99. Note that after age 70, counts decline steadily, though the elderly remain visibly represented in the data. Male and female counts remain comparable through midlife, while female representation becomes slightly more prominent in older age groups, reflecting higher female longevity.

<center>
  <img src="images/nemotron_personas_belgium_age_distribution.png" width="600px">
</center>

## Burgerlijke staat per leeftijdsgroep / Situation matrimoniale par tranche d'âge / Familienstand nach Altersgruppe (Marital Status by Age Group)

**(NL)** De heatmap toont leeftijdsgenormaliseerde verhoudingen van de burgerlijke staat in België, op basis van de wettelijke burgerlijke staat uit de Census 2021. Personen tussen 18 en 24 jaar zijn overwegend nooit gehuwd; het aandeel partnerschappen neemt snel toe vanaf de dertig en blijft dominant tot op hoge leeftijd. Het aandeel verweduwde personen stijgt sterk vanaf 75 jaar en wordt dominant in de oudste cohorten. Echtscheiding blijft een minderheidsstatus op alle leeftijden, met een bescheiden vertegenwoordiging vanaf de middelbare leeftijd.

**(FR)** La carte thermique montre les proportions normalisées par âge de l'état civil en Belgique, sur la base de l'état civil légal du Census 2021. Les individus âgés de 18 à 24 ans ne se sont majoritairement jamais mariés ; la part des personnes en couple augmente rapidement à partir de la trentaine et reste dominante jusqu'à un âge avancé. La proportion de personnes veuves augmente fortement à partir de 75 ans, devenant dominante dans les cohortes les plus âgées. Le divorce reste un statut minoritaire à tous les âges, avec une représentation modeste à partir de l'âge adulte moyen.

**(DE)** Die Heatmap zeigt altersnormierte Anteile des Familienstands in Belgien, basierend auf dem rechtlichen Familienstand aus dem Census 2021. Personen zwischen 18 und 24 Jahren sind überwiegend nie verheiratet; der Anteil der Partnerschaften steigt ab den Dreißigern rasch an und bleibt bis ins hohe Alter dominant. Der Anteil verwitweter Personen steigt ab 75 Jahren stark an und wird in den ältesten Kohorten dominant. Scheidung bleibt in allen Altersgruppen ein Minderheitsstatus, mit einer bescheidenen Vertretung ab dem mittleren Erwachsenenalter.

**(EN)** The heatmap shows age-normalized proportions of marital status in Belgium, based on legal civil status from the 2021 Census. Individuals aged 18–24 are predominantly never-married, with partnership rates increasing rapidly from the 30s and remaining the dominant status into old age. The proportion of widowed individuals rises sharply from 75+, becoming dominant in the oldest cohorts. Divorce remains a minority status across all ages, with modest representation beginning in mid-adulthood.

<center>
  <img src="images/nemotron_personas_belgium_marital_status_distribution.png" width="600px">
</center>

## Gezinssamenstelling per leeftijdsgroep / Type de ménage par tranche d'âge / Haushaltstyp nach Altersgruppe (Household Type by Age Group)

**(NL)** De heatmap toont leeftijdsgenormaliseerde verhoudingen van gezinstypes in België, op basis van de positie in het huishouden uit de Census 2021. Jongvolwassenen wonen vaak nog bij hun ouders of alleen, terwijl samenwonen met een partner (al dan niet gehuwd) het meest voorkomende gezinstype wordt van eind de twintig tot de vijftig. Vanaf ongeveer 55 jaar winnen koppels zonder inwonende kinderen aan belang, en in de oudste cohorten worden eenpersoonshuishoudens en institutionele huishoudens opnieuw dominant. De burgerlijke staat en het gezinstype worden gezamenlijk gemodelleerd, zodat onmogelijke combinaties (bv. alleenwonend én tegelijkertijd samenwonend met een partner) worden uitgesloten.

**(FR)** La carte thermique montre les proportions normalisées par âge des types de ménages en Belgique, sur la base de la position dans le ménage du Census 2021. Les jeunes adultes vivent souvent encore chez leurs parents ou seuls, tandis que la vie en couple (marié ou non) devient le type de ménage le plus courant de la fin de la vingtaine jusqu'à la cinquantaine. À partir d'environ 55 ans, les couples sans enfants au foyer gagnent en prévalence, et dans les cohortes les plus âgées, les ménages d'une seule personne et les ménages institutionnels redeviennent dominants. L'état civil et le type de ménage sont modélisés conjointement, ce qui exclut les combinaisons impossibles (par ex. vivre seul et en couple cohabitant).

**(DE)** Die Heatmap zeigt altersnormierte Anteile der Haushaltstypen in Belgien, basierend auf der Stellung im Haushalt aus dem Census 2021. Junge Erwachsene leben oft noch bei ihren Eltern oder allein, während das Zusammenleben mit einem Partner (verheiratet oder nicht) von Ende zwanzig bis fünfzig der häufigste Haushaltstyp wird. Ab etwa 55 Jahren gewinnen Paare ohne im Haushalt lebende Kinder an Bedeutung, und in den ältesten Kohorten werden Einpersonenhaushalte und institutionelle Haushalte wieder dominant. Familienstand und Haushaltstyp werden gemeinsam modelliert, sodass unmögliche Kombinationen (z. B. allein leben und gleichzeitig mit einem Partner zusammenwohnen) ausgeschlossen werden.

**(EN)** The heatmap shows age-normalized proportions of household types in Belgium, based on position in the household from the 2021 Census. Young adults often still live with their parents or alone, while living with a partner (married or cohabiting) becomes the most common household type from the late 20s to the 50s. From about age 55 onward, couples without resident children grow in prevalence, and in the oldest cohorts single-person and institutional households again become dominant. Marital status and household type are modeled jointly, ruling out impossible combinations (e.g., living alone while cohabiting with a partner).

<center>
  <img src="images/nemotron_personas_belgium_household_type_distribution.png" width="600px">
</center>

## Opleidingsniveau per leeftijdsgroep / Niveau d'éducation par tranche d'âge / Bildungsniveau nach Altersgruppe (Education Level by Age Group)

**(NL)** Nemotron-Personas-Belgium weerspiegelt ook de onderwijssamenstelling van het land, op basis van het hoogst behaalde diploma uit de Census 2021. Jongere cohorten behalen vaker een diploma hoger onderwijs of hoger secundair onderwijs, terwijl oudere cohorten vaker geen diploma of enkel een getuigschrift lager onderwijs hebben. Jongvolwassenen kunnen bovendien nog in opleiding zijn, wat als een afzonderlijke categorie wordt gemodelleerd; een kleine categorie "niet vermeld" vangt ontbrekende opgaven op.

**(FR)** Nemotron-Personas-Belgium reflète également la composition éducative du pays, sur la base du diplôme le plus élevé obtenu du Census 2021. Les cohortes plus jeunes sont plus susceptibles de détenir un diplôme de l'enseignement supérieur ou du secondaire supérieur, tandis que les cohortes plus âgées sont plus fréquemment sans diplôme ou limitées à un certificat de l'enseignement primaire. Les jeunes adultes peuvent en outre être encore en cours d'études, ce qui est modélisé comme une catégorie distincte ; une petite catégorie « non précisé » capture les déclarations manquantes.

**(DE)** Nemotron-Personas-Belgium spiegelt auch die Bildungszusammensetzung des Landes wider, basierend auf dem höchsten erreichten Abschluss aus dem Census 2021. Jüngere Kohorten verfügen häufiger über einen Hochschul- oder oberen Sekundarabschluss, während ältere Kohorten häufiger ohne Abschluss sind oder nur über ein Primarschulzeugnis verfügen. Junge Erwachsene können sich zudem noch in Ausbildung befinden, was als eigene Kategorie modelliert wird; eine kleine Kategorie „nicht angegeben" erfasst fehlende Angaben.

**(EN)** Nemotron-Personas-Belgium also mirrors the country's educational composition, based on highest diploma obtained from the 2021 Census. Younger cohorts are more likely to hold tertiary or upper-secondary qualifications, while older cohorts are more frequently without a diploma or limited to primary certification. Young adults may additionally still be in education, which is modeled as a separate category; a small "not stated" category captures missing responses.

<center>
  <img src="images/nemotron_personas_belgium_education_distribution.png" width="600px">
</center>

## Geografische variaties in opleidingsniveau / Variations géographiques du niveau d'éducation / Geografische Unterschiede im Bildungsniveau (Geographic Intricacies of Education Attainment)

**(NL)** Deze doorsnede van de dataset illustreert hoe geografie het opleidingsniveau — en bijgevolg de persona-beschrijvingen — beïnvloedt. De choropletenkaart toont het aandeel inwoners (25+) met een diploma hoger onderwijs per gemeente en onthult uitgesproken ruimtelijke variatie: hoge concentraties rond Brussel en de universiteitssteden (o.a. Leuven, Gent, Louvain-la-Neuve), tegenover lagere aandelen in voormalige industriële gebieden en landelijke gemeenten.

**(FR)** Cette coupe de notre jeu de données illustre comment la géographie influence l'éducation et, par conséquent, les descriptions de personas. La carte choroplèthe montre la proportion de résidents (25+) titulaires d'un diplôme de l'enseignement supérieur par commune, révélant des variations spatiales marquées : de fortes concentrations autour de Bruxelles et des villes universitaires (Louvain, Gand, Louvain-la-Neuve, entre autres), contre des proportions plus faibles dans les anciens bassins industriels et les communes rurales.

**(DE)** Dieser Ausschnitt des Datensatzes veranschaulicht, wie die Geografie das Bildungsniveau — und damit die Persona-Beschreibungen — beeinflusst. Die Choroplethenkarte zeigt den Anteil der Einwohner (25+) mit einem Hochschulabschluss pro Gemeinde und offenbart ausgeprägte räumliche Unterschiede: hohe Konzentrationen rund um Brüssel und die Universitätsstädte (u. a. Löwen, Gent, Louvain-la-Neuve) gegenüber geringeren Anteilen in ehemaligen Industriegebieten und ländlichen Gemeinden.

**(EN)** This slice of our dataset demonstrates how geography informs education and therefore persona descriptions. The choropleth map shows the share of residents (25+) with tertiary degrees by commune, revealing marked spatial variation in higher educational attainment: high concentrations around Brussels and the university cities (Leuven, Ghent, Louvain-la-Neuve, among others), versus lower shares in former industrial basins and rural communes.

<center>
  <img src="images/nemotron_personas_belgium_education_map.png" width="600px">
</center>

## Beroeps- en sectorcategorieën / Catégories de profession et de secteur / Berufs- und Branchenkategorien (Occupational & Industry Categories)

**(NL)** De dataset bevat zowel een veld `occupation` (12 categorieën: de ISCO-hoofdgroepen — managers, professionals, technici, administratief personeel, diensten en verkoop, geschoolde landbouw, ambacht en techniek, machinebedieners, elementaire beroepen — aangevuld met Student, Gepensioneerd en Werkloos) als een veld `industry` (24 categorieën: de NACE-economische-activiteitssecties — bv. industrie, bouw, financiën en verzekeringen, gezondheid en welzijn, onderwijs, groot- en kleinhandel — aangevuld met Student, Gepensioneerd en Werkloos). Samen leggen ze zowel de rol die iemand uitoefent als de sector waarin die actief is vast, verankerd in de Belgische census- en arbeidsmarktstatistieken.

**(FR)** Le jeu de données contient à la fois un champ `occupation` (12 catégories : les grands groupes ISCO — cadres, professions intellectuelles, techniciens, personnel administratif, services et vente, agriculture qualifiée, artisanat et métiers, opérateurs de machines, professions élémentaires — complétés par Étudiant, Retraité et Sans emploi) et un champ `industry` (24 catégories : les sections d'activité économique NACE — par ex. industrie manufacturière, construction, finance et assurance, santé et action sociale, éducation, commerce de gros et de détail — complétées par Étudiant, Retraité et Sans emploi). Ensemble, ils capturent à la fois le rôle exercé par une personne et le secteur dans lequel elle travaille, ancrés dans les statistiques belges du recensement et du marché du travail.

**(DE)** Der Datensatz enthält sowohl ein Feld `occupation` (12 Kategorien: die ISCO-Hauptgruppen — Führungskräfte, akademische Berufe, Techniker, Bürokräfte, Dienstleistungen und Verkauf, qualifizierte Landwirtschaft, Handwerk und verwandte Berufe, Anlagen- und Maschinenbediener, Hilfsarbeitskräfte — ergänzt um Student, Rentner und Arbeitslos) als auch ein Feld `industry` (24 Kategorien: die NACE-Wirtschaftszweigabschnitte — z. B. verarbeitendes Gewerbe, Bau, Finanzen und Versicherungen, Gesundheit und Soziales, Bildung, Groß- und Einzelhandel — ergänzt um Student, Rentner und Arbeitslos). Zusammen erfassen sie sowohl die ausgeübte Rolle als auch die Branche, in der eine Person tätig ist, verankert in den belgischen Zensus- und Arbeitsmarktstatistiken.

**(EN)** The dataset includes both an `occupation` field (12 categories: the ISCO major groups — Managers, Professionals, Technicians, Clerical, Services & sales, Skilled agricultural, Craft & trades, Plant & machine operators, Elementary occupations — plus Student, Retired and Unemployed) and an `industry` field (24 categories: the NACE economic-activity sections — e.g., Manufacturing, Construction, Finance & insurance, Health & social, Education, Wholesale & retail — plus Student, Retired and Unemployed). Together they capture both the role a person performs and the sector they work in, grounded in Belgian census and labour statistics.

<center>
  <img src="images/nemotron_personas_belgium_occupation.png" width="600px">
</center>

<center>
  <img src="images/nemotron_personas_belgium_industry_map.png" width="600px">
</center>

# Hoe te gebruiken / Comment l'utiliser / Verwendung (How to use it)

**(NL)** U kunt de dataset laden met de volgende regels code. Elke taaleditie is een aparte split van dezelfde 300.000 persona's.

**(FR)** Vous pouvez charger le jeu de données avec les lignes de code suivantes. Chaque édition linguistique est un split distinct des mêmes 300 000 personas.

**(DE)** Sie können den Datensatz mit den folgenden Codezeilen laden. Jede Sprachausgabe ist ein eigener Split derselben 300.000 Personas.

**(EN)** You can load the dataset with the following lines of code. Each language edition is a separate split of the same 300,000 personas.

```python
from datasets import load_dataset

# Each language edition is a separate split of the same 300K personas
ds_nl = load_dataset("nvidia/Nemotron-Personas-Belgium", split="nl_BE")  # Dutch
ds_fr = load_dataset("nvidia/Nemotron-Personas-Belgium", split="fr_BE")  # French
ds_de = load_dataset("nvidia/Nemotron-Personas-Belgium", split="de_BE")  # German
ds_en = load_dataset("nvidia/Nemotron-Personas-Belgium", split="en_BE")  # English
```

# Karakterisering van de dataset / Caractérisation du jeu de données / Charakterisierung des Datensatzes (Dataset Characterization)

## Methode van dataverzameling / Méthode de collecte des données / Methode der Datenerhebung (Data Collection Method)

**(NL)** Hybride: menselijk, synthetisch, geautomatiseerd

**(FR)** Hybride : humaine, synthétique, automatisée

**(DE)** Hybrid: menschlich, synthetisch, automatisiert

**(EN)** Hybrid: Human, Synthetic, Automated

## Etiketteringsmethode / Méthode d'étiquetage / Kennzeichnungsmethode (Labeling Method)

**(NL)** Niet van toepassing

**(FR)** Non applicable

**(DE)** Nicht zutreffend

**(EN)** Not Applicable

## Dataformaat / Format du jeu de données / Datenformat (Dataset Format)

**(NL)** Tekstvelden en gehele getallen. De volledige structuur is te vinden in de sectie "Structuur van de data (Schema)".

**(FR)** Chaînes de caractères et nombres entiers. La structure complète est fournie dans la section « Structure des données (Schema) ».

**(DE)** Zeichenketten und ganze Zahlen. Die vollständige Struktur ist im Abschnitt „Datenstruktur (Schema)" zu finden.

**(EN)** Strings and integers. The full data schema is provided in the "Schema" section.

## Kwantificering / Quantification du jeu de données / Quantifizierung (Dataset Quantification)

**(NL)**
- Aantal records: 4 splits × 300.000 records (1,2M records in totaal; 1,8M persona's)
- Aantal tokens: 1,9 miljard in totaal (867 miljoen persona-tokens)
- Totale opslag: 4,0 GB (Parquet)

**(FR)**
- Nombre d'enregistrements : 4 splits × 300 000 enregistrements (1,2M d'enregistrements au total ; 1,8M de personas)
- Nombre de tokens : 1,9 milliard au total (867 millions de tokens de personas)
- Stockage total : 4,0 Go (Parquet)

**(DE)**
- Anzahl der Datensätze: 4 Splits × 300.000 Datensätze (1,2 Mio. Datensätze insgesamt; 1,8 Mio. Personas)
- Anzahl der Tokens: 1,9 Milliarden insgesamt (867 Millionen Persona-Tokens)
- Gesamtspeicher: 4,0 GB (Parquet)

**(EN)**
- Record counts: 4 splits × 300,000 records (1.2M records total; 1.8M personas)
- Token counts: 1.9B total (867M persona tokens)
- Total data storage: 4.0 GB (Parquet)

# Ethische overwegingen / Considérations éthiques / Ethische Erwägungen (Ethical Considerations)

**(NL)** NVIDIA is ervan overtuigd dat [betrouwbare AI](https://www.nvidia.com/en-us/ai-data-science/trustworthy-ai/) een gedeelde verantwoordelijkheid is en heeft beleidsrichtlijnen en procedures opgesteld om de ontwikkeling van een breed scala aan AI-toepassingen mogelijk te maken. Ontwikkelaars dienen met hun interne ontwikkelingsteams samen te werken om ervoor te zorgen dat deze dataset voldoet aan de vereisten van de betrokken sector en het gebruiksscenario, en rekening houdt met onvoorzien misbruik van het product.

Deze dataset bevat geen persoonlijk identificeerbare informatie. Hoewel reële verdelingen van leeftijden, namen en beroepen uit officiële openbare bronnen worden gebruikt, is niets gekoppeld aan een echte persoon, levend of overleden. Elke persona is volledig synthetisch van opzet en namen worden niet als afzonderlijke velden blootgesteld.

Bekende beperkingen voor deze publicatie zijn onder meer: de niet-Engelse edities (en de "andere"-thuistalen, weergegeven via vertaling) zijn machinaal vertaald en de vertaalkwaliteit kan variëren; Duitstalige persona's vormen slechts 1% van de hoofdtalen en de Duitstalige Gemeenschap is klein; gemeentenamen worden in één canonieke vorm bewaard in plaats van per taal gelokaliseerd; culturele herkomst/etniciteit en inkomen worden niet als velden blootgesteld; religie wordt in deze versie niet gemodelleerd; en enkele noodzakelijke onafhankelijkheidsaannames blijven gelden gezien de beschikbaarheid van data en een beheersbare modelcomplexiteit.

Meld kwaliteits-, risico- of veiligheidskwetsbaarheden of zorgen over NVIDIA AI [hier](https://www.nvidia.com/en-us/support/submit-security-vulnerability/).

**(FR)** NVIDIA est convaincu que l'[IA de confiance](https://www.nvidia.com/en-us/ai-data-science/trustworthy-ai/) est une responsabilité partagée et a mis en place des politiques et des pratiques pour permettre le développement d'un large éventail d'applications d'IA. Les développeurs doivent travailler avec leurs équipes de développement internes pour s'assurer que ce jeu de données répond aux exigences de l'industrie et du cas d'usage concernés, et prend en compte les utilisations imprévues du produit.

Ce jeu de données ne contient aucune information personnelle identifiable. Bien que des distributions réelles d'âges, de noms et de professions issues de sources publiques officielles soient utilisées, rien n'est lié à une personne réelle, vivante ou décédée. Chaque persona est entièrement synthétique par conception et les noms ne sont pas exposés en tant que champs dédiés.

Les limitations connues pour cette publication incluent : les éditions non anglaises (ainsi que les langues maternelles « autres », rendues par traduction) sont traduites automatiquement et la qualité de traduction peut varier ; les personas germanophones ne représentent qu'environ 1 % des langues principales et la Communauté germanophone est petite ; les noms de communes sont conservés sous une forme canonique unique plutôt que localisés par langue ; l'origine culturelle/l'ethnicité et les revenus ne sont pas exposés en tant que champs ; la religion n'est pas modélisée dans cette version ; et certaines hypothèses d'indépendance nécessaires subsistent compte tenu de la disponibilité des données et d'une complexité de modèle raisonnable.

Veuillez signaler les problèmes de qualité, de risque, les vulnérabilités de sécurité ou les préoccupations liées à l'IA NVIDIA [ici](https://www.nvidia.com/en-us/support/submit-security-vulnerability/).

**(DE)** NVIDIA ist überzeugt, dass [vertrauenswürdige KI](https://www.nvidia.com/en-us/ai-data-science/trustworthy-ai/) eine gemeinsame Verantwortung ist, und hat Richtlinien und Verfahren etabliert, um die Entwicklung einer breiten Palette von KI-Anwendungen zu ermöglichen. Entwickler sollten mit ihren internen Entwicklungsteams zusammenarbeiten, um sicherzustellen, dass dieser Datensatz die Anforderungen der jeweiligen Branche und des Anwendungsfalls erfüllt und unvorhergesehenen Produktmissbrauch berücksichtigt.

Dieser Datensatz enthält keine personenbezogenen Daten. Obwohl reale Verteilungen von Alter, Namen und Berufen aus offiziellen öffentlichen Quellen verwendet werden, ist nichts mit einer realen Person, ob lebend oder verstorben, verknüpft. Jede Persona ist von Grund auf vollständig synthetisch, und Namen werden nicht als eigene Felder offengelegt.

Bekannte Einschränkungen dieser Veröffentlichung sind unter anderem: Die nicht-englischen Ausgaben (sowie die „anderen" Muttersprachen, die per Übersetzung wiedergegeben werden) sind maschinell übersetzt, und die Übersetzungsqualität kann variieren; deutschsprachige Personas machen nur etwa 1 % der Hauptsprachen aus, und die Deutschsprachige Gemeinschaft ist klein; Gemeindenamen werden in einer einzigen kanonischen Form beibehalten, statt sprachlich lokalisiert zu werden; kulturelle Herkunft/Ethnizität und Einkommen werden nicht als Felder offengelegt; Religion wird in dieser Version nicht modelliert; und einige notwendige Unabhängigkeitsannahmen bleiben angesichts der Datenverfügbarkeit und einer vertretbaren Modellkomplexität bestehen.

Bitte melden Sie Qualitäts-, Risiko- oder Sicherheitslücken oder Bedenken zu NVIDIA-KI [hier](https://www.nvidia.com/en-us/support/submit-security-vulnerability/).

**(EN)** NVIDIA believes [Trustworthy AI](https://www.nvidia.com/en-us/ai-data-science/trustworthy-ai/) is a shared responsibility and we have established policies and practices to enable development for a wide array of AI applications. Developers should work with their internal developer teams to ensure this dataset meets requirements for the relevant industry and use case and addresses unforeseen product misuse.

This dataset contains no personally identifiable information. While real-world distributions of ages, names, and occupations from official public sources are used, nothing is tied to any real person, living or deceased. Every persona is fully synthetic by design, and names are not exposed as dedicated fields.

Known limitations documented for this release include: the non-English editions (and the "other" home languages, rendered via translation) are machine-translated and translation quality may vary; German-speaking personas make up only 1% of primary languages and the German-speaking Community is small; municipality names are kept in a single canonical form rather than localized per language; cultural heritage/ethnicity and income are not exposed as fields; religion is not modeled in this version; and some necessary independence assumptions remain given data availability and reasonable model complexity.

Please report quality, risk, security vulnerabilities or NVIDIA AI Concerns [here](https://www.nvidia.com/en-us/support/submit-security-vulnerability/).

# Citatie / Citation / Zitierung (Citation)

**(NL)** Als u deze data nuttig vindt, citeer dan:

**(FR)** Si vous trouvez ces données utiles, veuillez citer :

**(DE)** Wenn Sie diese Daten nützlich finden, zitieren Sie bitte:

**(EN)** If you find the data useful, please cite:

```
@software{nvidia/Nemotron-Personas-Belgium,
  author = {Delobelle, Pieter and Langlais, Pierre-Carl and Stasenko, Anastasia and Detrois, Yannick and Bendris, Meriem and Delfino, Benedetta and Prayaga, Shyamala and Sharabiani, Ashton and Sadeghi, Bardiya and Jennings, Will and Praveen, Kiran and Van Segbroeck, Maarten and Corneil, Dane and Meyer, Yev},
  title = {{Nemotron-Personas-Belgium: Synthetic Personas Aligned to Real-World Distributions for Belgium}},
  month = {June},
  year = {2026},
  url = {https://huggingface.co/datasets/nvidia/Nemotron-Personas-Belgium}
}
```
