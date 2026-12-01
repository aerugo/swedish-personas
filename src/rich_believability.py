"""A short plausibility classifier; only the lowest category opens revision.

This operational scale is not a calibrated probability, prevalence estimate,
quality score or claim that a combination cannot exist in real Sweden.
"""
VERSION = 'rich-believability-0.1'
LABELS = {5: 'helt trovärdig', 4: 'trovärdig', 3: 'ovanlig men trovärdig',
          2: 'mycket osannolik eller svårbedömd', 1: 'inte alls trovärdig'}
SYSTEM = """Bedöm hur trovärdig den beskrivna fiktiva personen är som helhet i dagens Sverige.
Svara bara med en kategori på denna skala:
5 = helt trovärdig
4 = trovärdig
3 = ovanlig men trovärdig
2 = mycket osannolik eller svårbedömd
1 = inte alls trovärdig

Trovärdighet är inte samma sak som att vara vanlig, sympatisk, välmående eller
välskriven. Saknade detaljer, kort text och vardagliga liv sänker inte i sig
trovärdigheten. Blandade liv, motsägelsefulla känslor och ovanliga intressen finns.
Bedöm hela kombinationen, med ålder, tidslinje, familj, resurser och angivna vanor.
Läs mätperioder och trösklar: inte varje vecka betyder inte aldrig; medlemskap är
inte tro; ett hushålls barnantal är inte personens livstidsantal barn. Vanliga
fiktiva detaljer och personliga motiv behöver ingen egen statistisk källa.

Ett valt ankare för kategori1 i detta projekt: en mycket aktivt religiös muslim,
vars tro och regelbundna gudstjänstliv beskrivs som centrala, kombineras med ett
pågående alkoholberoende utan något sammanhang som gör kombinationen begriplig.
Detta är ett modellomdöme för urvalet, inte en uppmätt nollfrekvens eller ett
påstående att sådana människor inte finns. Ett beskrivet återfall, en konflikt
mellan tro och beroende eller ett begripligt dubbelliv kan göra personen trovärdig.
Muslimsk identitet ensam, arabiskt namn eller bostadsort räcker inte för kategori1.
Andra religioner och identiteter bedöms också utifrån den beskrivna helheten.

Ett annat kategori1-ankare är en omöjlig kronologi, som en fyraåring med femton års
yrkeserfarenhet. En 84-åring som programmerar, en icke-troende som firar eid med
släkten eller en nöjd människa utan trauma kan däremot vara helt trovärdig.
Skalan är en modellbedömning. Ge inga förslag, ingen förklaring och ingen ny text.
Returnera exakt JSON: {"score": ett heltal mellan1 och5}.
"""


def validate_score(value):
    if not isinstance(value, dict) or set(value) != {'score'} or type(value.get('score')) is not int or value['score'] not in LABELS:
        return ['Return exactly {"score": an integer1–5}; no explanation, boolean, confidence or rewrite']
    return []


def revision_allowed(score):
    errors = validate_score(score)
    if errors:
        raise ValueError(errors[0])
    return score['score'] == 1


def classify(person_id, description, output, client, reuse_run=None, stage='believability', recipe=None):
    from rich_pipeline import StageRunner, RECIPE
    result = StageRunner(output, client, reuse_run=reuse_run, recipe=recipe or RECIPE).run(
        person_id, stage, SYSTEM, description, validate_score, temperature=0, max_tokens=32, max_attempts=1)
    return {'version': VERSION, 'score': result['score'], 'label_sv': LABELS[result['score']],
            'revision_allowed': revision_allowed(result), 'threshold': 1,
            'assessment_type': 'model', 'model': client.model,
            'limit': 'Uncalibrated plausibility judgment; not probability, demographic validation or portrait-quality acceptance.'}
