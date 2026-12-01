# Writer structure v1 — six-case development reading

Date: 2026-11-29. Run: `artifacts/rich/writer_structure_v1`. Codex read every
one of the66 new text fields against the66 original fields, the frozen life
records and relevant selected components. This is an unblinded development
before/after reading by an agent, not an independent human evaluation or a new
inference judge. No inference, code changes, source changes or per-person
rewrites were performed for this review.

**Result: this prompt-only experiment does not solve the structural repetition.**
It retains rich eleven-field coverage and changes some allocations and lengths,
but most paragraph logic survives. Background sections become even more uniformly
origin-first. Several source-scope errors in the life records are repeated
despite explicit instructions not to copy them. The evidence does not support
promoting this prompt as the successful new writer recipe.

## Comparison conditions

The six indices were declared before inference:0Stig,1Julia Abied,2Anton,
7Anneli,11Jacob and15Caroline. All six completed with all11 fields and no
reported shape-validation errors. All results remain `completed_unreviewed` and
`automatically_selected=false`; this reading does not mutate those receipts.
The writer is `nvidia/google/gemma-4-31b-it`, temperature0.7, with one attempt per
case. The replacement system prompt is the intervention. I verified for all six
that the user-message bytes match the original-user-content hash in `cases.json`:
the base, components, life record, field names and style examples are unchanged.

The system explicitly allows material-dependent structure, distinguishes
background/context from a religion/heritage list, discourages generic competence
and exercise justifications, and says current non-use is not lifetime abstention.
Those instructions therefore cannot be assumed effective merely because they
are present. This is one draw per case with a deliberately selected small set;
the observed differences are not a causal effect estimate or a universal failure
claim about the model.

| Case | Original words | New words | What the added/reduced space mainly does |
| --- | ---: | ---: | --- |
|0Stig|477|491|Expands background with existing timeline events; compresses work, exercise and arts; keeps the same major templates.|
|1Julia Abied|443|495|Expands the main portrait into two paragraphs, moves some interests there; ambitions and travel become one sentence each.|
|2Anton|437|540|Expands lists and explanations; moves alcohol from food into health; does not develop a more particular work search or food routine.|
|7Anneli|595|617|Reorders familiar material and adds a negative blood-pressure observation; keeps origin/music, religion and hardship explanations.|
|11Jacob|460|544|Expands the main portrait and hobby inventory; health is compressed to16words; inherited grammar and union-benefit wording persist.|
|15Caroline|562|518|Compresses skills and ambition, adds a lunch action to work; repeats the same routines and household ambiguity.|

The total rises2974→3205words; the median468.5→529. This preserves substantial
coverage but is not, by itself, evidence of better richness. Much of the extra
space repeats or relocates existing items rather than developing connected
experiences.

## Structure across the same six cases

These are descriptive diagnostics using the same case-level rules as
`DEV05_CROSS_FIELD_STRUCTURE.md`; they are not target quotas.

| Pattern | Original | New | Reading |
| --- | ---: | ---: | --- |
|Main portrait begins with home/household|6/6|6/6|No improvement in the dominant opening.|
|Background begins with birthplace/upbringing/migration|3/6|6/6|A still more uniform replacement template.|
|Background includes religion/membership/practice|6/6|6/6|Not inherently wrong; the paragraph still often inventories these items.|
|Ambitions has exactly two sentences|6/6|4/6|Julia and Caroline shorten; the other four keep the same logic.|
|Sports opens literally “För att”|2/6|3/6|Anton acquires a fitness-justification opening.|
|Main portrait has more than one paragraph|0/6|2/6|Julia and Jacob; the break does not itself create a different story structure.|
|Food contains alcohol|5/6|4/6|Anton moves the drinking summary into health; no consumption change is implied.|
|Work mentions union membership|3/6|3/6|Stig, Jacob and Caroline retain their familiar membership explanations.|

Background is the clearest failed objective. The first sentences now introduce
Stig's Swedish upbringing, Julia's Swedish birth/upbringing and nuclear family,
Anton's migration, Anneli's German birth/migration, Jacob's parents' origins and
Caroline's Swedish upbringing/parents. All then proceed into religion or practice.
Stig's widowhood and parenthood offer more history, but they are appended after
the religion/holiday inventory rather than organizing a meaningful account.
The change does not establish the broader “Bakgrund och sammanhang” treatment
the user requested.

The field-specific improvements are modest: Caroline's work now includes making
lunch with clients, her skills paragraph uses the planning tools directly, and
Julia's hobbies start from her stone/shell collection. Shorter ambition/travel
fields can be appropriate. None of these requires removing contented lives or
adding hardship.

## Individual readings and error attribution

### Stig

All11 fields remain filled. The main portrait retains home→economy→colleagues→
family gesture→film. “möblerna från70-talet påminner om ett långt liv” adds a
generic narrator interpretation rather than useful detail. The union paragraph,
no-career-goals declaration, functional exercise opening, no-holiday/home
preference and food/alcohol ending all survive. The woodwork remains concrete;
replacing “skicklig” with “vant handlag” changes the compliment more than the
representation of skill.

