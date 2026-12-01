---
license: cc-by-4.0
task_categories:
- text-generation
language:
- ja
tags:
- Synthetic
- personas
- NVIDIA
- Japanese
- datadesigner
size_categories:
- 1M<n<10M
---

## Nemotron-Personas-Finance-Japan

<center>
  <img src="images/nemotron_personas_finance_japan_approach.png" alt="Nemotron-Personas-Finance-Japan" width="400px">
  <p>
    <em>現実世界の分布に基づいた金融に特化したペルソナ生成のための複合AIアプローチ</em>
  </p>
</center>


# データセット概要 (Dataset Overview):

Nemotron-Personas-Finance-Japan は、日本における人口の多様性と豊かさを捉えることを目的とし、実世界の人口統計、地理的分布、性格特性の分布に基づいて合成的に生成されたペルソナオープンソースデータセット（CC BY 4.0）、[Nemotron-Personas-Japan](https://huggingface.co/datasets/nvidia/Nemotron-Personas-Japan) の拡張版です。本バージョンでは、プライバシー保護に特別な配慮が必要な業界の一つである金融領域で活用できるデータセットを構築することで、機微な個人情報を使用せずに、多様なモデリング、ユーザーシミュレーションに適した高品質のペルソナを提供します。

Nemotron-Personas-Finance-Japan は、AI開発者が日本の家計の金融コンテキストに沿った[ソブリンAI](https://www.nvidia.com/en-us/lp/industries/global-public-sector/sovereign-ai-technical-overview/)モデルや対話型エージェントの開発・評価を支援します。本データセットは、日本の地理的・人口統計的な実分布に加え、世帯構成、所得、資産などの分布を反映することで、多様な合成データを創出し、バイアスと [model collapse](https://medium.com/data-science/addressing-concerns-of-model-collapse-from-synthetic-data-in-ai-7cd380208d14)（他モデルの出力を無条件に学習することで生じる劣化）を低減します。Nemotron-Personas-Japanのペルソナがカバーする基本属性（年齢、地域、学歴、職業）にとどまらず、家族構成、金融資産、健康意識といった金融領域のシナリオで有用となるプロファイルを構造化しました。例えば、「地方在住の年金生活者による資産承継の相談」や「都市部共働き世帯による教育資金・住宅ローンの見直し」など、実務に即した複雑なマルチターン対話データを生成可能であり、顧客対応AIの適合性テストやレッドチーミングにおいて高精度なベンチマーク環境を提供します。

本データセットは、合成データ生成のためのエンタープライズ向け複合AIシステム [NeMo Data Designer](https://github.com/NVIDIA-NeMo/DataDesigner) を用いて作成されました。確率的グラフィカルモデル（PGM）フレームワーク [NeMo SDG-PGMs](https://github.com/NVIDIA-NeMo/SDG-PGMs)、Apache-2.0 ライセンスの [gemma-4-31B-it](https://huggingface.co/google/gemma-4-31B-it) モデル、さらに Data Designer に組み込まれた拡張可能なバリデータや評価器群を活用しています。

Nemotron-Personas-Finance-Japanは、ユーザーシミュレーションフレームワーク [NeMo User Sim](https://github.com/NVIDIA-NeMo/UserSim) とシームレスに連携するよう設計されており、実世界に整合的で多様な分布から即座にシミュレーションを実行することが可能です。

本データセットは商用・非商用を問わず利用可能です。

Nemotron-Personas-Finance-Japan is an extended edition of [Nemotron-Personas-Japan](https://huggingface.co/datasets/nvidia/Nemotron-Personas-Japan), an open-source (CC BY 4.0) dataset of synthetically-generated personas grounded in real-world demographic, geographic, and personality trait distributions in Japan to capture the diversity and richness of the population. By building a dataset tailored for the financial sector, an industry requiring exceptional privacy safeguards, this version provides high-quality personas suitable for diverse modeling and user simulation use cases without relying on sensitive personal information.

Nemotron-Personas-Finance-Japan supports AI developers in building and evaluating [Sovereign AI](https://www.nvidia.com/en-us/lp/industries/global-public-sector/sovereign-ai-technical-overview/) models and conversational agents aligned with the financial context of Japanese households. In addition to Japan's real geographic and demographic distributions, the dataset reflects distributions across household structure, income, and assets, generating diverse synthetic data that mitigates biases and reduces the risk of [model collapse](https://medium.com/data-science/addressing-concerns-of-model-collapse-from-synthetic-data-in-ai-7cd380208d14) (degradation caused by uncurated training on another model’s outputs). Moving beyond the core attributes covered in Nemotron-Personas-Japan (age, region, education, and occupation), it structures comprehensive profiles essential for financial scenarios, including family structure, financial assets, and health consciousness. For example, it enables the generation of realistic, complex multi-turn dialogue data, such as "asset succession consultations by pensioners living in regional areas" or "reviews of education funds and mortgages by urban dual-income households", providing a high-precision benchmarking environment for suitability testing and red-teaming of customer-facing AI.

Produced using [NeMo Data Designer](https://github.com/NVIDIA-NeMo/DataDesigner), an enterprise-grade compound AI system for synthetic data generation, this dataset leverages the [NeMo SDG-PGMs](https://github.com/NVIDIA-NeMo/SDG-PGMs) probabilistic graphical model (PGM) framework, the Apache-2.0-licensed gemma-4-31B-it model, and an extensible suite of validators and evaluators built into Data Designer.

Nemotron-Personas-Finance-Japan is designed to integrate seamlessly with [NeMo User Sim](https://github.com/NVIDIA-NeMo/UserSim) user simulation framework, enabling users to immediately run simulations from realistic and diverse distributions.

This dataset is ready for commercial or non-commercial uses.

## データセットに含まれないもの (What is NOT in the dataset)

ペルソナに重点を置いているため、本データセットには[NGC](https://catalog.ngc.nvidia.com/)版で利用可能な他のフィールド（氏名や合成住所など）は含まれていません。また、企業向けクライアントに関連性の高いペルソナ（例：医療）も除外されています。エンタープライズユースケースをご検討の場合は、ぜひ[こちら](https://www.nvidia.com/en-us/data-center/products/ai-enterprise/contact-sales/)までご連絡ください。

本データは実世界の分布を反映しているものの、完全に人工的に生成されたものです。氏名やペルソナ記述が実在の人物（生存・故人を問わず）に類似している場合でも、それは偶然の一致にすぎず、いかなる関連性も意図されておらず保証されるものではありません。

Given the emphasis on personas, the dataset excludes other fields available in [NGC](https://catalog.ngc.nvidia.com/), e.g., first/last names and synthetic addresses. Also excluded are personas generally of relevance to enterprise clients (e.g., healthcare). Please [reach out](https://www.nvidia.com/en-us/data-center/products/ai-enterprise/contact-sales/) to explore enterprise use-cases.

All data, while mirroring real-world distributions, is completely artificially generated. Any similarity in names or persona descriptions to actual persons, living or dead, is purely coincidental.

# データセット開発者 (Dataset Owner):

[Elith](https://www.elith.ai/) & NVIDIA Corporation

# リリース日 (Dataset Creation Date):

11/10/2026

# データバージョン (Data Versioning):  
1.0 (11/10/2026)

# ライセンス (License/Terms of Use): 

このデータセットは[Creative Commons Attribution 4.0 International License (CC-BY-4.0)](https://creativecommons.org/licenses/by/4.0/legalcode)に基づいて提供されています。

This dataset is governed by the [Creative Commons Attribution 4.0 International License (CC-BY-4.0)](https://creativecommons.org/licenses/by/4.0/legalcode).

# ユースケース (Use Case):  
日本に根差したAIの開発、LLMのトレーニング、あるいは合成データの多様性向上、ユーザーシミュレーション、データ/モデルのバイアス軽減、model collapseの低減を目指す開発者

Developers building locally grounded AI for Japan, training LLMs and/or looking to improve diversity of synthetically generated data, user simulation, mitigate data/model biases, and reduce the risk of model collapse.

# 想定される利用方法 (Intended Usage):

Nemotron-Personas-Finance-Japan データセット は、オープンモデルを継続的に改善し、最先端技術をさらに前進させるためにコミュニティで活用されることを目的としています。データはあらゆるモデルの学習に自由に利用することができます。私たちはオープンソースコミュニティからのフィードバックを歓迎するとともに、開発者、研究者、データ愛好者の皆様に本データセットを探求し、その上に新たな成果を築いていただくことを期待しています。

Nemotron-Personas-Finance-Japan データセットは、日本の国勢調査における自己申告の人口統計データ分布に基づいて構築されています。そのため、本データセットの主な目的は、既存のペルソナ・データセットを用いた合成データ生成において不足しているデータや潜在的なバイアスを補正し、日本に根ざしたAIの開発を支援することにあります。日本の人口構成に忠実で多様性を高めたデータを提供しているものの、利用可能なデータの制約やモデルの合理的な複雑性により、限界が存在します。これにより、いくつかの独立性の仮定を設ける必要があります。例えば、職業は居住地（都道府県）および性別が与えられた場合、学歴とは独立していると仮定しています。同様に、日本の国勢調査からは、生物学的性別とは独立したジェンダーに関する包括的な統計は得られません。今後の課題として、データの忠実性をさらに高める取り組みに委ねています。

なお、本データセットは成人のみ（本データセットでは18歳以上）を対象としています。

The Nemotron-Personas-Finance-Japan dataset is intended to be used by the community to continue to improve open models and push the state of the art. The data may be freely used to train any model. We welcome feedback from the open-source community and invite developers, researchers, and data enthusiasts to explore the dataset and build upon it.

The Nemotron-Personas-Finance-Japan dataset is grounded in distributions of self-reported demographic data in the Japanese census. As such, its primary goal is to support locally grounded AI development by combating missing data and/or potential biases present in model training data today, especially when it comes to existing persona datasets used in synthetic data generation. Despite the improved data diversity and fidelity to Japan’s population, we are still limited by data availability and reasonable model complexity. This results in some necessary independence assumptions; for instance, that occupations are independent of education given location (prefecture) and sex. Similarly, comprehensive statistics on gender, independent of sex, are not available from the Japan Census. We leave further efforts to improve fidelity to future work.

Note that the dataset is focused on adults only (defined in this dataset as those aged 18 and older).

# データセット詳細 (Dataset Details)

本データセットには以下が含まれています。

* 日本語で記録された 100万件のレコード（1レコードあたり9つのペルソナ → 合計900万ペルソナ）  
* 50フィールド：9つのペルソナフィールドと11のペルソナ属性、公的な人口統計・労働統計に基づく30のコンテキストフィールド  
* 約15億トークン（うちペルソナ関連トークン約7.5億）  
* 人口統計・地理・資産分布・性格特性などの軸にまたがる包括的なデータ  
* 約95万件のユニークな名前  
* 日本の労働人口を反映する1,600以上の職業カテゴリ及び雇用形態、就業状況  
* プロフェッショナル、スポーツ、芸術、旅行、料理、金融、金融行動、経済面の懸念など多様なペルソナタイプ  
* 文化的背景、スキルと専門性、目標と志向、趣味や関心、世帯や経済面の背景といった自然言語のペルソナ属性

Nemotron-Personas-Finance-Japan は、日本の公的人口統計および労働統計に整合させつつ、AI トレーニングにおいて重要な領域へ拡張することを目的に設計されました。具体的には次のような点を反映しています：

* 教育：国の統計では学位レベルが大きく分類されていますが、モデルが異なる教育経路を反映できるよう、より細分化を導入しました。  
* 職業：自営業や専門職種などの追加カテゴリを取り入れ、学習に用いる職業スペクトラムを拡大しました。  
* ライフステージ：統計上はあまり表に出ない学生、退職者、失業状態といったシナリオをモデリングし、より現実的なペルソナを表現できるようにしました。  
* 家計：個人収入、消費性向に加え、世帯レベルの金融・実物資産を取り入れることで多様な経済的背景を再現できるようにしました。  
* デジタル・金融リテラシー：インターネット・スマホ利用、金融リテラシーを含めることで金融ユースケースにおける消費者像を精緻に捉えられるようにしました。

これらの拡張は公共データという強固な基盤の上に構築されており、統計的に裏付けられ、文化的に代表性を持ちつつ、合成的でプライバシー保護され、かつオープンであるペルソナを創出することを可能にしています。

The dataset contains:

* 1M records in Japanese with 9 personas/record → 9M personas total  
* 50 fields: 9 persona fields, 11 persona attributes, and 30 contextual fields grounded in official demographic and labor statistics  
* \~1.5B tokens total, including \~750M persona tokens   
* Comprehensive coverage across demographic, geographic, wealth distribution, and personality trait axes  
* \~950k unique names   
* 1,600+ occupation categories, employment types, and employment statuses  
* reflecting Japan’s workforce  
* A variety of persona types: professional, sports, arts, travel, culinary, finance, financial behavior, financial concerns  
* Natural language persona attributes: cultural background, skills & expertise, goals & ambitions, hobbies & interests, household and financial Background.

Nemotron-Personas-Finance-Japan was designed to align with Japan’s official demographic and labor statistics, while extending them into areas important for AI training. In practice, this meant:

* Education: Where degree levels are grouped in national statistics, we introduced finer distinctions so models can reflect different educational pathways.  
* Occupations: We incorporated additional categories (such as business owners and specialized trades) to broaden the occupational spectrum used in training.  
* Life Stages: We included student, retirement, and unemployment status information which are important for realistic personas.  
* Household Finances: Incorporated household-level financial and real assets alongside individual income and spending propensity to replicate a wide range of economic backgrounds.  
* Digital & Financial Literacy: Included internet/smartphone usage and financial literacy to precisely capture consumer personas across financial use cases.


These extensions build on a strong foundation of public data, helping create personas that are both statistically grounded and culturally representative, while remaining synthetic, privacy-preserving, and open.

# シードデータ (Seed Data)

日本の人口における社会人口学的および地理的な多様性と複雑性を捉えるために、Nemotron-Personas-Finance-Japan は以下の情報を利用しました：

* 総務省統計局が公開している[国勢調査](https://www.stat.go.jp/data/jinsui/2024np/index.html)  
* [名字由来net](https://myoji-yurai.net/) が提供した日本人の名字・名前データ  
* [J-FLEC](https://www.j-flec.go.jp/)（金融経済教育推進機構）が公開している調査・統計データ


In order to capture the socio-demographic and geographic diversity and complexity of Japan's population, Nemotron-Personas-Finance-Japan leveraged 

* [population census data](https://www.stat.go.jp/data/jinsui/2024np/index.html) published by the Statistics Bureau of Japan (e-Stat)  
* name data provided by [Myoji-Yurai.net](http://Myoji-Yurai.net) (名字由来net) to reflect realistic first and last name distributions in Japan.  
* Survey and statistical data published by [J-FLEC](https://www.j-flec.go.jp/) (Organization for the Promotion of Financial and Economic Education)


# スキーマ (Schema)

本データセットには合計50のフィールドが含まれています。内訳は、ペルソナ関連フィールドが20、文脈関連フィールドが30です。研究者にとって、多くの文脈関連フィールドは特定のペルソナを絞り込む際に有用であり、これは既存のデータセットでは困難とされてきた点です。

```
Nemotron-Personas-Finance-Japan  
  |-- uuid: string                          グローバル識別子  
  |-- finance_persona: string               支出、貯蓄、投資の習慣や金銭面の意思決定に対する姿勢などを示すファイナンス・ペルソナ  
  |-- financial_behavior_persona: string    ファイナンス上の意思決定にあたり、どのような行動（相談先、情報収集、取引手段など）をとる傾向があるかを記述したペルソナ  
  |-- financial_concerns_persona: string    家計、ライフステージ、健康などの個人背景から生じるお金に対する不安を記述したペルソナ  
  |-- professional_persona: string          主な職業分野、主要な専門スキル、特性や行動を捉える職業的ペルソナ  
  |-- sports_persona: string                スポーツへの関心、チームへの所属、フィットネスや運動への取り組み方を表すスポーツ・ペルソナ  
  |-- arts_persona: string                  創造的表現への関わりや芸術が自己認識に与える影響を特徴づけるアート・ペルソナ  
  |-- travel_persona: string                旅行に関する関心やスタイルを捉えるトラベル・ペルソナ  
  |-- culinary_persona: string              食や料理の好み、料理スキルレベル、食体験への取り組み方を示す料理ペルソナ  
  |-- persona: string                       人生に対する視点や姿勢の本質を簡潔に捉える汎用的なペルソナ  
  |-- cultural_background: string           個人の文化的背景の説明  
  |-- skills_and_expertise: string          職業的および個人的スキルを記述形式で表現  
  |-- hobbies_and_interests: string         個人的な関心や余暇活動を記述形式で表現  
  |-- skills_and_expertise_list: string     スキルや専門分野の一覧  
  |-- hobbies_and_interests_list: string    趣味や個人的関心の一覧  
  |-- career_goals_and_ambitions: string    職業上の目標や長期的なキャリアの展望  
  |-- financial_background: string          個人/世帯の経済的背景/経緯を記述形式で表現  
  |-- money_attribute: string               お金に対する考え方や態度を記述形式で表現  
  |-- financial_plan: string                今後のお金の使い方、資金計画を記述形式で表現  
  |-- household_background: string          誰と暮らしているか、本人の家庭での役割、暮らしぶりを記述形式で表現  
  |-- parent_background: string             親との関わり。親の存否・年齢・健康状態を記述形式で表現  
  |-- sex: string                           生物学的性別（例：男性、女性）  
  |-- age: integer                          年齢（歳）  
  |-- marital_status: string                婚姻状況（例：既婚、未婚、離婚、死別）  
  |-- has_child: string                     子供の有無（例：あり、なし）  
  |-- education_level: string               最終学歴  
  |-- occupation: string                    包括的な職業分類  
  |-- employment_status: string             就業上の地位（例：正規の職員・従業員、非正規の職員・従業員、自営業主など）  
  |-- work_state: string                    就業状態（例：就業、完全失業、家事、通学、その他）  
  |-- personal_income: string               個人の収入（例：50万円未満、50～99万円、100～149万円、150～199万円など）  
  |-- household_kind: string                世帯種類（例：一般世帯、施設等の世帯）  
  |-- family_type: string                   家族類型（例：夫婦のみの世帯、核家族世帯（夫婦のみ以外）、核家族以外の親族世帯、非親族を含む世帯、単独世帯など）  
  |-- relationship: string                  続柄（例：世帯主、配偶者、子、子の配偶者、世帯主の父母、世帯主の配偶者の父母、兄弟姉妹、孫、祖父母など）  
  |-- household_size: string                世帯人数の区分（二人以上、単身など）  
  |-- household_class: string               世帯主の就業状態による世帯区分（例：勤労者世帯、無職世帯、その他の世帯など）  
  |-- household_financial_assets: string    世帯の金融資産額（例：\<100万円、100–299万円、300–599万円、600–1199万円など）  
  |-- housing_type: string                  居住形態と住宅ローン有無（例：持家世帯・住宅ローンあり、持家世帯・住宅ローンなし、持家世帯・住宅ローン未分類など）  
  |-- has_car: string                       世帯の車保有の有無（例：あり、なし、非該当）  
  |-- consumption_propensity: string        世帯の平均消費性向（例：60%未満、60～80%、80～100%、100～120%、120%以上など）  
  |-- financial_literacy: string            金融リテラシースコア（例：0–20点、24–40点、44–60点、64–80点、84–100点など）  
  |-- financial_assets_held: string         保有している金融資産の種類（例：保有なし、非該当、通貨性預貯金（普通預金など）、定期性預貯金、生命保険など）  
  |-- securities_mix: string                有価証券の内訳（例：例：株式、投資信託など）  
  |-- health_consciousness: string          本人の感じる健康状態（例：よい、まあよい、ふつう、あまりよくない、よくないなど）  
  |-- has_smartphone: string                スマートフォン保有有無（例：あり、なし、不明）  
  |-- use_internet: string                  インターネット利用有無（例：あり、なし、不明）  
  |-- region: string                        日本の伝統的な地域区分（関東、関西など）  
  |-- area: string                          広域的な文化圏（東日本、西日本）  
  |-- prefecture: string                    日本の主要な行政区分（都道府県）  
  |-- city: string                          市区町村  
  |-- country: string                       居住国
```

The dataset includes 50 fields: 20 persona fields and 30 contextual fields shown below. Researchers will find many contextual fields useful in zoning in on specific personas, which is challenging to do with existing datasets.

```
Nemotron-Personas-Finance-Japan  
  |-- uuid: string                          Global unique identifier  
  |-- finance_persona: string               Financial persona detailing spending, saving, and investment habits, as well as attitudes toward financial decision-making  
  |-- financial_behavior_persona: string    Persona describing behavioral tendencies in financial decisions (advisors, information gathering, transaction channels, etc.)  
  |-- financial_concerns_persona: string    Persona describing financial anxieties arising from personal circumstances such as household finances, life stage, and health  
  |-- professional_persona: string          Professional persona capturing primary occupational field, key specialized skills, traits, and workplace behaviors  
  |-- sports_persona: string                Sports persona representing interest in sports, team affiliation, and approach to fitness and physical exercise  
  |-- arts_persona: string                  Arts persona characterizing engagement with creative expression and the influence of arts on self-identity  
  |-- travel_persona: string                Travel persona capturing travel interests, preferences, and style  
  |-- culinary_persona: string              Culinary persona indicating food and cooking preferences, culinary skill level, and approach to dining experiences  
  |-- persona: string                       General persona concisely capturing the core essence of one's outlook and attitude toward life  
  |-- cultural_background: string           Description of the individual's cultural background  
  |-- skills_and_expertise: string          Descriptive summary of professional and personal skills  
  |-- hobbies_and_interests: string         Descriptive summary of personal interests and leisure activities  
  |-- skills_and_expertise_list: string     List of skills and areas of expertise  
  |-- hobbies_and_interests_list: string    List of hobbies and personal interests  
  |-- career_goals_and_ambitions: string    Professional goals and long-term career ambitions  
  |-- financial_background: string          Descriptive summary of personal/household financial background and history  
  |-- money_attribute: string               Descriptive summary of mindset and attitude toward money  
  |-- financial_plan: string                Descriptive summary of future financial plans and resource allocation  
  |-- household_background: string          Descriptive summary of living arrangements, household role, and lifestyle  
  |-- parent_background: string             Descriptive summary of relationship with parents (living status, age, health conditions)  
  |-- sex: string                           Biological sex (e.g., Male, Female)  
  |-- age: integer                          Age (years)  
  |-- marital_status: string                Marital status (e.g., Married, Unmarried, Divorced, Bereaved)  
  |-- has_child: string                     Presence of children (e.g., Yes, No)  
  |-- education_level: string               Highest educational attainment  
  |-- occupation: string                    Comprehensive occupational classification  
  |-- employment_status: string             Employment status (e.g., Regular employee, Non-regular employee, Self-employed)  
  |-- work_state: string                    Work status (e.g., Employed, Unemployed, Homemaker, Student, Other)  
  |-- personal_income: string               Personal income (e.g., \<500k JPY, 500k-990k JPY, 1M-1.49M JPY, 1.5M-1.99M JPY, etc.)  
  |-- household_kind: string                Household category (e.g., Ordinary household, Institutional household)  
  |-- family_type: string                   Family structure type (e.g., Married couple only, Nuclear family, Extended family, Non-relative, Single)  
  |-- relationship: string                  Relationship to household head (e.g., Head, Spouse, Child, Child's spouse, Parent, Sibling, Grandparent)  
  |-- household_size: string                Household size classification (e.g., Two or more persons, Single person)  
  |-- household_class: string               Household classification based on head's employment (e.g., Worker household, Non-working household, Other)  
  |-- household_financial_assets: string    Household financial assets (e.g., \<1M JPY, 1M–2.99M JPY, 3M–5.99M JPY, 6M–11.99M JPY, etc.)  
  |-- housing_type: string                  Housing tenure and mortgage status (e.g., Owned with mortgage, Owned without mortgage, Rented)  
  |-- has_car: string                       Vehicle ownership in household (e.g., Yes, No, Not applicable)  
  |-- consumption_propensity: string        Average propensity to consume (e.g., \<60%, 60–80%, 80–100%, 100–120%, 120%+ etc.)  
  |-- financial_literacy: string            Financial literacy score (e.g., 0–20 pts, 24–40 pts, 44–60 pts, 64–80 pts, 84–100 pts)  
  |-- financial_assets_held: string         Types of financial assets held (e.g., None, Ordinary deposits, Time deposits, Life insurance, etc.)  
  |-- securities_mix: string                Breakdown of securities held (e.g., Stocks, Investment trusts, etc.)  
  |-- health_consciousness: string          Self-rated health status (e.g., Good, Fairly good, Normal, Not very good, Poor)  
  |-- has_smartphone: string                Smartphone ownership (e.g., Yes, No, Unknown)  
  |-- use_internet: string                  Internet usage status (e.g., Yes, No, Unknown)  
  |-- region: string                        Traditional regional division of Japan (e.g., Kanto, Kansai)  
  |-- area: string                          Broad cultural area (Eastern Japan, Western Japan)  
  |-- prefecture: string                    Primary administrative division of Japan (Prefecture)  
  |-- city: string                          Municipality (City, Ward, Town, Village)  
  |-- country: string                       Country of residence
```

# フィールド数＆トークン数 (Field & Token Counts)

グローバルIDを除いて15億トークン（うち7.5億はペルソナトークン）、100万件のレコードと49カラムにわたり、データは日本の47都道府県すべてを網羅しています。  
[nvidia/NVIDIA-Nemotron-3.5-Lightning-30B-A3B-BF16](https://huggingface.co/nvidia/NVIDIA-Nemotron-3.5-Lightning-30B-A3B-BF16) のトークナイザを使用してトークン数をカウントしています。

1.5B tokens (750M persona tokens) across 1M records and 49 columns, excluding the globally unique identifier. Note that data covers all 47 prefectures in Japan.  
[nvidia/NVIDIA-Nemotron-3.5-Lightning-30B-A3B-BF16](https://huggingface.co/nvidia/NVIDIA-Nemotron-3.5-Lightning-30B-A3B-BF16) tokenizer is used to count the number of tokens.

| column | num\_unique | num\_missing | type | avg\_tokens | total\_tokens |
| :---- | :---- | :---- | :---- | :---- | :---- |
| `uuid` | 1,000,000 | 0 | string | N/A | N/A |
| `finance_persona` | 1,000,000 | 0 | string | 84.29 | 84,290,932 |
| `financial_behavior_persona` | 1,000,000 | 0 | string | 81.02 | 81,022,411 |
| `financial_concerns_persona` | 1,000,000 | 0 | string | 74.86 | 74,856,292  |
| `professional_persona` | 1,000,000 | 0 | string | 105.86 | 105,862,411 |
| `sports_persona` | 1,000,000 | 0 | string | 85.32 | 85,324,537 |
| `arts_persona` | 1,000,000 | 0 | string | 89.9 | 89,895,764 |
| `travel_persona` | 1,000,000 | 0 | string | 85.98 | 85,976,120 |
| `culinary_persona` | 1,000,000 | 0 | string | 89.51 | 89,511,628 |
| `persona` | 1,000,000 | 0 | string | 57.97 | 57,970,132 |
| `cultural_background` | 1,000,000 | 0 | string | 77.85 | 77,849,263 |
| `skills_and_expertise` | 999,997 | 0 | string | 79.77 | 79,772,203 |
| `skills_and_expertise_list` | 966,032 | 0 | string | 30.18 | 30,180,309 |
| `hobbies_and_interests` | 999,690 | 0 | string | 67.17 | 67,167,315 |
| `hobbies_and_interests_list` | 390,680 | 0 | string | 19.04 | 19,035,305 |
| `career_goals_and_ambitions` | 999,846 | 0 | string | 69.29 | 69,293,837 |
| `financial_background` | 999,905 | 0 | string | 63.9 | 63,900,359 |
| `money_attribute` | 999,977 | 0 | string | 66.62 | 66,618,621 |
| `financial_plan` | 999,888 | 0 | string | 70.38 | 70,384,012 |
| `household_background` | 998,011 | 0 | string | 57.52 | 57,523,211 |
| `parent_background` | 999,553 | 0 | string | 60.77 | 60,772,474 |
| `sex` | 2 | 0 | string | 1 | 1,000,000 |
| `age` | 83 | 0 | int64 | 2 | 2,000,906 |
| `marital_status` | 4 | 0 | string | 2 | 2,000,000 |
| `has_child` | 2 | 0 | string | 1.36 | 1,358,848 |
| `education_level` | 13 | 0 | string | 4.38 | 4,380,647 |
| `occupation` | 1,610 | 0 | string | 7.19 | 7,186,557 |
| `work_state` | 5 | 0 | string | 1.83 | 1,826,580 |
| `employment_status` | 6 | 0 | string | 5.92 | 5,918,086 |
| `personal_income` | 17 | 0 | string | 5.83 | 5,830,213 |
| `household_kind` | 2 | 0 | string | 2.08 | 2,084,291 |
| `family_type` | 6 | 0 | string | 7.57 | 7,574,041 |
| `relationship` | 13 | 0 | string | 2.26 | 2,257,993 |
| `household_size` | 4 | 0 | string | 2.06 | 2,058,556 |
| `household_class` | 5 | 0 | string | 4.69 | 4,685,378 |
| `household_financial_assets` | 8 | 0 | string | 7.82 | 7,819,837 |
| `housing_type` | 7 | 0 | string | 12.08 | 12,078,956 |
| `has_car` | 3 | 0 | string | 1.35 | 1,347,737 |
| `consumption_propensity` | 7 | 0 | string | 5.71 | 5,710,085 |
| `financial_literacy` | 5 | 0 | string | 6.05 | 6,054,577 |
| `financial_assets_held` | 231 | 0 | string | 18.75 | 18,753,165 |
| `securities_mix` | 16 | 0 | string | 3.54 | 3,543,611 |
| `health_consciousness` | 6 | 0 | string | 2.97 | 2,972,122 |
| `has_smartphone` | 3 | 0 | string | 1.11 | 1,113,030 |
| `use_internet` | 3 | 0 | string | 1.14 | 1,141,299 |
| `region` | 8 | 0 | string | 2.9 | 2,903,273 |
| `area` | 2 | 0 | string | 1.37 | 1,371,607 |
| `prefecture` | 47 | 0 | string | 2.58 | 2,578,311 |
| `city` | 1,837 | 0 | string | 3.9 | 3,901,434 |
| `country` | 1 | 0 | string | 1 | 1,000,000 |


# データセット記述と品質評価 (Dataset Description & Quality Assessment)

以下、データセットの多様性とパターンの品質を確認するため、さまざまな観点からの分析を示しています。

The analysis below provides a breakdown across various axes of the dataset to emphasize the built-in diversity and pattern complexity of data.

## 氏名 (Names)

本データセットはペルソナに焦点を当てているため、氏名は専用のフィールドとしては提供されていません。しかし、ペルソナ合成には、[名字由来net](https://myoji-yurai.net/) によって提供された 20,000 件のユニークな名前と 97,000 件のユニークな姓が組み込まれています。

Since the focus of this dataset is on personas, names aren’t provided as dedicated fields. However, infused into persona generation are 20,000 unique first names, 97,000 unique last names provided by [Myoji-Yurai.net](http://Myoji-Yurai.net).


## 年齢分布 (Age Distribution)

日本のペルソナにおける年齢分布は、国全体の実際の人口構造を反映しており、中高年層が大きな割合を占め、若年層に向かって徐々に減少していくという特徴があります。この分布では若者が少なく、第一次および第二次ベビーブーム世代に大きな膨らみがあります。さらに、日本の女性は世界的に見ても非常に長寿であり、高齢者に占める女性の割合は高くなっています。

なお、このデータセットには 18 歳未満の未成年は含まれていません。

The age distribution of our Japanese personas mirrors the country’s real demographic structure, characterized by a large proportion of people in the middle to older age groups and a gradual decline toward the younger cohorts. The distribution shows fewer young people and a significant expansion in the generations born during the baby boom and the second baby boom. Furthermore, Japanese women are exceptionally long-lived by global standards, and the proportion of women among the elderly is high. 

Note that minors under 18 are excluded from this dataset.

<center>
  <img src="images/nemotron_personas_finance_japan_sex_x_age_pyramid.png" alt="Age distribution by sex" width="700px">
</center>

## 年齢層別の婚姻状況 (Marital Status by Age Group)

以下のヒートマップは、各年齢層における人々の割合を示しており、(1) 未婚、(2) 既婚、(3) 離婚、(4) 死別 の4つに分類しています。日本においては、人生の過程に沿って婚姻状況がどのように変化していくかが表れており、30代半ばまでは「未婚」が優勢ですが、その後「既婚」が徐々に増加し、「離婚」はほぼ横ばい、「死別」は高齢期に入って顕著になります。これらの要素はいずれも、日本のライフスタイルやペルソナを理解するうえで重要な示唆を与えます。

The heatmap below displays the fraction of people for each age cohort who are (1) never married, (2) currently married, (3) divorced, or (4) widowed. It highlights how marital status shifts over the life course in Japan, with “never married” dominating until mid 30s, when “married” start climbing gradually, “divorced” being flat, and “widowed” being much more pronounced in later life stages. All of these considerations are of relevance to informing life experiences and personas in Japan.

<center>
  <img src="images/nemotron_personas_finance_japan_marital_x_age_heatmap.png" alt="Marital status by age group" width="700px">
</center>

## 年齢層別の学歴水準 (Education Level by Age Group)

以下のヒートマップは、年齢層ごとの学歴達成のパターンを示しています。たとえば、学士号、修士号、博士号を取得している人の割合は、若い世代と高齢世代とで異なっており、教育機会へのアクセスや社会規範の歴史的な変化を反映しています。

The heatmap below captures patterns of educational attainment across age cohorts. For example, the proportion of people holding bachelor's, master's, or doctoral degrees differs between younger age groups and older age groups, reflecting historical shifts in access and in social norms.

<center>
  <img src="images/nemotron_personas_finance_japan_education_x_age_heatmap.png" alt="Education level by age group" width="700px">
</center>

## 年齢層別の個人所得 (Personal Income by Age Group)

以下のヒートマップは、年齢層ごとの個人所得の分布パターンを示しています。日本の雇用慣行を反映し、現役世代の所得はキャリアの進展や年齢の上昇に伴って増加する傾向が見られますが、定年やリタイア期を迎えると分布が大きく変化します。こうした所得動態は、ペルソナの購買力や生活設計を正確に把握する上で重要な示唆を与えます。なお、「非該当」には学生、家事従事者、離職者、年金受給者などが含まれます。

The heatmap below illustrates the distribution patterns of personal income across age cohorts. Reflecting Japanese employment practices, income among the active workforce tends to rise alongside age and career progression, before shifting noticeably around retirement. These income dynamics provide essential insights for accurately assessing the purchasing power and lifestyles of personas. Note that the "Not Applicable" category includes students, homemakers, unemployed individuals, and pensioners.

<center>
  <img src="images/nemotron_personas_finance_japan_age_x_income_heatmap.png" alt="Personal income by age group" width="700px">
</center>

## 年齢層別の世帯の金融資産 (Household Financial Assets by Age Group)

以下のヒートマップは、年齢層ごとに、各ペルソナが属する世帯の金融資産残高の分布を示しています（各行の合計が100%）。世帯の金融資産は、総務省統計局の2019年全国家計構造調査における世帯主の性別・年齢階級別の分布に基づいています。現役世代では年齢とともに資産が積み上がり、2,000万円以上の世帯の割合は25〜29歳の約1割から60〜64歳の約3割まで高まります。定年を迎えると個人所得は大きく減りますが、金融資産は60代から70代にかけて高い水準を保ちます。一方、親と同居する人が多い18〜24歳では、本人の所得ではなく親の世帯の資産が反映されるため、25〜29歳よりも資産の多い世帯の割合が高くなっています。個人所得と世帯の資産を組み合わせることで、資産形成、老後資金、相続といった金融の相談場面に即した多様な顧客像を再現できます。なお、「非該当」は施設等の世帯に属する人で、85歳以上で大きく増えます。

The heatmap below shows, for each age group, the distribution of financial assets held by the household each persona belongs to (each row sums to 100%). Household financial assets are grounded in the distribution by sex and age of the household head in the 2019 National Survey of Family Income, Consumption and Wealth published by the Statistics Bureau of Japan. Assets build up over the working years: the share of households with 20 million yen or more rises from about 10% at ages 25-29 to about 30% at ages 60-64. While personal income drops sharply around retirement, financial assets remain high through the 60s and 70s. Meanwhile, many people aged 18-24 live with their parents, so their household assets reflect their parents' household rather than their own earnings, resulting in a higher share of wealthier households than at ages 25-29. Combining personal income with household assets makes it possible to reproduce diverse customer profiles grounded in realistic financial scenarios such as wealth building, retirement planning, and inheritance. Note that "Not Applicable" refers to people living in institutional households, a group that grows sharply from age 85\.

<center>
  <img src="images/nemotron_personas_finance_japan_household_financial_assets_by_age.png" alt="Household financial assets by age group" width="700px">
</center>

## 学歴の地理的特徴 (Geographic Intricacies of Education Attainment)

このデータセットの一部は、地理的要因が教育水準に影響を与え、ひいてはペルソナの記述にも反映されることを示しています。コロプレスマップは、各都道府県ごとに25歳以上の住民のうち学士号以上を取得している人の割合を示しています。私たちの検証では、いかなるLLMもこの精度のデータを生成することはできませんでした。

This slice of our dataset demonstrates how geography informs education and therefore persona descriptions. The choropleth map shows, for each prefecture, the share of residents ages 25 and older who hold at least a bachelor’s degree. No LLM in our testing was able to generate data of this fidelity.

<center>
  <img src="images/nemotron_personas_finance_japan_education_map.png" alt="Geographic intricacies of education attainment" width="700px">
</center>

## 職業カテゴリ (Occupational Categories)

以下のツリーマップは、ペルソナの職業に関して本データセットが持つ豊かさを示しています。本データセットには、1,600を超える職業カテゴリが含まれており、さらに人口統計や地理的分布に基づいて補足されています。この図は、基本的な職業カテゴリのみを示しています。

The treemap below reflects the richness of our dataset with respect to professional occupations of personas. Represented in our dataset are over 1,600 occupation categories that are further informed by demographic and geographic distributions. This figure only shows basic occupation categories. 

<center>
  <img src="images/nemotron_personas_finance_japan_occupation_treemap.png" alt="Occupational categories" width="700px">
</center>

## ペルソナの多様性 (Persona diversity)

上記の属性（およびその他多数の属性）は、最終的に生成される合成ペルソナの多様性に影響を与えます。例として、以下の図は「金銭面の懸念ペルソナ」の記述に見られる多数のクラスターを示しています。無作為に選んだ2万人の記述を [ruri-v3-310m](https://huggingface.co/cl-nagoya/ruri-v3-310m) で埋め込み、UMAP で2次元に投影したうえで、HDBSCAN でクラスタリングしました。1つの点が1人のペルソナで、近い点ほど記述の内容が似ています。灰色の点は、どのクラスターにも属さないペルソナです。埋め込みの前に、性別を表す代名詞（彼・彼女）と配偶者の呼び方（妻・夫など）を中立な語に置き換え、性別ではなく記述の内容でまとまるようにしました。吹き出しの見出しは、各クラスターの中心に近いペルソナの記述を読んで付けたものです。同じ話題のクラスターは1つにまとめて示しています。

The attributes above (and many more) ultimately affect the diversity of the synthetic personas being generated. As an example, the figure below highlights a multitude of clusters within the financial-concern descriptions. We embedded the descriptions of 20,000 randomly sampled personas with [ruri-v3-310m](https://huggingface.co/cl-nagoya/ruri-v3-310m), projected them to 2D with UMAP, and clustered the 2D points with HDBSCAN. Each dot is one persona, and dots closer together have more similar descriptions. Gray dots are personas that belong to no cluster. Before embedding, gendered pronouns (he/she) and spouse terms (wife/husband, etc.) were replaced with neutral words, so that personas group by what they describe rather than by gender. The callout titles were written after reading the descriptions nearest each cluster’s center. Clusters on the same topic are shown as one.

<center>
  <img src="images/nemotron_personas_japan_financial_concerns_personas_clustering.png" alt="Persona diversity" width="700px">
</center>

# 使い方 (How to use it)

以下のコードを実行することで、このデータセットを読み込むことができます。

You can load the dataset with the following lines of code.

```
from datasets import load_dataset

nemotron_personas = load_dataset("nvidia/Nemotron-Personas-Finance-Japan", "train")
```

# データセット特性 (Dataset Characterization)

## データ収集方法 (Data Collection Method)

* ハイブリッド: 人手・合成・自動 (Hybrid: Manually-Collected, Synthetic, Automated)

## ラベル方法 (Labeling Method)

* 該当なし (Not Applicable)

## データセットフォーマット (Dataset Format)

* テキスト (Text)

## データ規模 (Dataset Quantification)

* レコード数: 100万 (900万ペルソナ) (Record counts: 1M records (9M personas))  
* ストレージサイズ (Total data storage): 1.39 GB


# 倫理的考慮事項 (Ethical Considerations):

NVIDIAは、[信頼性の高いAI](https://www.nvidia.com/en-us/ai-data-science/trustworthy-ai/)の実現は共通の責任であると考えており、幅広いAIアプリケーションの開発を可能にするための方針と実践を確立しています。開発者は、社内の開発チームと連携し、このデータセットが関連する業界やユースケースの要件を満たし、予期せぬ製品の誤用に対処できることを確認する必要があります。

品質、リスク、セキュリティ上の脆弱性、またはNVIDIA AIに関する懸念事項については、[こちら](https://www.nvidia.com/en-us/support/submit-security-vulnerability)からご報告ください。

NVIDIA believes [Trustworthy AI](https://www.nvidia.com/en-us/ai-data-science/trustworthy-ai/) is a shared responsibility, and we have established policies and practices to enable development for a wide array of AI applications.  Developers should work with their internal developer teams to ensure this dataset meets requirements for the relevant industry and use case and addresses unforeseen product misuse. 

Please report quality, risk, security vulnerabilities, or NVIDIA AI Concerns [here](https://www.nvidia.com/en-us/support/submit-security-vulnerability).   

# **引用 (Citation)**

本データを利用する際には以下を引用してください。

If you find the data useful, please cite:

```
@software{nvidia/Nemotron-Personas-Finance-Japan,
 author = {Shimogauchi, Ryuta and Yamashita, Takayoshi and Sawa, Fubuki and Ozaki, Yasunori and Fujita, Atsunori and Gong, Vincent and Ogushi, Masaya and Yamamoto, Kotaro and Suhara, Yoshi and Jennings, Will and Meyer, Yev},
 title = {{Nemotron-Personas-Finance-Japan}: Synthetic Personas Aligned to Real-World Distributions for Japan},
 month = {November},
 year = {2026},
 url = {https://huggingface.co/datasets/nvidia/Nemotron-Personas-Finance-Japan}
}
```
