---
license: cc-by-4.0
task_categories:
- text-generation
language:
- vi
tags:
- synthetic
- personas
- NVIDIA
- Vietnamese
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
  - name: education_level
    dtype: string
  - name: occupation
    dtype: string
  - name: zone
    dtype: string
  - name: region
    dtype: string
  - name: country
    dtype: string
  splits:
  - name: train
    num_bytes: 5438142588
    num_examples: 1000000
  download_size: 2247142294
  dataset_size: 5438142588
configs:
- config_name: default
  data_files:
  - split: train
    path: data/train-*
---
Nemotron-Personas-Vietnam
=========================================================================
<center>
  <img src="images/nemotron_personas_vietnam_approach.png" alt="Nemotron-Personas-Vietnam" width="400px">
  <p>
    <em>Hệ thống AI kết hợp để tạo personas tổng hợp dựa trên phân bố thực tế của Việt Nam</em><br>
    <em>A compound AI approach to personas grounded in real-world distributions</em>
  </p>
</center>

# Tổng quan (Overview)

Nemotron-Personas-Vietnam là tập dữ liệu personas được cung cấp dưới dạng mã nguồn mở (CC BY 4.0) dựa trên phân bố nhân khẩu học, địa lý và đặc điểm tính cách của người Việt Nam. Tập dữ liệu phản ánh một cách toàn diện sự phong phú và đặc trưng của dân số Việt Nam. Đây là tập dữ liệu personas tiếng Việt quy mô lớn đầu tiên, bao hàm các thuộc tính như giới tính, độ tuổi, tình trạng hôn nhân, trình độ học vấn, nghề nghiệp và khu vực cư trú, được tổng hợp dựa trên dữ liệu thống kê chính thức từ [Tổng cục Thống kê (GSO)](https://www.gso.gov.vn), gồm Niên giám Thống kê tóm tắt 2024, Tổng điều tra dân số và nhà ở 2024 và Khảo sát mức sống hộ gia đình Việt Nam (VHLSS) 2024, cũng như từ [FPT Smart Cloud](https://factory.fpt.ai) và Viện Quantum AI & Cyber Security (Tập đoàn FPT).

Nemotron-Personas-Vietnam hỗ trợ các nhà phát triển mô hình AI tại Việt Nam xây dựng hệ thống [AI có chủ quyền (Sovereign AI)](https://www.nvidia.com/en-us/lp/industries/global-public-sector/sovereign-ai-technical-overview/), phản ánh các đặc điểm nhân khẩu học và bối cảnh văn hóa đặc thù của từng vùng. Tập dữ liệu giúp đa dạng hóa dữ liệu tổng hợp phục vụ phát triển mô hình AI có chủ quyền, giảm thiểu sai lệch dữ liệu và mô hình, đồng thời cải thiện tính đa dạng trong phản hồi mô hình. Đặc biệt, so với các tập dữ liệu personas hiện có, Nemotron-Personas-Vietnam được thiết kế để phản ánh trung thực hơn phân bố dân số thực tế trên nhiều chiều, bao gồm độ tuổi (ví dụ: dân số cao tuổi), trình độ học vấn, nghề nghiệp và bản sắc văn hóa trên toàn bộ 34 tỉnh, thành phố trực thuộc trung ương của Việt Nam sau sáp nhập năm 2025 và 54 dân tộc.

Tập dữ liệu được tạo bằng [NeMo Data Designer](https://github.com/NVIDIA-NeMo/DataDesigner), một hệ thống AI phức hợp cấp doanh nghiệp chuyên dùng để tạo sinh dữ liệu tổng hợp. Tập dữ liệu tận dụng mô hình đồ thị xác suất (PGM) độc quyền, mô hình [`SaoLa-Small-32B`](https://marketplace.fptcloud.com/en/models/saola-small-32b) cùng các phương pháp xác thực và đánh giá được tích hợp trong Data Designer. Phiên bản mở rộng của Nemotron-Personas-Vietnam có thể được sử dụng trực tiếp trong NeMo Data Designer.

Tập dữ liệu này được cung cấp miễn phí cho cả mục đích thương mại và phi thương mại.

–

Nemotron-Personas-Vietnam is an open-source persona dataset (CC BY 4.0) synthesized based on real-world demographic, geographic, and personality trait distributions of Vietnam. It is designed to broadly reflect the diversity and characteristics of the Vietnamese population. As the first large-scale Vietnamese-language persona dataset, it includes attributes such as sex, age, marital status, education level, occupation, and region of residence, all synthesized using official statistics from Vietnam's [General Statistics Office (GSO)](https://www.gso.gov.vn), including the Statistical Summary Book of Viet Nam 2024, the Population and Housing Census 2024 and the Vietnam Household Living Standards Survey (VHLSS) 2024, as well as from [FPT Smart Cloud](https://factory.fpt.ai) and Quantum AI & Cyber Security Institute (FPT Corporation).

Nemotron-Personas-Vietnam supports Vietnamese model builders in developing [Sovereign AI](https://www.nvidia.com/en-us/lp/industries/global-public-sector/sovereign-ai-technical-overview/) systems that incorporate important region-specific demographics and cultural context. This dataset can be used to expand the diversity of synthetic data for sovereign AI model development, mitigate data and model bias, and improve the diversity of model responses. In particular, compared to existing persona datasets, it is designed to more faithfully reflect real population distributions across multiple dimensions, including age (e.g., aging populations), education level, occupation, and cultural identity across all 34 provinces and centrally-administered municipalities of Vietnam following the 2025 merger, and 54 ethnic groups.

The dataset was created using [NeMo Data Designer](https://github.com/NVIDIA-NeMo/DataDesigner), an enterprise-grade compound AI system for synthetic data generation. It leverages a proprietary probabilistic graphical model (PGM), the [`SaoLa-Small-32B`](https://marketplace.fptcloud.com/en/models/saola-small-32b) model, and the validation and evaluation methods included in Data Designer. An extended version of Nemotron-Personas-Vietnam is available for use in NeMo Data Designer itself.

This dataset is freely available for both commercial and non-commercial uses.


## Các thông tin KHÔNG có trong tập dữ liệu (What is NOT in the dataset)

Do tập trung vào personas, tập dữ liệu không bao gồm một số trường thông tin có sẵn trong NeMo Data Designer như tên đầy đủ, đặc điểm tính cách, v.v. Đồng thời loại trừ các personas đặc thù cho môi trường doanh nghiệp (ví dụ: tài chính, y tế). Vui lòng [liên hệ](https://www.nvidia.com/en-us/data-center/products/ai-enterprise/contact-sales/) để tìm hiểu thêm về các trường hợp sử dụng cho doanh nghiệp.

Tất cả dữ liệu, mặc dù phản ánh các phân bố thực tế, được tạo sinh bằng phương pháp tổng hợp dữ liệu. Mọi sự trùng hợp về tên hoặc mô tả personas với bất kỳ người thật, còn sống hay đã mất, đều là ngẫu nhiên.

Tập dữ liệu được tạo bằng tiếng Việt phổ thông.

–

Given the emphasis on personas, the dataset excludes other fields available in NeMo Data Designer, e.g., first/last names, personality traits, etc. Also excluded are personas generally of relevance to enterprise clients (e.g., finance, healthcare). Please [reach out](https://www.nvidia.com/en-us/data-center/products/ai-enterprise/contact-sales/) to explore enterprise use-cases.

All data, while mirroring real-world distributions, is completely artificially generated. Any similarity in names or persona descriptions to actual persons, living or dead, is purely coincidental.

The dataset is generated in standard Vietnamese (tiếng Việt phổ thông).


# Đơn vị phát triển dữ liệu (Data Developer)

NVIDIA Corporation, cùng với [FPT Smart Cloud](https://factory.fpt.ai) và Viện Quantum AI & Cyber Security (Tập đoàn FPT).

–

NVIDIA Corporation, together with [FPT Smart Cloud](https://factory.fpt.ai) and the Quantum AI & Cyber Security Institute (FPT Corporation).

# Ngày phát hành (Release Date)

Phiên bản 1.0: phát hành trên Hugging Face vào ngày 4 tháng 6 năm 2026<br>
Phiên bản 2.0 (mở rộng): phát hành trên Hugging Face vào ngày 15 tháng 10 năm 2026

–

Version 1.0 released on Hugging Face on June 4, 2026<br>
Version 2.0 (expanded) released on Hugging Face on October 15, 2026

https://huggingface.co/datasets/nvidia/Nemotron-Personas-Vietnam

# Ngày tạo tập dữ liệu (Dataset Creation Date)

Phiên bản 1.0: ngày 4 tháng 6 năm 2026<br>
Phiên bản 2.0: ngày 15 tháng 10 năm 2026

–

Version 1.0: June 4, 2026<br>
Version 2.0: October 15, 2026

# Giấy phép/Điều khoản sử dụng (License/Terms of Use)

Tập dữ liệu này được cấp phép theo [Giấy phép Quốc tế Creative Commons Ghi công 4.0](https://creativecommons.org/licenses/by/4.0/deed.vi) (CC BY 4.0).

–

This dataset is licensed under the [Creative Commons Attribution 4.0 International License](https://creativecommons.org/licenses/by/4.0/legalcode) (CC BY 4.0).

# Trường hợp sử dụng (Use Case)

Tập dữ liệu này có thể được sử dụng nhằm đa dạng hóa dữ liệu tổng hợp phục vụ phát triển mô hình AI có chủ quyền cho Việt Nam, giảm thiểu sai lệch dữ liệu và mô hình, đồng thời cải thiện sự đa dạng trong phản hồi mô hình bằng tiếng Việt.

–

This dataset can be used to expand the diversity of synthetic data for Sovereign AI model development for Vietnam, mitigate data and model bias, and improve model response diversity in Vietnamese.

# Phiên bản dữ liệu (Data Version)

2.0 (ngày 15 tháng 10 năm 2026)<br>
1.0 (ngày 4 tháng 6 năm 2026)

–

2.0 (October 15, 2026)<br>
1.0 (June 4, 2026)

# Mục đích sử dụng (Intended Use)

Tập dữ liệu Nemotron-Personas-Vietnam được xây dựng để hỗ trợ cộng đồng Việt Nam liên tục cải tiến mô hình và thúc đẩy phát triển công nghệ tiên tiến. Tập dữ liệu được cung cấp miễn phí với mục đích huấn luyện nhiều mô hình khác nhau. Chúng tôi khuyến khích các nhà phát triển, nhà nghiên cứu và chuyên gia dữ liệu sử dụng tích cực, đồng thời hoan nghênh mọi ý kiến đóng góp và phản hồi từ cộng đồng.

Tập dữ liệu được tổng hợp để phản ánh các phân phối nhân khẩu học thực tế dựa trên dữ liệu từ [Tổng cục Thống kê (GSO)](https://www.gso.gov.vn) của Việt Nam, bao gồm Tổng điều tra dân số và nhà ở 2024 và VHLSS 2024, cũng như từ [FPT Smart Cloud](https://factory.fpt.ai) và Viện Quantum AI & Cyber Security (Tập đoàn FPT). Theo đó, một trong những mục tiêu chính của tập dữ liệu là giảm thiểu tình trạng thiếu dữ liệu và các sai lệch tiềm ẩn có thể tồn tại trong dữ liệu huấn luyện, đặc biệt là các sai lệch xuất hiện khi sử dụng các tập dữ liệu personas hiện có để tạo dữ liệu tổng hợp. Dù đã cải thiện đáng kể tính đa dạng và trung thực của dữ liệu so với dân số Việt Nam, một số giả định độc lập giữa các biến đã được áp dụng do các hạn chế của dữ liệu công khai và các ràng buộc thực tế của mô hình đồ thị xác suất (PGM). Ví dụ, khi gán nghề nghiệp chi tiết, các yếu tố nhân khẩu học như giới tính, trình độ học vấn và độ tuổi được giả định là ảnh hưởng độc lập đến kết quả.

Tập dữ liệu chỉ bao gồm các personas ở độ tuổi trưởng thành (từ 18 tuổi trở lên).

–

The Nemotron-Personas-Vietnam dataset was created to support the Vietnamese open-source community in continuously improving models and advancing the state of the art. This dataset is freely available for training a wide range of models, and we encourage active use by developers, researchers, and data professionals. Feedback from the community is also highly welcomed.

This dataset is synthesized to reflect real demographic distributions based on data from Vietnam's [General Statistics Office (GSO)](https://www.gso.gov.vn), including the Population and Housing Census 2024 and VHLSS 2024, as well as from [FPT Smart Cloud](https://factory.fpt.ai) and Quantum AI & Cyber Security Institute (FPT Corporation). Accordingly, one of its primary goals is to mitigate missing data and potential biases that may exist in training data—particularly biases present in existing persona datasets used for synthetic data generation. Despite the improved data diversity and fidelity to Vietnam's population, certain independence assumptions between variables were applied due to limitations in public data availability and the practical constraints of the probabilistic graphical model (PGM). For example, when assigning detailed occupations, demographic factors such as sex, education level, and age are assumed to independently influence outcomes.

This dataset includes only personas of adult age (18 years and older).


# Chi tiết tập dữ liệu (Dataset Details)

Tập dữ liệu bao gồm:

* 6 triệu personas bằng tiếng Việt trong 1 triệu bản ghi
* 21 trường: 6 trường personas, 6 trường thuộc tính personas, 8 trường ngữ cảnh nhân khẩu học và địa lý, và 1 mã định danh duy nhất
* 2 tỷ tokens, trong đó có 1,14 tỷ tokens personas (1,01 tỷ / 563 triệu với tokenizer Qwen3.5)
* 34 tỉnh, thành phố trực thuộc trung ương (đơn vị hành chính sau sáp nhập năm 2025)
* 107 nghìn họ tên duy nhất
* 6 vùng kinh tế - xã hội
* 144 nghề nghiệp chi tiết
* Bao phủ toàn diện các khía cạnh nhân khẩu học, địa lý và đặc điểm tính cách
* 6 loại personas: nghề nghiệp, thể thao, nghệ thuật, du lịch, ẩm thực và tóm tắt
* Các thuộc tính personas bổ sung dưới dạng ngôn ngữ tự nhiên: bối cảnh văn hóa, kỹ năng và chuyên môn, mục tiêu nghề nghiệp và tham vọng, sở thích và các mối quan tâm

–

The dataset contains:

* 6M personas in Vietnamese across 1M records
* 21 fields: 6 persona fields, 6 persona attribute fields, 8 demographic & geographic contextual fields, and one unique identifier
* 2B tokens total, including 1.14B persona tokens (1.01B / 563M with the Qwen3.5 tokenizer)
* 34 provinces and centrally-administered municipalities (administrative divisions of Vietnam after the 2025 merger)
* 107k unique names
* 6 socio-economic regions
* 144 detailed occupations
* Comprehensive coverage across demographic, geographic, and personality trait axes
* 6 persona types: professional, sports, arts, travel, culinary, and summary
* Natural language persona attributes: cultural background, skills and expertise, career goals and ambitions, hobbies and interests


## Dữ liệu nguồn (Seed Data)

Nhằm phản ánh sự đa dạng và phức tạp về mặt xã hội nhân khẩu học và địa lý của dân số Việt Nam, Nemotron-Personas-Vietnam đã sử dụng các dữ liệu sau:

* Dữ liệu điều tra dân số từ [Tổng cục Thống kê (GSO)](https://www.gso.gov.vn) về giới tính, tỉnh/thành phố, ngành nghề, nghề nghiệp và trình độ học vấn, cụ thể là Tổng điều tra dân số và nhà ở 2024.
* Khảo sát mức sống hộ gia đình Việt Nam (VHLSS) 2024 từ GSO.
* Niên giám Thống kê tóm tắt 2024 của GSO: dân số trung bình và tỷ lệ dân số thành thị theo tỉnh (Bảng 17 và 20), dân số theo giới tính (Bảng 16), và cơ cấu nghề nghiệp theo ISCO-08 (Bảng 52).
* Bản đồ tra cứu các đơn vị hành chính Việt Nam theo Quyết định số 19/2025/QĐ-TTg có hiệu lực từ ngày 1 tháng 7 năm 2025 để xác định địa giới hành chính của Việt Nam sau sáp nhập.
* [FPT Smart Cloud](https://factory.fpt.ai) và Viện Quantum AI & Cyber Security (Tập đoàn FPT) đã cung cấp chuyên môn sâu về nhân khẩu học địa phương, văn hóa và thực hiện công tác đánh giá trên các thành phố trực thuộc trung ương của Việt Nam trong suốt quá trình tạo dữ liệu.

–

To reflect the social, demographic, and geographic diversity and complexity of the Vietnamese population, Nemotron-Personas-Vietnam utilized the following data:

* Census data from Vietnam's [General Statistics Office (GSO)](https://www.gso.gov.vn) on sex, province, industry, occupation, and education level, specifically the Population and Housing Census 2024.
* Vietnam Household Living Standards Survey (VHLSS) 2024 from GSO.
* *Statistical Summary Book of Viet Nam 2024* from GSO: average population and urban share by province (Tables 17 and 20), population by sex (Table 16), and occupation structure by ISCO-08 major group (Table 52).
* Administrative map of Vietnam according to Decision 19/2025/QĐ-TTg, effective as of July 1, 2025, to determine Vietnam's administrative boundaries after merger.
* [FPT Smart Cloud](https://factory.fpt.ai) and Quantum AI & Cyber Security Institute (FPT Corporation) contributed local demographic expertise, cultural grounding, and review across Vietnam's centrally-administered municipalities, and quality validation throughout the data generation pipeline.

## Lược đồ (Schema)

Tập dữ liệu bao gồm 21 trường, gồm 6 trường personas, 6 trường thuộc tính personas, 8 trường ngữ cảnh nhân khẩu học và địa lý, và một mã định danh duy nhất, như được trình bày bên dưới. Tập dữ liệu chứa một phân chia duy nhất (`train`). Tất cả các trường văn bản tường thuật đều được viết bằng tiếng Việt.

–

The dataset includes 21 fields, comprising 6 persona fields, 6 persona attribute fields, 8 demographic & geographic contextual fields, and a unique identifier, as shown below. The dataset contains a single split (`train`). All narrative text fields are in Vietnamese.

| column | num_unique | num_missing | type | avg_tokens | total_tokens |
|--------|-----------:|------------:|------|-----------:|-------------:|
| uuid | 1000000 | 0 | object | N/A | N/A |
| professional_persona | 1000000 | 0 | object | 198.4 | 198421912 |
| sports_persona | 1000000 | 0 | object | 183.2 | 183237881 |
| arts_persona | 1000000 | 0 | object | 185.5 | 185483858 |
| travel_persona | 1000000 | 0 | object | 180.6 | 180587663 |
| culinary_persona | 1000000 | 0 | object | 182.3 | 182293128 |
| persona | 1000000 | 0 | object | 214.3 | 214335846 |
| cultural_background | 1000000 | 0 | object | 188.2 | 188185609 |
| skills_and_expertise | 1000000 | 0 | object | 175.0 | 174999872 |
| skills_and_expertise_list | 985207 | 0 | object | 68.4 | 68353405 |
| hobbies_and_interests | 1000000 | 0 | object | 167.0 | 167034018 |
| hobbies_and_interests_list | 984554 | 0 | object | 51.3 | 51260879 |
| career_goals_and_ambitions | 1000000 | 0 | object | 171.1 | 171120237 |
| sex | 2 | 0 | object | 1.5 | 1514414 |
| age | 73 | 0 | int64 | 1.0 | 1000000 |
| marital_status | 4 | 0 | object | 5.4 | 5446188 |
| education_level | 7 | 0 | object | 7.4 | 7448269 |
| occupation | 144 | 0 | object | 8.0 | 8041664 |
| zone | 2 | 0 | object | 4.0 | 4000000 |
| region | 6 | 0 | object | 11.3 | 11279554 |
| country | 1 | 0 | object | 4.0 | 4000000 |

<center>
  <em>Schema field overview table — listing all fields, types, and value ranges including persona narrative fields (professional_persona, sports_persona, arts_persona, travel_persona, culinary_persona, persona), persona attribute fields (cultural_background, skills_and_expertise, skills_and_expertise_list, hobbies_and_interests, hobbies_and_interests_list, career_goals_and_ambitions), contextual fields (sex [Nam/Nữ], age, marital_status, education_level, occupation, zone [Đô Thị/Nông Thôn], region, country) and the unique identifier (uuid).</em>
</center>


## Số lượng trường và token (Field & Token Counts)

2 tỷ tokens (1,14 tỷ tokens personas) trong 1 triệu bản ghi bằng tiếng Việt và 20 cột, không bao gồm mã định danh duy nhất, đếm bằng tokenizer của GPT-3.5-turbo (tiktoken `cl100k_base`). Với các tokenizer mã hóa tiếng Việt hiệu quả hơn, số tokens chỉ bằng khoảng một nửa: 1,01 tỷ tokens (563 triệu tokens personas) với tokenizer Qwen3.5. Dữ liệu bao gồm toàn bộ 34 tỉnh, thành phố trực thuộc trung ương của Việt Nam.

–

2B tokens (1.14B persona tokens) across 1M records in Vietnamese and 20 columns, excluding the globally unique identifier, counted with the GPT-3.5-turbo tokenizer (tiktoken `cl100k_base`). Tokenizers that encode Vietnamese more efficiently produce about half as many: 1.01B tokens (563M persona tokens) with the Qwen3.5 tokenizer. Data covers all 34 provinces and centrally-administered municipalities of Vietnam.


# Mô tả tập dữ liệu và đánh giá chất lượng (Dataset Description & Quality Assessment)

Phân tích dưới đây cung cấp thống kê chi tiết, đa chiều của tập dữ liệu, giúp làm rõ nét sự đa dạng và độ phức tạp của các mẫu dữ liệu.

–

The analysis below provides a breakdown across various axes of the dataset to emphasize the built-in diversity and pattern complexity of the data.

## Tên (Names)

Tên trong tập dữ liệu được xây dựng dựa trên dữ liệu đặt tên thực tế tại Việt Nam. Các họ phổ biến nhất là Nguyễn (khoảng 33%), Trần (~10%), Lê (~8%), Phạm (~6%), Phan (~4%) và Hoàng (~3%), thể hiện sự phân bổ họ không đều của người Việt. Tên đệm và tên gọi phản ánh xu hướng đặt tên theo thế hệ và theo vùng miền. Cụ thể, các tên truyền thống gắn với các đức tính và giá trị (Văn, Thị, Minh, Hùng) phổ biến hơn ở các thế hệ lớn tuổi, trong khi các tên hiện đại xuất hiện nhiều hơn ở thế hệ trẻ. 106.572 họ tên đầy đủ duy nhất được tạo ra trong 1.000.000 bản ghi.

–

The names in this dataset are based on real naming data from Vietnam. The most common Vietnamese surnames are Nguyễn (approximately 33%), Trần (~10%), Lê (~8%), Phạm (~6%), Phan (~4%) and Hoàng (~3%), reflecting the highly uneven distribution characteristic of Vietnamese surnames. Middle names and given names reflect generational and regional naming trends: traditional names associated with virtues and values (Văn, Thị, Minh, Hùng) are more frequent among older personas, while more modern names appear more commonly among younger generations. 106,572 unique full names generated across 1,000,000 records.

## Phân bố độ tuổi (Age Distribution)

Cấu trúc tổng thể cho thấy quá trình chuyển đổi nhân khẩu học của Việt Nam, từ dân số trẻ sang dân số có tỷ lệ người trung niên ngày càng tăng. Nhóm tuổi chiếm tỷ lệ lớn nhất tương ứng với những người trưởng thành sinh ra trong thời kỳ hậu Đổi mới, phản ánh tỷ lệ sinh cao vào cuối những năm 1980 và đầu những năm 1990. Các nhóm tuổi trẻ chiếm tỷ lệ nhỏ hơn và sự phân bố thu hẹp phản ánh tỷ lệ sinh giảm dần trong những năm 2000. Phân bố giới tính tương đối cân bằng ở các nhóm tuổi trẻ và trung niên.

–

The overall structure reflects Vietnam's ongoing demographic transition from a young population toward one with a growing share of middle-aged adults. The thickest age group corresponds to adults born during the post-reform period, reflecting higher birth rates in the late 1980s and early 1990s. Younger age cohorts show a narrowing that reflects declining birth rates through the 2000s. The sex distribution is relatively balanced across younger and middle-aged groups.

<center>
  <img src="images/nemotron_personas_vietnam_age_distribution.png" width="700px">
  <br><br>
  <img src="images/nemotron_personas_vietnam_age_group_distribution_urban_rural.png" width="700px">
  <br><em>Age distribution pyramid — showing the proportion of male (Nam) and female (Nữ) personas across age brackets from 18, with the sex ratio and the urban (Đô thị) vs. rural (Nông thôn) split anchored to the Statistical Summary Book of Viet Nam 2024.</em>
</center>

## Tình trạng hôn nhân theo nhóm tuổi (Marital Status by Age Group)

Tỷ lệ chưa kết hôn cao ở nhóm 18–24 tuổi và giảm dần khi độ tuổi tăng. Xu hướng kết hôn muộn, đặc biệt ở các khu vực đô thị lớn như Hà Nội và Hồ Chí Minh, được thể hiện rõ trong phân bố dữ liệu. Tỷ lệ góa vợ/chồng tăng theo dự kiến ở các nhóm tuổi lớn hơn, đặc biệt là ở phụ nữ do tuổi thọ cao hơn.

–

The proportion of unmarried individuals is high in the 18–24 age groups and decreases with age. The trend toward later marriage, particularly in major urban centers like Hà Nội and Hồ Chí Minh City, is reflected in the data distribution. Widowhood rates increase as expected in older age groups, particularly among women given longer life expectancy.

<center>
  <img src="images/nemotron_personas_vietnam_marital_status_distribution_rural.png" width="700px">
  <br><br>
  <img src="images/nemotron_personas_vietnam_marital_status_distribution_urban.png" width="700px">
  <br><em>Heatmap of the four marital status categories (Độc thân, Đã kết hôn, Ly hôn, Góa) by age group — illustrating household formation patterns consistent with GSO 2024 Census distributions and urban-rural variation.</em>
</center>

## Trình độ học vấn theo nhóm tuổi (Education Level by Age Group)

Phân bố trình độ học vấn theo nhóm tuổi tại Việt Nam cho thấy sự khác biệt rõ rệt giữa các thế hệ. Ở thế hệ trẻ từ 18–34 tuổi, tỷ lệ tốt nghiệp trung học phổ thông và đại học ngày càng tăng, đặc biệt tại các đô thị lớn. Ở nhóm từ 55 tuổi trở lên, tỷ lệ đạt trình độ tiểu học hoặc chưa tốt nghiệp tiểu học cao hơn, phản ánh khả năng tiếp cận giáo dục hạn chế trong quá khứ. Sự chênh lệch giữa khu vực thành thị và nông thôn thể hiện rõ rệt ở mọi nhóm tuổi.

–

The distribution of educational attainment by age group in Vietnam shows clear generational differences. Among the younger generation aged 18–34, rates of high school completion and university education are increasing, especially in major cities. For those aged 55 and above, the proportion with only elementary education or below is higher, reflecting historically limited access to education. Urban-rural disparities are pronounced across all age groups.

<center>
  <img src="images/nemotron_personas_vietnam_education_distribution.png" width="700px">
  <br><em>Heatmap of education levels by age group — showing generational educational attainment shifts consistent with GSO data, from lower attainment in older rural cohorts to higher university rates among younger urban cohorts.</em>
</center>

## Phân bố trình độ học vấn theo khu vực địa lý (Geographic Intricacies of Education Attainment)

Trình độ học vấn chênh lệch rõ rệt giữa 34 tỉnh, thành phố. Tỷ lệ người trưởng thành có bằng đại học trở lên cao nhất ở Thành phố Hồ Chí Minh (31,2%), Thành phố Huế (26,1%) và Thủ đô Hà Nội (25,7%); thấp nhất ở Lai Châu (3,7%), Tuyên Quang (4,8%) và Sơn La (5,0%), so với mức 17,0% của cả nước. Khoảng cách giữa đô thị và nông thôn cũng rất lớn: 31,5% ở khu vực đô thị so với 7,9% ở khu vực nông thôn.

–

Educational attainment varies sharply across the 34 provinces and centrally-administered municipalities. The share of adults holding a university degree or higher is highest in Hồ Chí Minh City (31.2%), Huế (26.1%) and Hà Nội (25.7%), and lowest in Lai Châu (3.7%), Tuyên Quang (4.8%) and Sơn La (5.0%), against 17.0% nationally. The urban-rural gap is equally wide: 31.5% in urban areas against 7.9% in rural ones.

<center>
  <img src="images/nemotron_personas_vietnam_education_map.png" width="700px">
  <br><em>Choropleth map and ranked bar chart of educational attainment by province — the 34 administrative units in force after the 2025 merger.</em>
</center>

## Danh mục nghề nghiệp (Occupational Categories)

Lao động chuyên môn và lao động hỗ trợ chiếm tỷ lệ đáng kể trong tập dữ liệu, thể hiện sự dịch chuyển kinh tế từ nông nghiệp sang dịch vụ và sản xuất. Lĩnh vực nông nghiệp vẫn chiếm tỷ lệ lớn hơn ở các tỉnh nông thôn. Nghề nghiệp thuộc lĩnh vực thương mại và bán lẻ, bao gồm thương mại điện tử đang phát triển mạnh, chiếm một tỷ lệ đáng kể. Lĩnh vực sản xuất và chế biến gia tăng mạnh mẽ tại các trung tâm công nghiệp như Đồng Nai và Hải Phòng. Tập dữ liệu gồm 144 nghề nghiệp chi tiết, được ánh xạ sang 10 nhóm nghề chính theo ISCO-08. So với Bảng 52 của Niên giám Thống kê tóm tắt 2024, nhóm lao động giản đơn chiếm 5,1% số người có việc làm so với 24,6% trên thực tế, do danh mục nghề nghiệp chưa bao gồm các công việc như giúp việc gia đình, bốc vác hay thu gom phế liệu; phần chênh lệch chủ yếu rơi vào nhóm dịch vụ và bán hàng.

–

Professionals and service workers account for a significant share of the dataset, reflecting Vietnam's transitioning economy from agriculture toward services and manufacturing. The agricultural sector still accounts for a larger share in rural provinces and delta regions. Commerce and retail occupations, including the growing e-commerce sector, represent a significant portion. The manufacturing and processing sector is prominently represented in industrial centers such as Đồng Nai and Hải Phòng. The dataset covers 144 detailed occupations, mapped to the 10 ISCO-08 major groups. Against Table 52 of the *Statistical Summary Book of Viet Nam 2024*, elementary occupations account for 5.1% of employed personas versus 24.6% in reality, because the occupation vocabulary has no domestic worker, porter or waste collector; the difference is absorbed mainly by services and sales.

<center>
  <img src="images/nemotron_personas_vietnam_occupation_tree_map.png" width="700px">
  <br><br>
  <img src="images/nemotron_personas_vietnam_occupation_gso_comparison.png" width="700px">
  <br><em>Treemap of the 144 occupations grouped by ISCO-08 major group, and the dataset's occupation structure compared with Table 52 of the GSO Statistical Summary Book of Viet Nam 2024.</em>
</center>


# Cách sử dụng (How to use it)

Người dùng có thể tải tập dữ liệu bằng các dòng mã sau.

–

You can load the dataset with the following lines of code.


```python
from datasets import load_dataset

# Personas tiếng Việt – Vietnamese personas
nemotron_personas = load_dataset("nvidia/Nemotron-Personas-Vietnam", split="train")
```

# Đặc điểm tập dữ liệu (Dataset Characterization)

## Phương pháp thu thập dữ liệu (Data Collection Method)
* Kết hợp: Con người, Tổng hợp, Tự động (Hybrid: Manually-Collected, Synthetic, Automated)

## Phương pháp gán nhãn (Labeling Method)
* Không áp dụng (Not Applicable)

## Định dạng tập dữ liệu (Dataset Format)
* Văn bản (Text)

## Định lượng tập dữ liệu (Dataset Quantification)
* Số lượng bản ghi: 1.000.000 bản ghi, 6.000.000 mô tả personas (Total records: 1,000,000 records, 6,000,000 persona descriptions)
* Tổng dung lượng dữ liệu: 2,25 GB (Total data storage: 2.25 GB)


# Cân nhắc về yếu tố đạo đức (Ethical Considerations)

NVIDIA tin rằng [AI Đáng Tin Cậy](https://www.nvidia.com/en-us/ai-data-science/trustworthy-ai/) là trách nhiệm chung và chúng tôi đã thiết lập các chính sách và quy trình thực hành để hỗ trợ phát triển cho nhiều ứng dụng AI. Các nhà phát triển có thể tải xuống và sử dụng theo điều khoản dịch vụ của chúng tôi. Chúng tôi khuyến khích các nhà phát triển thực hiện đánh giá nội bộ nhằm đảm bảo tập dữ liệu này đáp ứng các yêu cầu đặc thù của ngành và các ứng dụng tiềm năng, đồng thời xác định các trường hợp không thể áp dụng.

Vui lòng báo cáo các lỗ hổng bảo mật hoặc các vấn đề liên quan đến AI của NVIDIA [tại đây](https://www.nvidia.com/en-us/support/submit-security-vulnerability/).

–

NVIDIA believes [Trustworthy AI](https://www.nvidia.com/en-us/ai-data-science/trustworthy-ai/) is a shared responsibility and we have established policies and practices to enable development for a wide array of AI applications. Developers should work with their internal developer teams to ensure this dataset meets requirements for the relevant industry and use case and addresses unforeseen product misuse.

Please report quality, risk, security vulnerabilities or NVIDIA AI Concerns [here](https://www.nvidia.com/en-us/support/submit-security-vulnerability/).

# Trích dẫn (Citation)

Nếu bạn thấy dữ liệu hữu ích, vui lòng trích dẫn:

–

If you find the data useful, please cite:

```
@software{nvidia/Nemotron-Personas-Vietnam,
  author = {Thanh-Tung, Hoang and Hoang, Tuan-Anh and Le-Dinh, Duy and Nguyen, Thuy-Duong and Le, Van and Tran, Quan Minh and Tong, Vu and Nguyen, Que and Juluru, Nirmal Kumar and Prayaga, Shyamala and Sharabiani, Ashton and Acharya, Evan and Sadeghi, Bardiya and Jennings, Will and Praveen, Kiran and Corneil, Dane and Meyer, Yev},
  title = {Nemotron-Personas-Vietnam: Synthetic Personas Aligned to Real-World Distributions for Vietnam},
  month = {October},
  year = {2026},
  url = {https://huggingface.co/datasets/nvidia/Nemotron-Personas-Vietnam}
}
```