Newly visible but **already present in the frozen life** are retirement at65,
first parenthood at30 and widowhood at78. These should not be attributed to the
new writer as invented events. The existing life d24's “aldrig rökt eller snusat”
again appears in health although the components only establish current non-use.
Life d03's twice-weekly reserve walks again conflict with annual-but-not-quarterly
reserve attendance; weekly outdoor exercise alone cannot establish those reserve
visits. Church-leaving history from d16 and no holiday of any duration from d34
also remain stronger than the source anchors. Their propagation is a failure to
honour the new semantic instructions, not a new source error created here.

The added upbringing phrase is a writer elaboration, not an observed consequence
of Swedish birth. No major new diagnosis, family member or crime is introduced.
The prose is mostly readable, but the life and structure are not materially
improved.

### Julia Abied

The main portrait grows81→143words and gets two paragraphs. Dog brushing,
walking before homework and friendship with Saga all exist in the life record;
they are not new major facts. Moving books/tablet play into the portrait lets the
hobby field focus more on collecting. This is a small improvement in allocation,
although the introduction still opens with age/home/family and then lists
activities. The useful action sequence helping Leo remains mostly summarized;
the life also supplied pointing at letters and a high-five, offering more
connected material than the text uses.

The one-sentence veterinary ambition is adequate. The water-after-match habit
remains, but its empty “oavsett matchresultat” contrast is removed. On the other
hand, “Kreativiteten tar sig uttryck” and “pedagogiskt tålamod” add abstract praise.
“genom läsboken genom att” is clumsy, and “intresse för djurs vård” is unnatural
phrasing. This is not uniformly better Swedish.

No new family-wide faith or baptism claim is introduced, unlike a separate
writer-model experiment. The confirmation plan is inherited from life d08,
where it was already linked too directly to membership; the issue belongs to
the input life/provenance. The packed sandwich becomes “en del av sin dagliga
lunch” although d35 only says she packs it. That is a new ordinary meal detail,
not a proven contradiction or a major demographic change; it should not be
misrepresented as measured school provision. The birth/upbringing/nuclear-family
opening adds no meaningful background context.

### Anton

The longer text remains organized around residence, relationship, celebrations,
money, friends and politics. Sewing is still the strongest concrete content:
measurement and repeated fitting are retained. More formal language—“genomföra
flera provningar under processens gång för att säkerställa passformen”—does not
make that action more natural. Work is a generic search-for-opportunities
summary, and ambitions repeats stable job/income. Food drops the alcohol tail
and connects cooking to his partner, but still offers no meal or practical food
detail beyond “råvaror från både Sverige och Kosovo”.

“Han lever hälsosamt” is a **new evaluative generalization**, built around the
retained non-smoking/low-drinking facts. It is not a measured overall lifestyle
assessment and adds the very positive narrator gloss being avoided. The new
sport opening “För att hålla sig i form” also reinforces the shared template.
The cultural sentence “Trots att han inte har någon religiös tillhörighet,
tror inte på Gud och inte är medlem …” is syntactically awkward and treats a
possible mixture as needing a contrastive explanation.

Exact arrival at17 and about nine years in Sweden are **inherited** from the
timeline/d01, not invented by this writer. They still cannot be derived from
cumulative residence5–9years and latest residence ground alone. A few nature
outings per year comes from life d15 and conflicts with the selected monthly
outdoors category; the previous prose had avoided that exact frequency, so this
is a previously existing life error newly made explicit in the final text.
Being without work is likewise already the life model's activity choice, not
established by absence from the employee register. “ser en dokumentär” after the
quarterly cinema phrase is compatible with the separate quarterly documentary
state; it is not an additional frequency error.

### Anneli

The portrait still inventories home, volunteering, friends, budget, distress,
politics and prayer. The final prayer that “ger henne styrka i tillvaron”, the
career field's better “stöttepelare” and arts as recovery are copied or closely
paraphrased from the life. More words do not make these more individual. The
statement “tar fram instrumentet” for piano playing is awkwardly literal. Moving
rare photography to hobbies and Swedish films to arts largely redistributes
the same list.

Birth/migration, parental loss and religious importance are existing components
plus modelled timeline details. Father dying at15 is not a newly invented tragedy
here. The explanation “Hennes tyska ursprung märks i hennes förkärlek för klassisk
musik, särskilt Bach och Beethoven” is **inherited from d17**; it remains an
unwarranted source-derived explanation and directly ignores the new prompt's
warning that birthplace does not automatically explain musical taste. Her actual
musical preference is allowed; its attribution to nationality is the problem.

The meat/fish-to-legumes explanation again drops the vegetarian-alternative
scope of E216 (life d22). The short-trip account again fails to make the source's
at-least-week holiday duration explicit (d25); a short trip could last a week,
so it should be called under-specified rather than arithmetically impossible.
Drug use “men det påverkar inte hennes funktionsförmåga” is inherited from d28;
a below-threshold screening state does not prove absence of any daily effect.
New mention of no reported high blood pressure **is supported by the base's
negative selected indicator**, though it restores the health-form style. It is
not an invented clean bill of health.

### Jacob

Two main-portrait paragraphs add friends, politics and celebrations rather than
altering the residence/economy opening. Work and technical explanation remain
concrete enough, but the skill paragraph again certifies a developed ability.
The union still exists “För att ha en trygg anställning”. Hobbies expands to
media, associations, board games and Eurovision, intensifying the inventory.
The food section becomes more entirely about family celebrations, not weekday
food. Health drops unsupported blanket statements about stress/sleep and retains
only supported general/mental wellbeing; that narrower16-word field is an
improvement in scope, though not evidence of richer health context.

“Hemmet delas han med två katter” preserves the original ungrammatical construction
with one noun replaced. “Verktyg och hårdvara” also remains an awkward retail
description. The foreign-set television preference is **in the life d08**; this
is not a new writer change even though the baseline had called them foreign
series. Gym attendance alongside inability to afford regular paid leisure still
needs contextual interpretation, but the gym could be free/funded; the reading
does not call the combination impossible or require removing exercise.

The source-selected Christian affiliation is omitted rather than changed.
Personal nonbelief, Church membership and family celebrations remain compatible;
no parent's Muslim faith is inferred. Birthplace/parent education→religion/
traditions again dominates background. There is no demonstrated new major
family/identity contradiction here.

### Caroline

The brief work lunch and direct whiteboard description improve practical
substance and remove some skill praise. The ambition field is a single sentence,
but “naturligt nästa steg” preserves the old professional-development formula.
Background moves from personal religion to origin/parents followed by the same
religion bundle. Food combines work pasta, midsummer cake and the alcohol ending;
ordinary home meals are still absent. More health text includes the grammatical
error “ingen nikotin”.

The two-registered-own-children versus three socially described children issue is
**inherited** from the life. It could be coherent foster/step/social parenthood,
but neither writer specifies that distinction. Source economic-ease ambiguity
and social-meal affordability narrowed to eating out are also inherited. The
week-long coastal cottage holiday is kept; past participation and current
unaffordability need not be contradictory. No new depression diagnosis is added.

“Ingen nikotin” restates the life d29's blanket non-use and extends beyond the
three observed smoking/snus/vaping domains; this was absent from the baseline
prose but is another input-life assertion newly exposed, not newly created by
this writer. The writer adds an inference of Swedish upbringing from the origin
facts; it is plausible ordinary history, not a source-observed upbringing.

## Interpretation and next bounded step

This experiment shows that a longer explicit style instruction with unchanged
life material is insufficient in these cases. It does **not** prove that the
eleven-field format must go, that rich ordinary fiction should be restricted, or
that more adversity would help. The prose still has breadth, age-appropriate
material and both contented and burdened lives. The failures are repeated
disposition, generic explanatory language and propagation of incompatible or
overclaimed input details.

The next test should change the life material or its presentation, using the
same existing life/writer stages, rather than adding more prohibited phrases or
an extra reviewer/rewrite loop. Preserve measured semantics as constraints and
make linked actions, relationships and history legible as material the writer
can choose from. Correctly distinguish measurement from ordinary elaboration
before asking the writer to reconcile contradictory text. The raw life already
contains some usable sequences, especially for Julia; reordering isolated
sentences has not reliably made the writer use them.

Keep this experiment as a failed development check for the structural objective,
with the limited successes above. Do not auto-select its outputs, claim a human
quality pass, or treat extra words as acceptance. The current single classifier
policy remains unchanged by this review.

## Frozen receipts

| File | SHA256 |
| --- | --- |
|`manifest.json`|`23bec0f9de4a3562207d63956e3d4218eb66e74ac8f401227c3ee5b84109a92d`|
|`cases.json`|`64c88c063686b380b8cd5f24d981e14f6ee4d7b961312573c7da9811af582ebc`|
|`system.txt`|`c843639da917021ffb8c005ea771200f6479bfa6dee7362a91933a55f1b7d5b8`|
|`results/095f7fa94d2cfc625caef9e793c87902.json`|`9357ea444ba5d2d4868ac0471ee5c5c848bea985b1f3d063531a2a6e1524d009`|
|`results/e27c54f48a2e00c1ad7f26a76d3e7f60.json`|`67807785468d3b25bec7992160a6ffcdf55c39eab59e8ab38dfc6a91475a7b00`|
|`results/0a3d014767d88a6343e621adbad7091f.json`|`4fda1fdb79a120bdc494993ca9f9c6435362bf10efb28ca295813d5941a380de`|
|`results/5e5ef974cca103bfd55ede18bf5a0b4d.json`|`cc05735fc65e4f01036c66a2cb3372dcc721de603b766e71d3102b10cefc22e1`|
|`results/340cba89bdf1bdc6ceea155df3148d1d.json`|`8befbf029b6f209d94d36c1bb988668c8dedb0d73486e26b35eb08a0193cced5`|
|`results/87c54dce08bbb73fb8947b898931eeca.json`|`8d67a57ece1f89fbeca513db1535e405706c3e3a9a697fe78152ad1777449bf6`|
