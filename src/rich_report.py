"""Build an offline, reader-first report from a rich biography run.

Usage: python src/rich_report.py --run artifacts/rich/dev01 --output report.html
Only the Python standard library is required. No inference or network requests.
"""
import argparse
import hashlib
import html
import json
import re
import statistics
from collections import Counter
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
FIELDS = (
    'persona', 'cultural_background', 'professional_persona', 'skills_and_expertise',
    'hobbies_and_interests', 'career_goals_and_ambitions', 'sports_persona',
    'arts_persona', 'travel_persona', 'culinary_persona', 'healthcare_persona',
)
LABELS = dict(zip(FIELDS, (
    'Porträtt', 'Bakgrund och sammanhang', 'Arbetsliv och vardag', 'Kunskaper och färdigheter',
    'Intressen och fritid', 'Planer och ambitioner', 'Idrott och rörelse',
    'Konst och kultur', 'Resor', 'Mat och matlagning', 'Hälsa och vård',
)))
ORIGINS = {
    'empirical_assignment': 'Statistiskt tilldelat',
    'model_plausibility_edit': 'Ändrat av rimlighetsmodell',
    'model_prior_assignment': 'Modellantagande',
    'fictional_elaboration': 'Fiktiv vardagsdetalj',
    'derived': 'Härlett',
}


def escape(value):
    return html.escape(str(value), quote=True)


def display(value):
    if value is None:
        return 'Ej angivet'
    if isinstance(value, (dict, list)):
        return json.dumps(value, ensure_ascii=False)
    if isinstance(value, bool):
        return 'ja' if value else 'nej'
    return str(value)


def paragraphs(value):
    return ''.join('<p>' + escape(p.strip()) + '</p>' for p in re.split(r'\n\s*\n', str(value)) if p.strip())


def safe_url(value):
    """Only ordinary absolute HTTP(S) publisher links become clickable."""
    if not isinstance(value, str) or any(ord(c) < 33 for c in value):
        return None
    try:
        u = urlsplit(value)
        if u.scheme.lower() not in ('https', 'http') or not u.hostname or u.username or u.password:
            return None
        # Reject malformed ports and backslash parser ambiguities.
        _ = u.port
        if '\\' in value:
            return None
        return value
    except ValueError:
        return None


def link(url, label):
    valid = safe_url(url)
    if valid:
        return '<a href="' + escape(valid) + '" target="_blank" rel="noopener noreferrer">' + escape(label) + '</a>'
    return escape(label)


def raw_details(title, data):
    return '<details><summary>' + escape(title) + '</summary><pre>' + escape(json.dumps(data, ensure_ascii=False, indent=2)) + '</pre></details>'


def work_panel(profile):
    """Read the saved shared work input; do not infer a job from biography text."""
    context, record = profile.get('established_work'), profile.get('work_record')
    if not isinstance(context, dict) and not isinstance(record, dict):
        return ''
    context, record = context or {}, record or {}
    status = record.get('status', context.get('status', 'status_missing'))
    labels = {'validated': 'Arbetsprofil sparad efter schemakontroll',
              'occupation_not_established': 'Ingen fastställd yrkesgrupp för uppgiftsurvalet',
              'catalogue_unavailable': 'Katalogunderlag saknas eller räcker inte',
              'catalogue_role_mismatch': 'Modellen rapporterade att katalogen inte passar rollen'}
    parts = ['<details class="work-profile"><summary>Arbetsprofil och veckans uppgifter</summary>',
             '<p><strong>', escape(labels.get(status, status)), '.</strong></p>',
             '<p>Detta arbetsunderlag fastställs före livsunderlaget och används också vid skrivningen. '
             'Yrkesgruppens tilldelning och kataloguppgifterna är underlag; titel, arbetsplats, '
             'verktygsval, utförande och tidsandelar är modellskapade för den fiktiva personen. '
             'Schemakontroll bevisar inte att rollen eller texten är sakligt riktig.</p>']
    work = context.get('work', record.get('work'))
    if isinstance(work, dict):
        for key, label in (('job_title', 'Yrkestitel'), ('workplace', 'Arbetsplats'), ('seniority', 'Erfarenhet')):
            if work.get(key):
                parts.append('<p><strong>' + label + ':</strong> ' + escape(work[key]) + '</p>')
        if context.get('occupation_code', record.get('occupation_code')):
            parts.append('<p class="small muted">SSYK: ' + escape(context.get('occupation_code', record.get('occupation_code'))) + '</p>')
        if work.get('tools'):
            parts.append('<p><strong>Verktyg och system:</strong> ' + escape(', '.join(str(t) for t in work['tools'])) + '</p>')
        parts.append('<p class="small">Andelarna fördelar en modellerad arbetsvecka. De är inte uppmätta svenska tidsandelar. '
                     'Alla uppgifter behöver inte nämnas i biografierna.</p><ul class="plain">')
        for task in work.get('tasks', []):
            parts.append('<li class="component"><strong>' + escape(task.get('task_id', 'Uppgift')) + '</strong> · '
                         + escape(display(task.get('share_percent'))) + ' %')
            if task.get('task'):
                parts.append('<p><strong>Katalogens uppgift:</strong> ' + escape(task['task']) + '</p>')
            else:
                parts.append('<p class="small muted">Katalogens ordalydelse finns inte i den sparade arbetskontexten.</p>')
            parts.append('<p><strong>Personens utförande:</strong> ' + escape(task.get('detail', 'Ej angivet')) + '</p>')
            if task.get('computer_based') is not None:
                parts.append('<p class="small muted">Datorbaserad enligt katalogen: ' + escape(task['computer_based']) + '</p>')
            parts.append('</li>')
        parts.append('</ul>')
    else:
        parts.append('<p>Detaljerat arbete är inte fastställt här. Det betyder inte att personen är arbetslös. '
                     'Grundpostens sysselsättning och den sparade orsaken behöver läsas var för sig.</p>')
    problem = record.get('problem')
    if isinstance(problem, dict) and problem.get('reason'):
        parts.append('<p><strong>Modellens skäl:</strong> ' + escape(problem['reason']) + '</p>')
    elif problem:
        parts.append('<p><strong>Sparad orsak:</strong> ' + escape(display(problem)) + '</p>')
    parts.append(raw_details('Sparat arbetsunderlag och ursprung', {'work_record': record, 'established_work': context}))
    parts.append('</details>')
    return ''.join(parts)


def material_panel(profile):
    """Expose the opening selection as an instruction, never achieved variety."""
    plan = profile.get('entrypoint_plan')
    if not isinstance(plan, dict):
        return ''
    notes = profile.get('life_record', {}).get('details', [])
    chosen = plan.get('selected')
    parts = ['<details class="life-material"><summary>Livsanteckningar och vald bakgrundsingång</summary>',
             '<p>Sparade livsanteckningar: <strong>', str(len(notes)), '</strong>. Kandidater i ingångsdragningen: <strong>',
             str(len(plan.get('candidate_ids', []))), '</strong>.</p>',
             '<p>Livsbyggaren markerar öppningsmöjligheter i personens egna anteckningar. '
             'Kod väljer en av de behöriga kandidaterna med ett sparat berättelsefrö. '
             'Valet ändrar inte personens egenskaper och kräver inget extra modellanrop. '
             'Detta är en skrivinstruktion, inte bevis för en varierad eller lyckad inledning. '
             'Antalet anteckningar mäter inte deras kvalitet.</p>']
    if isinstance(chosen, dict):
        parts.append('<p><strong>Valt stoff för Bakgrund och sammanhang · ' + escape(chosen.get('detail_id', ''))
                     + '</strong></p>' + paragraphs(chosen.get('text', '')))
    elif plan.get('status') == 'no_eligible_candidate':
        parts.append('<p>Ingen behörig kandidat fanns. Skribenten får välja en naturlig början; ingen ersättningsingång har uppfunnits av koden.</p>')
    else:
        parts.append('<p>Ingen vald ingång är sparad. Status: ' + escape(display(plan.get('status'))) + '.</p>')
    parts.append('<p class="small muted">Berättelsefrö: ' + escape(display(plan.get('seed')))
                 + ' · Kandidat-id: ' + escape(', '.join(str(i) for i in plan.get('candidate_ids', []))) + '</p>')
    parts.append('<details><summary>Läs alla sparade livsanteckningar</summary><ul class="plain">')
    for note in notes:
        parts.append('<li class="component"><strong>' + escape(note.get('id', 'Anteckning')) + '</strong>'
                     + paragraphs(note.get('text', '')) + '</li>')
    parts.append('</ul></details>' + raw_details('Ingångsdragning, kandidater och innehållshash', plan) + '</details>')
    return ''.join(parts)


def read_json(path, default):
    return json.loads(path.read_text(encoding='utf-8')) if path.exists() else default


def load_run(run):
    run = Path(run)
    path = run / 'profiles.jsonl'
    if path.exists():
        profiles = [json.loads(line) for line in path.read_text(encoding='utf-8').splitlines() if line.strip()]
    else:
        profiles = [read_json(p, {}) for p in sorted((run / 'profiles').glob('*.json'))]
    diagnostics = read_json(run / 'narrative_diagnostics.json', {})
    for name, expected in diagnostics.get('input_hashes', {}).items():
        if name not in {'manifest.json', 'profiles.jsonl', 'sampled.json'} or hashlib.sha256((run / name).read_bytes()).hexdigest() != expected:
            raise ValueError('Narrative diagnostics do not match the displayed run: ' + name)
    reading = read_json(run / 'editorial_reading.json', {})
    if reading:
        expected = reading.get('profiles_jsonl_sha256')
        if not expected or not path.exists() or hashlib.sha256(path.read_bytes()).hexdigest() != expected:
            raise ValueError('Editorial reading does not match the displayed profiles')
    return {
        'profiles': profiles,
        'manifest': read_json(run / 'manifest.json', {}),
        'summary': read_json(run / 'summary.json', {}),
        'registry': read_json(run / 'registry.json', {}),
        'failures': read_json(run / 'failures.json', []),
        'sampled': read_json(run / 'sampled.json', []),
        'editor_conflicts': [{'id': p.parent.name, 'diagnostic': read_json(p, {})}
                             for p in sorted((run / 'stages').glob('*/editor_conflict.json'))],
        'narrative_diagnostics': diagnostics,
        'editorial_reading': reading,
    }


def reading_section(data):
    reading = data.get('editorial_reading')
    if not reading:
        return ''
    findings = ''.join('<li><strong>' + escape(f['title']) + '</strong> ' + escape(f['description']) + '</li>'
                       for f in reading.get('findings', []))
    return ('<section class="overview" id="editorial-reading"><span class="eyebrow">Läsning av de sparade texterna</span>'
            '<h2>Vad försöket visar – och vad som återstår</h2><p>' + escape(reading['summary']) + '</p>'
            '<p class="small muted">' + escape(reading['scope']) + '</p><ul>' + findings + '</ul>'
            + raw_details('Läsprotokoll och koppling till dessa filer', reading) + '</section>')


def fixed_conflicts_section(data):
    records = data.get('editor_conflicts', [])
    if not records:
        return ''
    people = {row.get('id'): row.get('base', {}) for row in data.get('sampled', [])}
    parts = ['<section class="overview" id="fixed-conflicts"><h2>Olösta invändningar mot fasta grunduppgifter</h2>',
             '<p>Modellen har ifrågasatt en kombination som den inte får ändra i denna etapp. '
             'Grunduppgifterna bevaras och personen stoppas före livsunderlag och skrivning. '
             'Detta är ett sparat modellomdöme, inte bevis för att kombinationen är omöjlig '
             'eller ett godkänt porträtt.</p>']
    for record in records:
        base = people.get(record['id'], {})
        parts += ['<h3>', escape(base.get('name', record['id'])), '</h3>',
                  '<p class="small muted">', escape(base.get('age', 'Okänd')), ' år · ',
                  escape(base.get('occupation') or 'Yrkesgrupp inte fastställd'), '</p>',
                  raw_details('Modellens invändning och bevarade kopplingar', record['diagnostic'])]
    return ''.join(parts) + '</section>'


def diagnostics_section(data):
    diagnostic = data.get('narrative_diagnostics')
    if not diagnostic:
        return ''
    classifier = diagnostic.get('usage_by_stage', {}).get('believability', {})
    execution = diagnostic.get('usage_by_execution', {})
    totals = execution.get('new_inference', diagnostic.get('usage_total', {}))
    rows = [
        ('Klassificeringar med sparat svar', classifier.get('requests_with_receipts', 0)),
        ('Klassificerarens indatatoken', classifier.get('prompt_tokens', 0)),
        ('Klassificerarens utdatatoken', classifier.get('completion_tokens', 0)),
        ('Personer där komponentredigering startade', diagnostic.get('editor_invocations', 0)),
        ('Personer med faktiskt ändrade komponenter', diagnostic.get('people_with_changed_components', 0)),
        ('Nya modellsvar i körningen' if execution else 'Samtliga sparade modellsvar i körningen', totals.get('requests_with_receipts', 0)),
        ('Nya anrop: indatatoken' if execution else 'Körningens indatatoken', totals.get('prompt_tokens', 0)),
        ('Nya anrop: utdatatoken' if execution else 'Körningens utdatatoken', totals.get('completion_tokens', 0)),
        ('Återanvända svar från tidigare körning', execution.get('reused_receipts', {}).get('requests_with_receipts', 0)),
        ('Personer med deklarerade större modellantaganden', diagnostic.get('people_with_declared_model_major_attributes', 0)),
    ]
    return ('<section class="overview" id="diagnostics"><span class="eyebrow">Mätning utan nya modellanrop</span>'
            '<h2>Klassificering, ändringar och resursåtgång</h2>'
            '<p>Trovärdighetspoängen gäller de samlade grunduppgifterna före skrivning. Den avgör om komponentredigering får starta; den godkänner inte språk, rikedom eller statistisk förankring.</p>'
            '<div class="table-wrap"><table><thead><tr><th>Mått</th><th>Antal</th></tr></thead><tbody>'
            + ''.join('<tr><td>' + escape(k) + '</td><td>' + escape(v) + '</td></tr>' for k, v in rows)
            + '</tbody></table></div><p>Tokenantal omfattar sparade svar och eventuella schemaförsök. Återanvända klassificeringssvar visas i klassificeringsraderna men räknas inte som nya anrop när körningen redovisar återanvändning separat. Ofullständiga serveranrop kan saknas. En räknad fras är bara en textträff, inte en egenskap eller ett kvalitetsfel. Modellens ursprungslogg behöver kontrolleras mot själva texterna.</p>'
            + material_diagnostics_section(diagnostic)
            + raw_details('Fullständiga diagnostikvärden och begränsningar', diagnostic) + '</section>')


def material_diagnostics_section(diagnostic):
    process = diagnostic.get('material_process')
    if not isinstance(process, dict):
        return ''
    openings = process.get('background_entrypoints', {})
    notes = process.get('life_notes', {})
    rows = [('Sparade livsanteckningar totalt', notes.get('total', 0)),
            ('Median livsanteckningar per sparat porträtt', notes.get('median', 'Ej angivet')),
            ('Kandidater i sparade ingångsdragningar', openings.get('candidate_count', 0)),
            ('Personer med vald bakgrundsingång', openings.get('statuses', {}).get('selected', 0)),
            ('Personer utan behörig kandidat', openings.get('statuses', {}).get('no_eligible_candidate', 0)),
            ('Personer utan sparad ingångsplan', openings.get('missing_plans', 0))]
    work = process.get('work', {})
    for status, count in sorted(work.get('statuses', {}).items()):
        rows.append(('Arbetsunderlag · ' + status, count))
    if work.get('enabled'):
        rows.append(('Personer utan sparad arbetsstatus', work.get('missing_records', 0)))
    work_usage = diagnostic.get('usage_by_stage', {}).get('work', {})
    if work.get('enabled') or work_usage:
        rows.extend([('Arbetsstegets sparade modellsvar, inklusive omtag och återanvända svar', work_usage.get('requests_with_receipts', 0)),
                     ('Arbetsstegets indatatoken i sparade svar', work_usage.get('prompt_tokens', 0)),
                     ('Arbetsstegets utdatatoken i sparade svar', work_usage.get('completion_tokens', 0))])
    return ('<h3>Livsmaterial, bakgrundsingångar och arbete</h3>'
            '<p>Dessa räkningar beskriver sparat material och genomförda steg. De mäter inte porträttens rikedom, '
            'inledningarnas variation eller om uppgifter återges korrekt. Vald ingång behöver jämföras med texten. '
            'Personräkningar gäller endast sparade porträtt; anropsräkningar kan även omfatta försök för personer '
            'som saknar färdigt porträtt. Saknad plan är inte samma sak som ett uttryckligt val utan behörig kandidat.</p>'
            '<div class="table-wrap"><table><thead><tr><th>Mått / sparad status</th><th>Antal</th></tr></thead><tbody>'
            + ''.join('<tr><td>' + escape(k) + '</td><td>' + escape(display(v)) + '</td></tr>' for k, v in rows)
            + '</tbody></table></div>')


def word_counts(profile):
    texts = profile.get('texts', {})
    return {f: len(texts.get(f, '').split()) if isinstance(texts.get(f), str) else 0 for f in FIELDS}


def sources_for(profile, registry):
    sources = dict(registry.get('sources', {}))
    sources.update(profile.get('base', {}).get('grounded_dossier', {}).get('sources', {}))
    return sources


def source_links(ids, sources):
    return ' · '.join(link(sources.get(sid, {}).get('url'), sources.get(sid, {}).get('title', sid)) for sid in ids)


def source_card(sid, source):
    title = source.get('title', sid)
    parts = ['<li class="source">', '<strong>', link(source.get('url'), title), '</strong>']
    meta = [source.get('publisher'), source.get('reference_year')]
    parts.append('<p class="small muted">' + escape(' · '.join(str(v) for v in meta if v is not None)) + '</p>')
    for key in ('population', 'method', 'limitations', 'uncertainty'):
        value = source.get(key)
        if value:
            parts.append('<p class="small">' + escape(display(value)) + '</p>')
    parts.append(raw_details('Källpost: ' + sid, source))
    parts.append('</li>')
    return ''.join(parts)


def component_cards(profile, sources):
    initial = {a.get('id'): a for a in profile.get('initial_components', [])}
    cards = []
    for a in profile.get('selected_components', []):
        old = initial.get(a.get('id'), {})
        changed = old.get('value') != a.get('value')
        value = a.get('value_sv')
        if value is None:
            value = a.get('value')
        body = '<li class="component"><div><strong>' + escape(a.get('label_sv', a.get('id', ''))) + '</strong>'
        body += '<span class="origin">' + escape(ORIGINS.get(a.get('origin'), a.get('origin', 'Okänt ursprung'))) + '</span></div>'
        body += '<p>' + escape(display(value)) + '</p>'
        if changed:
            body += '<p class="change">Före redigering: ' + escape(display(old.get('value_sv', old.get('value')))) + '</p>'
        meta = [a.get('reference_year'), a.get('reference_period'), a.get('unit')]
        body += '<p class="small muted">' + escape(' · '.join(str(x) for x in meta if x is not None)) + '</p>'
        body += '<p class="small">' + source_links(a.get('source_ids', []), sources) + '</p>'
        body += raw_details('Fördelning, urval och antaganden', a) + '</li>'
        cards.append(body)
    return '<ul class="plain">' + ''.join(cards) + '</ul>'


def major_ledger(profile, sources):
    entries = profile.get('life_record', {}).get('major_attributes', [])
    by_id = {a.get('id'): a for a in profile.get('selected_components', [])}
    items = []
    for a in entries:
        source_ids = []
        for cid in a.get('component_ids', []):
            source_ids.extend(by_id.get(cid, {}).get('source_ids', []))
        items.append('<li class="component"><strong>' + escape(a.get('attribute', 'Uppgift')) + '</strong>'
                     + '<span class="origin">' + escape(ORIGINS.get(a.get('origin'), a.get('origin', 'Okänt ursprung'))) + '</span>'
                     + '<p>' + escape(display(a.get('value'))) + '</p>'
                     + '<p class="small">' + escape(a.get('reason', '')) + '</p>'
                     + '<p class="small">' + source_links(dict.fromkeys(source_ids), sources) + '</p>'
                     + '<p class="small muted">Komponenter: ' + escape(', '.join(a.get('component_ids', []))) + '</p></li>')
    return '<p class="small">Modellantaganden och modelländringar är synliga här; de är inte automatiskt belagda prevalensuppgifter. En källhänvisning stöder det angivna måttet, inte varje detalj i den färdiga texten.</p><ul class="plain">' + ''.join(items) + '</ul>'


def narrative_selection_panel(profile):
    """Display the recorded writing priorities, never infer achieved retention."""
    plans = profile.get('narrative_selection')
    if not isinstance(plans, dict):
        return ''
    anchors = plans.get('anchors', {})
    passages = plans.get('passages', {})
    chosen_anchors = anchors.get('selected', [])
    chosen_passages = passages.get('selected', [])
    anchor_ids = {item.get('id') for item in chosen_anchors}
    # Passage plans also carry the original anchors. Count those once, then show
    # whole life passages and the separate timeline candidate where present.
    narrative = [item for item in chosen_passages if item.get('id') not in anchor_ids]
    passage_count = sum(bool(item.get('detail_ids')) for item in narrative)
    history_count = sum(item.get('id') == 'life:history' for item in narrative)
    parts = ['<details class="narrative-selection"><summary>Berättelsens urval: grunduppgifter och livspassager</summary>',
             '<p>Valda grunduppgifter: <strong>', str(len(chosen_anchors)),
             '</strong>. Prioriterade livspassager: <strong>', str(passage_count),
             '</strong>. Vald samlad tidslinje: <strong>', str(history_count), '</strong>.</p>',
             '<p>Detta är sparade prioriteringar inför skrivningen. Urvalschanserna är redaktionella sannolikheter, '
             'inte andelar i Sveriges befolkning. Vald betyder inte att uppgiften faktiskt återges i sluttexten; '
             'det behöver kontrolleras genom läsning. Alla tilldelade fakta finns kvar som begränsningar även när de inte prioriteras.</p>',
             '<p class="small muted">Urvalsversion: ', escape(anchors.get('version', 'inte angiven')),
             ' · Berättelsefrö: ', escape(display(anchors.get('variant_seed'))), '</p>']
    for title, selected in (('Grunduppgifter som valdes före livsunderlaget', chosen_anchors),
                            ('Livspassager och historia som valdes inför sluttexten', narrative)):
        parts.append('<h4>' + title + '</h4><ul class="plain">')
        for item in selected:
            probability = item.get('inclusion_probability')
            chance = (f'{probability * 100:.1f} %' if type(probability) in (int, float) and 0 <= probability <= 1
                      else display(probability))
            parts.append('<li class="component"><strong>' + escape(item.get('id', 'Urvalsuppgift')) + '</strong>'
                         + paragraphs(item.get('content', ''))
                         + '<p class="small muted">Urvalschans (redaktionell): ' + escape(chance)
                         + ' · Sparat slumptal: ' + escape(display(item.get('draw'))) + '</p>'
                         + '<p class="small">Skäl i urvalsloggen: ' + escape('; '.join(str(r) for r in item.get('reasons', []))) + '</p></li>')
        if not selected:
            parts.append('<li>Inga valda poster i denna del av den sparade planen.</li>')
        parts.append('</ul>')
    parts.append('<p class="small">De valda grunduppgifterna följer också med till skrivningen. '
                 'Hela urvalsloggen nedan visar även bortvalda kandidater, källstöd för eventuell sällsynthet och osäkerheter.</p>')
    parts.append(raw_details('Fullständig berättelseplan och urvalsdiagnostik', plans))
    parts.append('</details>')
    return ''.join(parts)


def review_panel(profile):
    review = profile.get('review')
    if not isinstance(review, dict):
        return '<p>Ingen separat modellgranskning finns sparad för denna person. Ingen mänsklig bedömning redovisas.</p>'
    parts = ['<p>Separat modellgranskning: <strong>', escape(review.get('model', 'modell inte angiven')), '</strong>. Detta är en modellbedömning, inte en mänsklig kvalitetsstämpel.</p>']
    if 'provisional_pass' in review:
        label = 'uppfyllt' if review['provisional_pass'] else 'inte uppfyllt'
        parts.append('<p>Modellens preliminära tröskel: <strong>' + label + '</strong>. Tröskeln kräver minst 4/5 i alla sex dimensioner, inga stora anmärkningar och inga nya större uppgifter utan stöd.</p>')
    names = {'richness':'Substans', 'individuality':'Individualitet', 'continuity':'Sammanhang', 'plausibility':'Trovärdighet', 'swedish':'Svenska', 'emotional_framing':'Känslomässig framställning'}
    parts.append('<div class="scores">' + ''.join('<span>' + escape(names.get(k, k)) + ' <strong>' + escape(v) + '/5</strong></span>' for k, v in review.get('scores', {}).items()) + '</div>')
    parts.append(paragraphs(review.get('summary', '')))
    issues = review.get('issues', [])
    if issues:
        parts.append('<ul class="plain">')
        for issue in issues:
            location = issue.get('field', issue.get('path', ''))
            parts.append('<li class="issue"><strong>' + escape(issue.get('severity', '')) + ' · ' + escape(LABELS.get(location, location)) + '</strong>')
            if issue.get('quote'):
                parts.append('<blockquote>' + escape(issue['quote']) + '</blockquote>')
            parts.append(paragraphs(issue.get('reason', '')) + paragraphs(issue.get('suggestion', '')) + '</li>')
        parts.append('</ul>')
    else:
        parts.append('<p>Modellen rapporterade inga anmärkningar. Det utesluter inte fel.</p>')
    if review.get('new_major_attributes'):
        parts.append(raw_details('Nya större uppgifter som modellen flaggade', review['new_major_attributes']))
    if review.get('style_reference_comparison'):
        parts.append(raw_details('Jämförelse med frysta stilreferenser', review['style_reference_comparison']))
    if review.get('v3_substance_comparison'):
        parts.append(raw_details('Jämförelse av substans med v3', review['v3_substance_comparison']))
    if profile.get('life_audit'):
        parts.append(raw_details('Granskning av livsunderlaget före skrivning', profile['life_audit']))
    return ''.join(parts)


def refinement_panel(profile):
    marker = profile.get('prose_refinement')
    if not marker:
        return ''
    history = profile.get('prose_history', [])
    previous = history[-1].get('prose', {}) if history else {}
    before = previous.get('texts', {})
    after = profile.get('texts', {})
    changed = [f for f in FIELDS if before.get(f) != after.get(f)]
    status = {'reviewed': 'Den bearbetade texten har granskats separat.',
              'pending_review': 'Separat granskning av den bearbetade texten återstår.',
              'review_failed': 'Den separata granskningen av den bearbetade texten misslyckades.'}
    parts = ['<details><summary>Textbearbetning: förslag, beslut och tidigare version</summary>',
             '<p>En avgränsad modellbearbetning efter den första granskningen. Både förslag och beslut kan vara fel; en registrerad motivering bevisar inte att ändringen blev bra.</p>',
             '<p>' + escape(status.get(marker.get('status'), 'Granskningsstatus är inte angiven.')) + '</p>',
             '<p class="small">' + str(len(changed)) + ' av elva fält ändrades. Ursprungstexten och den tidigare granskningen finns kvar nedan.</p>']
    targets = {t.get('id'): t for t in marker.get('targets', [])}
    for item in marker.get('adjudications', []):
        target = targets.get(item.get('target_id'), {})
        feedback = target.get('feedback', {})
        label = {'fix': 'Ändra', 'retain': 'Behåll'}.get(item.get('decision'), item.get('decision', 'Okänt beslut'))
        parts.append('<div class="issue"><strong>' + escape(label) + ' · ' + escape(item.get('target_id', '')) + '</strong>')
        if isinstance(feedback, dict):
            if feedback.get('quote'):
                parts.append('<blockquote>' + escape(feedback['quote']) + '</blockquote>')
            parts.append('<p class="small"><strong>Granskarens skäl:</strong> ' + escape(feedback.get('reason', '')) + '</p>')
        else:
            parts.append(paragraphs(feedback))
        parts.append('<p><strong>Bearbetarens beslut:</strong> ' + escape(item.get('reason', '')) + '</p></div>')
    if before:
        parts.append('<details><summary>Tidigare text — läs före och efter</summary>')
        for field in FIELDS:
            parts.append('<h4>' + escape(LABELS[field]) + (' · ändrat' if field in changed else ' · oförändrat') + '</h4>')
            parts.append(paragraphs(before.get(field, 'Text saknas.')))
        parts.append('</details>')
    parts.append(raw_details('Tidigare modellbedömningar (gäller tidigare text)', profile.get('review_history', [])))
    parts.append(raw_details('Bearbetningslogg och innehållshashar', marker))
    parts.append('</details>')
    return ''.join(parts)


def profile_html(profile, index, registry, sampled):
    base, life = profile.get('base', {}), profile.get('life_record', {})
    name = life.get('preferred_name') or base.get('name') or profile.get('id', 'Person')
    counts = word_counts(profile)
    sources = sources_for(profile, registry)
    source_ids = set(base.get('grounded_dossier', {}).get('sources', {}))
    for assignment in profile.get('selected_components', []):
        source_ids.update(assignment.get('source_ids', []))
    age = str(base.get('age', '?')) + ('+' if base.get('age_is_lower_bound') else '')
    subtitle = ' · '.join(str(x) for x in (age + ' år', base.get('kommun'), life.get('current_activity')) if x)
    search = ' '.join([str(name), str(base.get('name') or ''), subtitle] + [str(v) for v in profile.get('texts', {}).values()])
    parts = ['<article class="person" id="person-', str(index), '" data-search="', escape(search.casefold()), '">',
             '<header class="person-header"><span class="eyebrow">Fiktiv person ', str(index + 1), '</span><h2>', escape(name), '</h2><p>', escape(subtitle), '</p>',
             '<p class="small muted"><span class="word-total">', str(sum(counts.values())), '</span> ord · ', str(sum(n > 0 for n in counts.values())), '/11 textfält</p></header>', '<div class="biography">']
    for field in FIELDS:
        text = profile.get('texts', {}).get(field)
        parts.append('<section class="bio-field ' + ('lead' if field == 'persona' else '') + '"><div class="field-heading"><h3>' + escape(LABELS[field]) + '</h3><span class="word-count">' + str(counts[field]) + ' ord</span></div>')
        parts.append(paragraphs(text) if isinstance(text, str) and text.strip() else '<p class="missing">Text saknas i detta resultat.</p>')
        parts.append('</section>')
    parts.append('</div>')
    for key, label in [('skills_and_expertise_list', 'Färdigheter'), ('hobbies_and_interests_list', 'Intressen')]:
        if profile.get(key):
            parts.append('<div class="tagline"><span class="small muted">' + label + '</span><ul class="tags">' + ''.join('<li>' + escape(v) + '</li>' for v in profile[key]) + '</ul></div>')
    parts.append(work_panel(profile))
    parts.append('<div class="audit"><h3>Underlag och bedömning</h3>')
    if profile.get('believability'):
        rating = profile['believability']
        parts.append('<details><summary>Kort trovärdighetsklassning</summary><p>'
                     + escape(rating.get('label_sv', 'Okänd klass')) + ' · '
                     + escape(rating.get('score', '?')) + '/5. Endast klass 1 öppnar komponentredigeringen.</p>'
                     + '<p>Klassningen gäller de samlade grunduppgifterna före redigering. Den är ett modellomdöme, inte en statistisk sannolikhet eller ett godkännande av sluttextens kvalitet.</p>'
                     + raw_details('Klassificerarens körningspost', rating) + '</details>')
    parts.append('<details><summary>Separat modellgranskning</summary>' + review_panel(profile) + '</details>')
    parts.append(refinement_panel(profile))
    parts.append('<details><summary>Viktiga biografiska uppgifter och deras ursprung</summary>' + major_ledger(profile, sources) + '</details>')
    parts.append(narrative_selection_panel(profile))
    parts.append(material_panel(profile))
    parts.append('<details><summary>Rimlighetsredigering: före och efter</summary><p>Ändringar är modellomdömen. De mäter inte hur sannolik kombinationen är i Sverige.</p>' + raw_details('Redigerarens motivering och beslut', profile.get('editor', {})))
    changed = [a for a in profile.get('selected_components', []) if a.get('origin') == 'model_plausibility_edit']
    if not changed:
        parts.append('<p>Inga tillämpade komponentändringar är markerade i resultatet.</p>')
    for a in changed:
        parts.append('<div class="component"><strong>' + escape(a.get('label_sv', a.get('id'))) + '</strong><p>' + escape(display(a.get('source_assigned_value'))) + ' → ' + escape(display(a.get('value_sv', a.get('value')))) + '</p>' + paragraphs(a.get('edit', {}).get('reason', '')) + '</div>')
    parts.append('</details>')
    parts.append('<details><summary>Statistiska komponenter, källor och urval</summary>' + component_cards(profile, sources) + '</details>')
    if 'personality_history_receipt' in profile:
        parts.append(raw_details('Sambandsmodell för personlighet och historik', profile['personality_history_receipt']))
    parts.append('<details><summary>Grunduppgifter och demografiska källor</summary>' + raw_details('Grundpost', base) + '</details>')
    parts.append('<details><summary>Gemensamt livsunderlag och fiktiva detaljer</summary>' + raw_details('Livsunderlag', life) + '</details>')
    if 'practice_selection' in profile:
        parts.append('<details><summary>Valfria praktiska referenser före livsunderlaget</summary><p>Källorna beskriver möjliga arbetsmoment i vardagen. Urvalet gäller vilket skrivunderlag modellen fick, inte hur vanliga aktiviteterna är eller vilka moment personen faktiskt måste göra. Personliga episoder är fiktion; inget kort behöver användas.</p>' + raw_details('Sparat urval och källkort', profile['practice_selection']) + '</details>')
    parts.append('<details><summary>Källor för denna person</summary><ul class="plain">' + ''.join(source_card(sid, sources.get(sid, {'title': sid})) for sid in sorted(source_ids)) + '</ul></details>')
    if sampled:
        data = sampled.get('components', {})
        parts.append(raw_details('Otillgängliga mått och urvalsantaganden', {'unavailable': data.get('unavailable', []), 'assumptions': data.get('assumptions', [])}))
    parts.append('</div></article>')
    return ''.join(parts), str(name), subtitle


def pipeline_section(data, root):
    manifest, registry = data['manifest'], data['registry']
    components = registry.get('components', [])
    enabled = sum(bool(c.get('enabled')) for c in components)
    por_path = root / 'docs/RICH_PERSONAS_POR.md'
    por = por_path.read_text(encoding='utf-8') if por_path.exists() else ''
    por_rows = [line for line in por.splitlines() if re.match(r'^\| (?:R\d+|G\d+)', line)]
    classifier_route = bool(manifest.get('revision_policy'))
    connected_route = manifest.get('recipe') in {'rich-swedish-development-0.10', 'rich-swedish-development-0.11', 'rich-swedish-development-0.12', 'rich-swedish-development-0.13', 'rich-swedish-development-0.14', 'rich-swedish-development-0.15', 'rich-swedish-development-0.16', 'rich-swedish-development-0.17', 'rich-swedish-development-0.18', 'rich-swedish-development-0.19', 'rich-swedish-development-0.20', 'rich-swedish-development-0.21', 'rich-swedish-development-0.22', 'rich-swedish-development-0.23', 'rich-swedish-development-0.24', 'rich-swedish-development-0.25', 'rich-swedish-development-0.26', 'rich-swedish-development-0.27', 'rich-swedish-development-0.28', 'rich-swedish-development-0.29', 'rich-swedish-development-0.30'}
    material_route = manifest.get('life_material_mode') == 'concrete-notes'
    work_route = bool(manifest.get('prelife_work'))
    guide_style = manifest.get('writer_style', '').startswith('swedish-guide-')
    parts = ['<section class="overview" id="pipeline"><span class="eyebrow">Från underlag till text</span><h2>Vad ändras i produktionsflödet?</h2>',
        '<p>Målet är fylliga, individuella liv på naturlig svenska. Statistiken förankrar viktiga egenskaper; modellen får skapa vardagsdetaljer och pröva om helheten hänger ihop. Ingen person måste ha en tragedi, en lycklig upplösning eller en uppgift om varje ämne i katalogen.</p>',
        '<ol class="steps">',
        '<li><strong>Bygg grunden.</strong> Sampla namn, ålder, plats, civilstånd, utbildning och tillgängliga arbetsuppgifter ur svenska underlag. Hushåll och migrationshistoria tillkommer med egna definitioner och begränsningar.</li>',
        '<li><strong>Välj biografiska komponenter.</strong> Bevara källa, år, population, nämnare, mätperiod och använda fördelningar. Använd gemensamma frågor och villkor där de finns. Hushåll, individer och föremål har olika nämnare.</li>',
        '<li><strong>Pröva rimligheten.</strong> ' + ('En kort klassificering ger 1–5 för trovärdighet. Endast lägsta klassen öppnar redigering; övriga går vidare oförändrade. Ingen kandidatjämförelse eller automatisk omskrivning följer en vanlig kvalitetsanmärkning. ' if classifier_route else 'En modell får ändra vissa mycket osannolika eller motsägelsefulla kombinationer och behålla ovanliga men trovärdiga liv. ') + 'Spara ursprungliga värden, ändringar och skäl. Redigeraren är ' + escape(manifest.get('editor', 'inte angiven')) + ' i denna körning.</li>',
        ('<li><strong>Förbered fakta och välj berättelsens betoning.</strong> En versionerad kontextprojektion behåller varje komponent, värde, ursprung, enhet och mätperiod. Granskade mått får korta svenska betydelseförklaringar; okända varianter behåller hela källposten. Full statistik och källor sparas separat. Ett eget berättelsefrö väljer vilka uppgifter som prioriteras, utan att ändra personurval eller tilldelade fakta. Vanliga vanor kan väljas bort; källstödd sällsynthet och betydelsefull historia kan ge högre prioritet. Alla fakta begränsar fortfarande skrivningen. Urvalet föreskriver ingen andel sorg, lycka eller motgång.</li>' if connected_route else ''),
        ('<li><strong>Fastställ arbetet före livsunderlaget.</strong> För en fastställd yrkesgrupp väljs en sammanhängande roll och uppgifter ur samma SSYK-katalog. Titel, arbetsplats, utförande och veckans tidsandelar är modellantaganden. Samma arbetsunderlag går till livsbyggaren och skribenten och kan återanvändas vid export, utan att hitta på ett nytt arbete där. Saknad katalog eller en rapporterad rollkonflikt sparas uttryckligt; ett tomt arbetsunderlag betyder inte arbetslöshet. Schemakontroller ersätter inte läsning av uppgifternas betydelse.</li>' if work_route else ''),
        ('<li><strong>Bygg ett förråd av konkreta livsanteckningar.</strong> Livsbyggaren får utveckla personens egna relationer, handlingar och erfarenheter i korta uppgifter och sammanhängande förlopp. Anteckningarna är råmaterial, inte elva tematiska minibiografier. En riktning för omfattningen är ingen kvot eller kvalitetsgräns; ämnen fördelas inte jämnt. Det finns inget krav på scener, problem, tragedier eller uppbyggliga slut. Vanliga förenliga vardagsdetaljer får vara fiktiva, medan större tillägg har en egen ursprungslogg. Familje- och tidskontroller finns kvar.</li>' if material_route else
         '<li><strong>Bygg ett sammanhängande livsunderlag.</strong> Relationer, vardag och historia utvecklas i hela passager. Det finns inget krav på minst 18 detaljer eller taggar som fördelar livet mellan elva fält. Passagebetydelse och samband kan bevaras utan att en konflikt måste få en upplösning. Hushåll, åldrar, tidslinje och större modellintroducerade uppgifter har fortfarande egna kontroller och ursprungsloggar. Eventuell separat granskning sparas som utvärdering och utlöser ingen automatisk bearbetning.</li>' if connected_route else
         '<li><strong>Bygg ett gemensamt livsunderlag.</strong> Relationer, tidslinje, vanor och konkreta detaljer ger material åt alla elva fält. Större modellintroducerade egenskaper får en separat ursprungslogg. ' + ('Eventuell separat granskning sparas som utvärdering och utlöser ingen automatisk bearbetning.' if classifier_route else 'När granskning är aktiverad granskas underlaget före skrivning; föreslagna rättelser prövas och beslut att ändra eller behålla sparas.') + '</li>'),
        ('<li><strong>Välj en ingång ur personens eget material.</strong> Livsbyggaren markerar möjliga ingångar för Bakgrund och sammanhang bland anteckningarna. Kod väljer en behörig anteckning med ett separat berättelsefrö, utan mall efter ålder eller demografi och utan extra modellanrop. Kandidater, frö, vald text och innehållshash sparas. Om inga kandidater finns loggas det och skribenten väljer en naturlig början. Ingången ersätter inte personens historia eller valda ovanliga drag. Modellen kan fortfarande markera olämpliga kandidater eller följa instruktionen dåligt; faktisk variation måste läsas.</li>' if material_route else ''),
        ('<li><strong>Välj hela passager och skriv elva texter.</strong> De redan valda grunduppgifterna förs vidare utan en ny dragning. Hela livspassager, deras samband och en eventuell tidslinje prioriteras inför skrivningen; det fullständiga livsunderlaget finns kvar. Modellen svarar med svenska JSON-nycklar: texter, kunskaper och intressen, med elva svenska fältnamn. En versionsstyrd adapter byter nycklar till det befintliga exportformatet utan att ändra texten. Råa modellsvar, exakta frågor och urvalsplaner bevaras så att exporten kan kontrollera deras samband. Vardagligt svenskt språk och personens liv styr texten; fältnamnet kräver varken sjukdom, sportintresse, reslust eller karriärambition. Ett valt innehåll är inte bevis på att det återges i sluttexten.</li>' if connected_route else
         '<li><strong>Skriv elva sammanhängande texter.</strong> Vardagligt, konkret svenskt språk; mindre abstrakt beröm, uppbyggliga slut och engelskpåverkade formuleringar. Utveckla valda relationer och sysslor i flera sammanhängande detaljer. Övriga statistiska uppgifter kan finnas kvar i underlaget utan att nämnas i texten. Fältnamnet kräver varken sjukdom, sportintresse, reslust eller karriärambition.</li>'),
        '<li><strong>Granska och mät förändringar.</strong> Kontrollera schema och täckning, läs hela porträtt och jämför med frysta stilreferenser. En separat modell kan flagga problem. ' + ('Utvecklingsgranskning bedömer språk och substans utan att starta omskrivningar.' if classifier_route else 'När slutbearbetning är aktiverad görs en avgränsad revision med motiverade beslut att ändra eller behålla, följd av en ny granskning. Ursprungstext och tidigare bedömning bevaras.') + ' Mät fördelningar före och efter redigering samt större tillägg i livsunderlag och text.</li></ol>',
        ('<p><strong>Senare kodändring, recept 0.8.</strong> Efter denna körning togs kravet bort att livsunderlagets detaljtaggar måste täcka alla elva fält. Det kravet skapade omtag som ofta lade till karriärambitioner. Alla elva sluttexter, giltiga taggar och kontroller av ålder, hushåll och uppgifternas ursprung krävs fortfarande. Saknade taggar sparas som diagnostik. Ändringen är kodtestad men har ännu inget nytt inferensresultat.</p>' if manifest.get('recipe') in {'rich-swedish-development-0.5', 'rich-swedish-development-0.6', 'rich-swedish-development-0.7'} else ''),
        '<h3>Detta är en utvecklingskörning</h3><p>Ett litet läsurval kan visa språk, substans och motsägelser. Det kan inte visa att sällsynta egenskaper förekommer i rätt andel i en population. Det kräver ett stort strukturerat urval, granskning av beroenden och fördelningsförskjutningar samt en ny utvärdering efter att receptet frysts.</p>',
        '<p>Modellredigering kan ändra fördelningarna. Källstödda marginaler bevisar inte en korrekt gemensam fördelning, och vanlig fiktiv detalj är inte en uppmätt svensk frekvens. Den här rapporten ger ingen populationscertifiering eller produktionsacceptans.</p>',
        '<p>Kärnregistret i körningen innehåller ' + str(len(components)) + ' komponentposter, varav ' + str(enabled) + ' är markerade som aktiverade. Separata moduler för hushåll, hälsa, resurser och ägodelar ingår inte i det antalet. Aktivering betyder inte att varje komponent är tillämplig eller omnämnd för varje person; poster och undergrupper är inte ett mått på antalet oberoende egenskaper.</p>',
        '<details><summary>Kvarstående krav och planstatus (POR)</summary><p>Statusen nedan är en kopia av planfilen när rapporten byggdes. Implementerad kod eller en modellpoäng stänger inte automatiskt ett krav. Full arbetsprofils- och uppgiftsintegration, skalning och populationskalibrering behöver egna verifierbara resultat.</p>']
    if guide_style:
        parts.insert(2, '<p><strong>Skrivläge i just denna körning: ' + escape(manifest['writer_style'])
            + '.</strong> Skrivaren får fasta grundfakta och livshistoria, valda sakuppgifter, '
            'redigerbara vardagsutkast och statistiska ramar i skilda delar. Även tillåtna '
            'utkast som inte prioriterats kan användas. Rutinmässiga nej-svar är tysta '
            'begränsningar. Ett anrop skriver alla elva fält; stilguiden kräver inget '
            'extra planerings- eller granskningsanrop. Kontraktet och den exakta prompten '
            'finns i körningens kvitton. Detta är ett uttryckligt valt utvecklingsläge, '
            'inte ett automatiskt kvalitetsgodkännande eller den ordinarie skrivstandardens byte.</p>')
    if manifest.get('recipe') == 'rich-swedish-development-0.17':
        parts.insert(2, '<p><strong>Recept 0.17.</strong> JSON-mellanrum utanför strängar tas bort i nya anropsunderlag och i giltiga tidigare JSON-svar vid schemaomtag. Inget innehåll kortas, originalkvitton bevaras och utmatningsutrymmet är oförändrat. Tidslinjens händelsetext måste vara en sträng; familjens strukturerade metadata hör till ett eget fält. Fel ger ett avgränsat schemaomtag. Skrivguiden och instruktionerna för livsunderlaget är oförändrade.</p>')
    if manifest.get('recipe') == 'rich-swedish-development-0.18':
        parts.insert(2, '<p><strong>Recept 0.18.</strong> Livssteget får ett uttryckligt exempel där händelsetext och familjelänk ligger i skilda fält. I de integrerade lägena förtydligas tre källgränser intill berörda uppgifter: självskattad hälsa, resans tidsfönster jämfört med källår, och registerbaserad parklassning jämfört med självbeskriven relation. Tilldelade värden och urval ändras inte. Den föredragna skrivguiden, utrymmet för vardagsfiktion och tokengränserna är kvar. Detta är riktade förtydliganden, inte bevis på förbättrad prosa eller statistisk korrekthet.</p>')
    if manifest.get('recipe') in {'rich-swedish-development-0.24', 'rich-swedish-development-0.25', 'rich-swedish-development-0.26', 'rich-swedish-development-0.27', 'rich-swedish-development-0.28', 'rich-swedish-development-0.29', 'rich-swedish-development-0.30'}:
        parts.insert(2, '<p><strong>Referenser, ursprung och fasta konflikter, recept 0.24.</strong> '
            'Livsbyggaren får riktiga exempel på hänvisningar till grunduppgifter. '
            'Ursprungsloggen får inte kalla en uppgift empirisk när den uttryckligen bygger på '
            'modellbaserade, modelländrade eller härledda komponenter. Kontrollen ändrar inga värden '
            'och bevisar inte att varje påstående följer av källan. Vanliga förenliga påhitt är fortsatt tillåtna. '
            'Om redigeraren försöker ändra fasta grunduppgifter, eller uttryckligen redovisar en sådan olöst '
            'konflikt, sparas svaret och personen stoppas utan fler redigeringsförsök eller efterföljande '
            'skrivning. Modellens invändning är ingen fastställd omöjlighet. Den uppskattade v1-guiden, '
            'tokengränserna och den korta klassificeringen är oförändrade; inga extra modellsteg tillkommer.</p>')
    if manifest.get('recipe') in {'rich-swedish-development-0.25', 'rich-swedish-development-0.26', 'rich-swedish-development-0.27', 'rich-swedish-development-0.28', 'rich-swedish-development-0.29', 'rich-swedish-development-0.30'}:
        parts.insert(2, '<p><strong>Avgränsad ursprungsrättelse, recept 0.25.</strong> '
            'Om livsunderlagets ursprungslogg kallar ett attribut empiriskt men dess uttryckligen citerade '
            'komponent har modellbaserat eller härlett ursprung, får bara loggens ursprungsetikett och '
            'förklarande skäl rättas deterministiskt. Ursprungligt modellsvar och exakt före/efter-ändring '
            'sparas; exporten rekonstruerar rättelsen från råkvittot. Personens fakta, relationer, tidslinje '
            'och berättelsedetaljer ändras inte. Övriga fel går till ordinarie schemaomtag eller blir kvar som '
            'fel. Ingen ny modell, skrivprompt eller automatisk prosaomskrivning tillkommer.</p>')
    if manifest.get('recipe') == 'rich-swedish-development-0.26':
        parts.insert(2, '<p><strong>Personlighetsvariation, recept 0.26 (utvecklingsförsök).</strong> '
            'Fem samvarierande domänpoäng dras ur viktade svenska OECD PIAAC-data för vuxna 16–65 år. '
            'Poängen är modellberäknade, inte en mätning av den fiktiva personen. En kort separat '
            'Gemma-tolkning får endast se de fem poängen och skickas som möjlighetsmaterial till '
            'livsbyggaren innan övriga fakta används; den får inte bli en ny biografisk uppgift eller '
            'en checklista för skribenten. För personer över 65 används uttryckligen en 55–65-proxy; '
            'barn under 16 får inga vuxenpoäng. Instrumentet mäter inte en separat volatilitetsskala. '
            'Detta tillför ett modellanrop per vuxen och är ännu inte godkänt som lösning på '
            'återkommande lugn-, ordnings- och precisionsspråk. Granska hela porträtt och '
            'källans åldersgränser innan produktionsbruk.</p>')
    if manifest.get('recipe') == 'rich-swedish-development-0.27':
        parts.insert(2, '<p><strong>Tio personlighetsaspekter, recept 0.27 (utvecklingsförsök).</strong> '
            'Fem svenska domänpoäng dras som i 0.26. Tio BFAS-aspekter samplas därefter villkorat på '
            'domänerna. Aspekternas samvariation kommer från en schweizisk vuxenstudie; kopplingen mellan '
            'BFAS och den svenska PIAAC-enkätens BFI-2-XS är ett uttryckligt modellantagande, inte svenska '
            'uppmätta aspektnormer. En separat Gemma-skiss ser endast de tio poängen och får föreslå några '
            'vardagliga reaktionsmöjligheter utan att tilldela livsfakta. Varken tio textämnen eller en '
            'obligatorisk brist krävs. Barn under 16 får inga vuxenpoäng; för äldre vuxna finns bara den '
            'märkta 55–65-proxyn. Kontrollera både fördelningar och hela elvafältsporträtt innan bruk.</p>')
    if manifest.get('recipe') in {'rich-swedish-development-0.29', 'rich-swedish-development-0.30'}:
        parts.insert(2, '<p><strong>Personlighet och historik, recept 0.29/0.30 (forskningsförsök).</strong> '
            'Personlighet dras villkorat på redan tilldelad lagföringshistorik. Ett danskt samband '
            'och en tysk instrumentkoppling används som uttryckliga, oprövade transportantaganden. '
            'Detta är inte ett uppmätt svenskt samband. Historiken och dess bedrägeridelmängd '
            'låses i redigeringssteget där kopplingen tillämpas; ursprung och tidsfönster bevaras. '
            'Stor individuell variation och tio aspekter kvarstår. Utanför modellens tillämpningsområde '
            'används recept 0.28. Källor, antaganden och dragningar finns i körningens frysta underlag. '
            'Numeriska kontroller säger inget i sig om litterär kvalitet eller svensk giltighet.</p>')
    if manifest.get('generation_contract', {}).get('birth_chronology'):
        parts.insert(2, '<p><strong>Härledd ålder vid enkla födelsehändelser.</strong> '
            'Ett separat utvecklingsval räknar huvudpersonens ålder vid en anhörigs födelse '
            'utifrån deras redan angivna nuvarande åldrar. Det gäller endast enkla, entydiga '
            'födelseposter; förenliga åldrar och mer sammansatta uppgifter lämnas orörda. '
            'Hushållsåldrar och berättelsetext ändras inte. Varje ändring sparas med före/efter '
            'och beräkningsgrund bredvid det oförändrade modellsvaret. Det är intern aritmetik '
            'i fiktivt material, ingen ny statistik eller allmän lösning på tidskonflikter.</p>')
    if manifest.get('generation_contract', {}).get('narrative_selection') == 'rich-narrative-salience-0.4':
        parts.insert(2, '<p><strong>Självbeskrivning och urval, version 0.4.</strong> '
            'FHM:s svar ”osäker” och ”vill inte kategorisera mig” om läggning eller könsidentitet '
            'behandlas som svar, inte saknade uppgifter. De använder samma slumpmässiga '
            'prioritering och källbaserade frekvenser som andra granskade svar. Urvalet '
            'kräver ingen viss identitet, konflikt eller biografipassage. Verkligt bortfall '
            'förblir skilt från självbeskrivning; äldre urvalsbeslut skrivs inte om. '
            'Att ett svar prioriterats visar ännu inte att skribenten har återgett det rätt.</p>')
    if manifest.get('recipe') == 'rich-swedish-development-0.30':
        parts.insert(2, '<p><strong>Religiöst deltagande, recept 0.30 (utvecklingsförsök).</strong> '
            'En enda dragning skiljer mellan besök av gudstjänst eller religiöst möte minst månadsvis '
            '(9 procent), någon gång men mer sällan (30 procent) och inga besök under året (61 procent). '
            'Den månatliga indikatorn härleds ur samma dragning. Underlaget är Hagevis SOM-kapitel '
            'publicerat 2026 med svar från 2025. Dess 9 procent skiljer sig från trendrapportens '
            '8 procent; orsaken är inte fastställd och källbytet är uttryckligt. Samfund, tro och '
            'personlighet bestäms inte av deltagandet. Ett negativt årsutfall är vanligen tyst '
            'underlag. Alla frekvenser och hela källbytet följer med i exportens sidofiler.</p>')
    if manifest.get('recipe') in {'rich-swedish-development-0.28', 'rich-swedish-development-0.29', 'rich-swedish-development-0.30'}:
        parts.insert(2, '<p><strong>Personlighet och yrke, recept 0.28 (utvecklingsförsök).</strong> '
            'Utbildning och fyra breda yrkesgrupper påverkar sannolikhetsfördelningen för de fem '
            'domänerna hos anställda 16–64 år med entydig yrkeskoppling och känd utbildning. '
            'Sambanden är skattade i svenska PIAAC-data; kalibreringen bevarar generatorns '
            'förväntade ålders- och könsfördelade personlighetsmoment. Stor individuell variation '
            'finns kvar. Osäkra kopplingar får den tidigare grundfördelningen. Tio BFAS-aspekter '
            'samplas därefter med samma uttryckliga schweiziska transportantagande som i 0.27. '
            'Yrke eller utbildning bestämmer inte en persons karaktär. Yrkesmodellen tillför ingen egen brottskoppling. '
            'Modellen gav ingen genomsnittlig förbättring i den återanvända prediktionskontrollen; '
            'detta är ett utvecklingsprov, inte validerade svenska yrkesnormer. Skrivmetoden är '
            'oförändrad från 0.27 och hela porträtt behöver fortfarande granskas.</p>')
    if manifest.get('everyday_practices'):
        parts.insert(2, '<p><strong>Valfria praktiska referenser.</strong> Före livsunderlaget får modellen noll till två korta beskrivningar av möjliga moment inom redan positivt tilldelade aktiviteter. Ett frö styr exponeringen, inklusive möjligheten att inte få något kort. Källorna belägger hur ett moment kan utföras, aldrig en personlig vana eller svensk befolkningsandel. Modellen får välja bort korten och utveckla annan förenlig vardagsfiktion. Varken en scen, en egenhet eller en framgång krävs. Urval och exakt källbibliotek sparas. Den föredragna Gemma-guiden är oförändrad; inga extra modellsteg tillkommer. Förtydligandena om familjeschema och källmått från 0.18 finns kvar.</p>')
    if manifest.get('generation_contract', {}).get('everyday_practices') == 'rich-everyday-practices-interactions-0.1':
        parts.insert(2, '<p><strong>Valfria samspel, recept 0.20.</strong> Samma korturval kompletteras med korta uppdiktade möjligheter till samspel kring aktiviteten. Förslagen är märkta som fiktion och ska skiljas från källans praktiska kunskap. De får anpassas eller lämnas oanvända. Inga nya relationer, mötesfrekvenser, konflikter eller positiva omdömen krävs. Skrivguiden och antalet modellsteg är oförändrade. Detta utvecklingsförsök måste bedömas genom hela porträtt, inte hur många förslag som används.</p>')
    if manifest.get('generation_contract', {}).get('relationship_context'):
        parts.insert(2, '<p><strong>Åtskilda relationsuppgifter, recept 0.21.</strong> Juridiskt civilstånd, självbeskriven relationsstatus och registrerad hushållsställning bevaras som skilda källmått. När en registerklassning som par överlappar med ett självrapporterat relationssvar anger livsmodellen en separat tolkning av en namngiven medboende. Tolkningen får vara olöst, icke-romantisk eller romantisk; koden väljer inte och kräver ingen separation eller annan historia. Tolkningen är fiktion, inte ny statistik. Den fria hushållssammanfattningen flyttas då från fasta förhållanden till redigerbart stoff. Kontrollerna verifierar format, länkar och källkopplingar, inte betydelsen i all fri prosa. Skrivguiden är oförändrad och inget nytt modellsteg tillkommer.</p>')
    if manifest.get('development_selection'):
        parts.insert(2, '<p><strong>Riktat utvecklingsurval.</strong> Dessa personer valdes med i förväg angivna index ur ett större samplat underlag för att undersöka särskilda undergrupper, kända fel eller kontrollfall. Urvalet visar inte populationsandelar eller resultat på ett representativt stickprov.</p>')
    if material_route or work_route:
        parts.insert(2, '<p><strong>Valda utvecklingslägen i denna körning.</strong> '
            + ('Konkreta livsanteckningar och en sparad bakgrundsingång är aktiverade. ' if material_route else '')
            + ('Ett gemensamt arbetsunderlag byggs före livsunderlaget. ' if work_route else '')
            + 'Måttens betydelse förtydligas i indata: utbildningens längd är inte en ålder; '
            'tillgång till bil är inte samma sak som ägande; hälso- och kostmått behåller sina gränser. '
            + ('Skrivarens v1-stilprompt är oförändrad; dess indata har ändrats. ' if manifest.get('writer_style') == 'swedish-guide-v1' else '')
            + 'Detta beskriver metoden, inte ett uppnått kvalitetsresultat.</p>')
    housing = registry.get('housing_module', {})
    if any(c.get('enabled') and c.get('measurement_semantics_version') == 'scb-registered-housing-2025-0.1'
           for c in housing.get('components', [])):
        parts.insert(2, '<p><strong>Registrerad boendeform.</strong> En separat personfördelning från SCB '
            'för den 31 december 2025 tilldelar boendeform efter län, registrerat kön och åldersgrupp. '
            'De åtta publicerade kategorierna, inklusive okänd boendeform, normaliseras tillsammans; '
            'skillnaden mot den publicerade totalen sparas eftersom sekretessmetoden kan påverka cellerna. '
            'Fastighetens upplåtelseform bevisar inte att personen äger bostaden. Specialbostad anger '
            'varken studentstatus eller diagnos, och okänd boendeform betyder inte hemlöshet. '
            'Hushållskopplingar utöver dessa villkor är inte uppmätta gemensamma fördelningar.</p>')
    if registry.get('child_health_module', {}).get('version') == 'rich-child-health-0.1':
        parts.insert(2, '<p><strong>Barns självskattade hälsa, recept 0.22.</strong> Sex publicerade '
            'andelar från Skolbarns hälsovanor 2021/22 används bara för åldrarna 11, 13 och 15. '
            'Två svarsgrupper bevaras: bra/mycket bra och ganska dålig/dålig. Historiska skolandelar '
            'förs över till den syntetiska registerpopulationen med synliga modellantaganden om '
            'tid, urval och kopplingen mellan registrerat kön och enkätsvaren pojke/flicka. '
            'En känd motstridig eller annan könsbeskrivning ger ingen tilldelning från dessa celler. '
            'Andra åldrar fylls inte i. Självskattningen anger varken diagnos eller frånvaro av sjukdom. '
            'Båda grupperna kan väljas bort i berättelsen; den ovanligare kan få högre berättelseprioritet. '
            'Ett separat slumpfrö lämnar tidigare tilldelningar oförändrade. Skrivguiden och antalet '
            'modellsteg är oförändrade. Detta är ett avgränsat faktatillskott, inte ett bevis på '
            'porträttens kvalitet eller en validerad gemensam fördelning av barnens egenskaper.</p>')
    if registry.get('child_family_module', {}).get('version') == 'rich-child-family-0.1':
        parts.insert(2, '<p><strong>Barns registrerade familjetyp, recept 0.23.</strong> SCB:s '
            'personantal för 2025 används efter exakt ålder, registrerat kön och svensk/utländsk '
            'bakgrund för barn 0–17 år. Ursprungliga föräldrar, styvföräldrar, ensamstående mor '
            'eller far och annan vuxen hålls isär. Ett urval förenligt med redan samplad '
            'hushållstyp är ett uttryckligt modellantagande; en gemensam fördelning är inte '
            'uppmätt. Annan vuxen är möjlig även i ett registerhushåll med par. Positiv eller '
            'oklar föräldraförlust lämnas utan denna nya tilldelning eftersom sambandet mellan '
            'biologiskt och adoptivt föräldraskap inte är klarlagt i källorna. Andra åldrar, '
            'hushåll och okända källceller fylls inte i. Måttet fastställer varken vårdnad, '
            'växelvis boende, konflikt eller trauma. Vanlig familjevardag får utvecklas som '
            'fiktion. Sällsynthet beräknas från den ursprungliga barnfördelningen, inte det '
            'omviktade modellurvalet. Gemmas föredragna v1-skrivguide är oförändrad.</p>')
    if registry.get('health_crime_module', {}).get('version') == 'rich-health-crime-0.2':
        parts.insert(2, '<p><strong>Spelscreeningens räckvidd.</strong> PGSI-klasserna beskrivs som '
            'screeningresultat. De tilldelar inte en klinisk diagnos eller dess frånvaro och bevisar '
            'inte att vardagliga följder saknas. Förtydligandet ändrar betydelseförklaringen, '
            'inte sannolikheter eller tilldelade värden. Det är en instruktion i underlaget; '
            'om sluttexten följer den måste fortfarande granskas.</p>')
    policy = manifest.get('request_policy', {})
    if policy.get('context_gate'):
        parts.insert(2, '<p><strong>Kontextkontroll före anrop.</strong> För den konfigurerade '
            'Gemma-tjänsten räknas den faktiska meddelandeföljden med frysta tokenizer- och '
            'chattmallstillgångar, även när ett schemaomtag innehåller tidigare svar. '
            'Svarbudgeten behålls och en reserv läggs till. Ett för stort anrop stoppas med '
            'sparad budget och felorsak; fakta kapas inte och svarutrymmet sänks inte tyst. '
            'Kontrollen är en kalibrerad uppskattning för den angivna modellen, inte en '
            'allmän garanti för andra tjänsters gränser.</p>')
    if policy.get('dispatch') == 'durable-stage-dispatch-1.0':
        parts.insert(2, '<p><strong>Spårbar sändning och återstart.</strong> Varje nytt steganrop '
            'får en varaktig markering före sändning, kopplad till frågan och budgeten. '
            'En markering utan mottaget kvitto spärrar automatisk omsändning vid återstart. '
            'Sparade svar kan återanvändas efter kontroll av deras koppling till indata. '
            'Detta skyddar mot tysta dubbla anrop; det bedömer inte porträttets kvalitet '
            'och är ingen garanti för att tjänsten aldrig behandlar ett anrop två gånger.</p>')
    if manifest.get('writer_brief') == 'canonical':
        parts.insert(2, '<p><strong>Kompakt skrivarunderlag.</strong> Det valda utvecklingsläget '
            'samlar sakuppgifterna och hänvisar till dem från prioriteringarna. Dubblerad '
            'urvalsmetadata tas bort, medan måttens betydelser, tidsperioder, tysta begränsningar '
            'och allt berättelsestoff bevaras. En tydligare rollbeskrivning skiljer källornas '
            'sakuppgifter från etablerad fiktiv historia och redigerbara vardagsutkast. '
            'Stilguide, svarbudget och urval är oförändrade. Metoden gör ingen automatisk '
            'faktareparation eller kvalitetsbedömning.</p>')
    if manifest.get('writer_brief') == 'adjacent':
        parts.insert(2, '<p><strong>Statistiska betydelser intill observationerna.</strong> '
            'Endast statistikramens layout ändras: intilliggande observationer med samma '
            'måttuppgifter och regler får ett gemensamt block med de fullständiga reglerna '
            'nära sig. Ordning, innehåll och tysta begränsningar bevaras; okända varianter '
            'behåller hela sitt tidigare underlag. Den ursprungliga ramen kan återskapas '
            'exakt. Övriga indata, berättelsestoff, urval, stilguide och svarbudget är '
            'oförändrade. Detta tillför inga nya svenska källbetydelser och innebär '
            'varken automatisk faktareparation eller visad kvalitetsförbättring. '
            + ('Denna körning skriver bara nya sluttexter från sparade liv; klassificering, '
               'redigering, arbetsprofil och livsgenerering är historiskt underlag och '
               'körs inte på nytt här. ' if manifest.get('stage_scope') == 'writer_only' else '')
            + '</p>')
    if manifest.get('recipe') == 'rich-swedish-development-0.11':
        parts.insert(2, '<p><strong>Förändring i livsunderlaget, recept 0.11.</strong> '
            'Livsbyggaren ombeds lämna berättelsestoff om handlingar, relationer och erfarenheter, '
            'med två korta exempel på konkretion. Antal passager och ämnen är fria; '
            'ingen episod, motgång eller sensmoral krävs. Familjemedlemmar kan finnas '
            'även utanför hushållet. Länkade familjehändelser gör det möjligt att '
            'kontrollera uttryckliga ålderssamband och barnantal utan en extra modellbedömning. '
            'Kontrollen kan inte läsa mellan raderna eller bevisa att sluttexten är riktig. '
            'Den värderade v1-stilguiden är oförändrad när swedish-guide-v1 används.</p>')
    if por_rows:
        parts.append('<div class="table-wrap"><table><thead><tr><th>ID / steg</th><th>Krav eller mål</th><th>Sparad status</th></tr></thead><tbody>')
        for row in por_rows:
            cells = [c.strip() for c in row.strip('|').split('|')]
            parts.append('<tr><td>' + escape(cells[0]) + '</td><td>' + escape(cells[1]) + '</td><td>' + escape(cells[-1]) + '</td></tr>')
        parts.append('</tbody></table></div>')
    else:
        parts.append('<p>Ingen POR-fil fanns tillgänglig vid rapportbygget.</p>')
    parts.append('</details>')
    parts.append(raw_details('Sparade begränsningar för körningen', data['summary'].get('limits', ['Ingen sammanfattning har sparats ännu.'])))
    parts.append(raw_details('Förändringar av komponentantal efter redigering', data['summary'].get('editor_count_changes', {})))
    parts.append(raw_details('Körningsmanifest', manifest))
    parts.append(raw_details('Registerluckor och avstängda komponenter', {
        'gaps': registry.get('gaps', []), 'disabled': [{'id': c.get('id'), 'reason': c.get('disabled_reason')} for c in components if not c.get('enabled')]}))
    parts.append('</section>')
    return ''.join(parts)


def baseline_section(data, root):
    baseline = read_json(root / 'artifacts/rich/baseline_v1/baseline_measurements.json', {})
    totals = [sum(word_counts(p).values()) for p in data['profiles']]
    fields = [sum(n > 0 for n in word_counts(p).values()) for p in data['profiles']]
    parts = ['<section class="overview" id="comparison"><span class="eyebrow">Jämförelseunderlag</span><h2>Substans och språk behöver läsas</h2><p>Ordantal och fälttäckning räknas från texterna i denna rapport. De är diagnostik, inte kvalitetsmått. Stilreferenser är skrivexempel, inte mål för hur ofta deras livshändelser ska förekomma.</p>',
        '<div class="table-wrap"><table><thead><tr><th>Underlag</th><th>Personer</th><th>Median ord</th><th>Median fyllda fält</th></tr></thead><tbody>',
        '<tr><td>Denna körning</td><td>' + str(len(totals)) + '</td><td>' + (display(statistics.median(totals)) if totals else '–') + '</td><td>' + (display(statistics.median(fields)) if fields else '–') + '</td></tr>']
    for source in baseline.get('sources', []):
        label = 'V3:s frysta visningsurval' if str(source.get('path', '')).endswith('browse.json') else 'Tidigare skrivna pilotexempel'
        parts.append('<tr><td>' + label + '</td><td>' + escape(source.get('n')) + '</td><td>' + escape(source.get('median_total_words')) + '</td><td>' + escape(source.get('median_active_fields')) + '</td></tr>')
    parts.append('</tbody></table></div><p class="small muted">V3-underlaget är ett matchat webbvisningsurval. De tidigare pilotexemplen är avsiktligt valda fall. Inget av dem används här som en representativ befolkningsmätning.</p>')
    parts.append(raw_details('Fryst jämförelseunderlag och urvalsbegränsningar', baseline))
    targets = read_json(root / 'artifacts/rich/baseline_v1/style_targets.json', {})
    if targets:
        parts.append(raw_details('Frysta språkexempel och deras begränsningar', targets))
    parts.append('</section>')
    return ''.join(parts)


CSS = """
:root{color-scheme:light;--ink:#233333;--muted:#61716c;--line:#dce3dd;--paper:#fffefa;--accent:#236451;--wash:#edf3ec}
main{min-width:0}p,h2,summary{overflow-wrap:anywhere}
*{box-sizing:border-box}html{scroll-behavior:smooth;scroll-padding-top:2rem}body{margin:0;background:#f4f3ed;color:var(--ink);font:16px/1.65 system-ui,-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif}a{color:var(--accent);text-underline-offset:.18em}a:hover{text-decoration-thickness:2px}button,input{font:inherit}button:focus-visible,a:focus-visible,summary:focus-visible,input:focus-visible{outline:3px solid #f0ad3b;outline-offset:3px}.shell{max-width:1420px;margin:auto;padding:3rem 2rem}.hero{max-width:1000px;margin-bottom:2rem}.eyebrow{font-size:.73rem;letter-spacing:.14em;text-transform:uppercase;color:var(--accent);font-weight:750}h1{font-family:Georgia,serif;font-size:clamp(2.4rem,5vw,4.5rem);font-weight:400;letter-spacing:-.045em;line-height:1.1;margin:.7rem 0 1rem}h2{font-family:Georgia,serif;font-size:2rem;line-height:1.25;font-weight:400;margin:.6rem 0}h3{font-size:1rem;line-height:1.4;margin:0 0 .65rem}p{margin:.6rem 0 1rem}.muted{color:var(--muted)}.small{font-size:.83rem;line-height:1.6}.intro{font-size:1.12rem;max-width:770px}.metrics{display:flex;gap:2.8rem;margin:1.8rem 0 1rem}.metric strong{display:block;font-size:1.7rem;line-height:1.2;font-weight:600}.metric span{font-size:.82rem;color:var(--muted)}.top-links{display:flex;flex-wrap:wrap;gap:1.2rem;font-size:.88rem}.layout{display:grid;grid-template-columns:245px minmax(0,1fr);gap:2rem;align-items:start}.sidebar{position:sticky;top:1.5rem;max-height:calc(100vh - 3rem);overflow:auto;padding:.2rem 1rem .5rem 0}.sidebar label{display:block;font-weight:600;font-size:.8rem;margin-bottom:.4rem}.sidebar input{width:100%;padding:.6rem .7rem;border:1px solid #bcc9c0;border-radius:7px;background:var(--paper);font-size:.88rem}.nav-person{display:block;text-decoration:none;padding:.8rem .65rem;border-bottom:1px solid var(--line);border-radius:4px}.nav-person:hover{background:var(--wash)}.nav-person strong{display:block;font-size:.9rem}.nav-person span{display:block;color:var(--muted);font-size:.76rem;line-height:1.5}.toolbar{display:flex;gap:.6rem;flex-wrap:wrap;margin:1rem 0}.toolbar button{padding:.35rem .65rem;border:1px solid #bdcbc0;border-radius:5px;background:transparent;font-size:.78rem;cursor:pointer}.person,.overview{background:var(--paper);border:1px solid var(--line);border-radius:12px;padding:2.2rem 2.7rem;margin-bottom:2rem;box-shadow:0 6px 25px #28372c04}.person-header{padding-bottom:1.3rem;border-bottom:1px solid var(--line);margin-bottom:1.7rem}.person-header h2{font-size:2.4rem;margin-top:.4rem}.person-header p{margin:.4rem 0}.biography{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:1.5rem 2.5rem}.bio-field{min-width:0}.bio-field p{font-family:Georgia,'Times New Roman',serif;font-size:1.04rem;line-height:1.8}.bio-field.lead{grid-column:1/-1}.bio-field.lead p{font-size:1.19rem;line-height:1.75;max-width:740px}.field-heading{display:flex;justify-content:space-between;gap:1rem;align-items:baseline;border-top:1px solid #e6e9e2;padding-top:.8rem}.lead .field-heading{border:0;padding-top:0}.word-count{font:11px system-ui;color:#7c877d;white-space:nowrap}.tagline{margin-top:1rem}.tags{display:flex;gap:.4rem;flex-wrap:wrap;list-style:none;padding:0;margin:.3rem 0}.tags li{padding:.2rem .6rem;background:var(--wash);border-radius:4px;font-size:.78rem}.audit{margin-top:1.8rem;padding-top:1.4rem;border-top:1px solid var(--line)}details{border-top:1px solid var(--line);padding:.65rem 0}details details{margin:.5rem 0}summary{cursor:pointer;font-size:.87rem;font-weight:600;padding:.25rem 0;line-height:1.5}details[open]>summary{margin-bottom:.6rem}pre{white-space:pre-wrap;overflow-wrap:anywhere;max-height:520px;overflow:auto;font:11px/1.65 ui-monospace,monospace;background:#f1f3ed;border-radius:6px;padding:1rem}ul.plain{list-style:none;padding:0;margin:.4rem 0}.component,.source,.issue{padding:1rem 0;border-bottom:1px solid var(--line);overflow-wrap:anywhere}.component:last-child,.source:last-child{border-bottom:0}.component p{margin:.35rem 0}.origin{display:inline-block;font-size:.68rem;padding:.14rem .4rem;background:#edf0e9;border-radius:4px;margin-left:.6rem;color:#486653}.change,.missing{color:#855315}.scores{display:flex;gap:.45rem;flex-wrap:wrap}.scores span{font-size:.78rem;border:1px solid var(--line);border-radius:5px;padding:.3rem .5rem}blockquote{border-left:3px solid #b6c8b8;margin:1rem 0;padding-left:1rem;color:#58655c}.table-wrap{overflow:auto}table{border-collapse:collapse;width:100%;font-size:.82rem;margin:1rem 0}th,td{text-align:left;border-bottom:1px solid var(--line);padding:.65rem;vertical-align:top}th{font-weight:600;color:var(--muted)}.steps{padding-left:1.5rem}.steps li{padding-left:.45rem;margin:1rem 0}.notice{background:#f7efdb;border-left:3px solid #b18130;padding:.85rem 1rem;margin:1.2rem 0;font-size:.88rem}.footer{font-size:.78rem;color:var(--muted);padding:1rem 0}.empty{padding:2rem;background:var(--paper);border-radius:10px}[hidden]{display:none!important}
@media(max-width:1000px){.layout{grid-template-columns:190px minmax(0,1fr);gap:1.2rem}.person,.overview{padding:1.7rem}.biography{grid-template-columns:1fr}.bio-field.lead{grid-column:auto}.shell{padding:2rem 1rem}.metrics{gap:1.5rem}}@media(max-width:700px){.layout{display:block}.sidebar{position:static;max-height:none;margin-bottom:1.5rem;padding:0}.person-nav{max-height:210px;overflow:auto}.person,.overview{padding:1.3rem}.person-header h2{font-size:2rem}.metrics{flex-wrap:wrap}.toolbar{margin:.7rem 0}.bio-field p{font-size:1.04rem}}
@media print{body{background:white;font-size:10pt}.shell{padding:0}.sidebar,.top-links,.toolbar,.word-count{display:none}.layout{display:block}.person,.overview{box-shadow:none;border:0;padding:1rem 0;break-before:page}.hero{break-after:avoid}.biography{display:block}.bio-field{break-inside:avoid}.audit details:not([open]){display:none}.person[hidden]{display:block!important}a{color:inherit;text-decoration:none}}
"""

SCRIPT = """
const search = document.getElementById('search');
const people = Array.from(document.querySelectorAll('.person'));
const nav = Array.from(document.querySelectorAll('.nav-person'));
function filterPeople() {
  const query = search.value.toLocaleLowerCase('sv').trim();
  let visible = 0;
  people.forEach((p, i) => { const match = p.dataset.search.includes(query); p.hidden = !match; nav[i].hidden = !match; if (match) visible++; });
  document.getElementById('visible-count').textContent = visible + ' av ' + people.length + ' personer';
  document.getElementById('no-match').hidden = visible !== 0;
}
search.addEventListener('input', filterPeople);
document.getElementById('close-details').addEventListener('click', () => document.querySelectorAll('details').forEach(d => d.open = false));
document.getElementById('print').addEventListener('click', () => window.print());
// Recalculate from the displayed prose, independently of saved run summaries.
people.forEach(p => { let total = 0; p.querySelectorAll('.bio-field').forEach(f => { const texts = Array.from(f.querySelectorAll('p:not(.missing)')).map(t => t.textContent).join(' ').trim(); const count = texts ? texts.split(/\\s+/u).length : 0; f.querySelector('.word-count').textContent = count + ' ord'; total += count; }); p.querySelector('.word-total').textContent = total; });
"""


def render_report(data, root=ROOT):
    profiles, manifest = data['profiles'], data['manifest']
    sampled = {p.get('id'): p for p in data.get('sampled', [])}
    rendered = [profile_html(p, i, data['registry'], sampled.get(p.get('id'))) for i, p in enumerate(profiles)]
    counts = [sum(word_counts(p).values()) for p in profiles]
    filled = sum(sum(v > 0 for v in word_counts(p).values()) for p in profiles)
    expected = manifest.get('n', data['summary'].get('expected_n', len(profiles)))
    nav = ''.join('<a class="nav-person" href="#person-' + str(i) + '"><strong>' + escape(name) + '</strong><span>' + escape(subtitle) + '</span></a>' for i, (_, name, subtitle) in enumerate(rendered))
    reviewed = sum(isinstance(p.get('review'), dict) for p in profiles)
    validation_note = 'Ingen mänsklig acceptans eller populationskalibrering hävdas.'
    if manifest.get('recipe') in {'rich-swedish-development-0.28', 'rich-swedish-development-0.29', 'rich-swedish-development-0.30'}:
        validation_note = ('Personlighetsmodellens medelvärden och samvariation har kontrollerats numeriskt. '
                           'Det innebär inte att porträttens stil eller alla samband i Sveriges befolkning har validerats.')
    warning = ''
    failures = data.get('failures') or data['summary'].get('failures', [])
    if len(profiles) != expected or failures:
        warning = '<div class="notice">Ofullständig körning: ' + str(len(profiles)) + ' sparade porträtt av ' + escape(expected) + ' planerade. Avsaknad av resultat räknas inte som ett godkänt test.</div>' + raw_details('Sparade fel', failures)
    return ''.join([
        '<!doctype html><html lang="sv"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">',
        '<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \'unsafe-inline\'; script-src \'unsafe-inline\'; base-uri \'none\'; form-action \'none\'">',
        '<title>Swedish Personas · Rika liv, förankrade i Sverige</title><style>', CSS, '</style></head><body><div class="shell">',
        '<header class="hero"><span class="eyebrow">Swedish Personas · Utvecklingsurval</span><h1>Rika liv, förankrade<br>i Sverige.</h1>',
        '<p class="intro">Läs hela porträtt med elva textfält. Under varje person finns källor, modelländringar och granskningsresultat. Alla personer är påhittade.</p>',
        '<div class="metrics"><div class="metric"><strong>', str(len(profiles)), '</strong><span>sparade porträtt</span></div><div class="metric"><strong>', display(statistics.median(counts)) if counts else '–', '</strong><span>median ord per person</span></div><div class="metric"><strong>', str(filled), '/', str(len(profiles) * 11), '</strong><span>fyllda textfält</span></div></div>',
        '<p class="small muted">Författarmodell: ', escape(manifest.get('model', 'inte angiven')), ' · Recept: ', escape(manifest.get('recipe', 'inte angivet')), ' · Frö: ', escape(manifest.get('seed', 'inte angivet')), '</p>',
        '<p class="small muted">', str(reviewed), ' av ', str(len(profiles)), ' porträtt har en separat modellbedömning. ', validation_note, '</p>', warning,
        '<nav class="top-links" aria-label="Rapportavsnitt"><a href="#portraits">Porträtten</a>'
        + ('<a href="#fixed-conflicts">Olösta grunduppgifter</a>' if data.get('editor_conflicts') else '')
        + ('<a href="#editorial-reading">Läsning och kvarstående fel</a>' if data.get('editorial_reading') else '')
        + '<a href="#comparison">Jämförelseunderlag</a><a href="#pipeline">Förändringar i produktionsflödet</a></nav></header>',
        '<div class="layout"><aside class="sidebar"><label for="search">Sök bland porträtten</label><input id="search" type="search" placeholder="Namn, ort eller ord i texten…"><p id="visible-count" class="small muted" role="status">', str(len(profiles)), ' av ', str(len(profiles)), ' personer</p><nav class="person-nav" aria-label="Personer">', nav, '</nav><div class="toolbar"><button id="close-details" type="button">Stäng underlag</button><button id="print" type="button">Skriv ut</button></div></aside>',
        '<main id="portraits"><p id="no-match" class="empty" hidden>Inga porträtt matchar sökningen.</p>',
        ''.join(p[0] for p in rendered) if rendered else '<p class="empty">Inga färdiga biografier finns i körningen ännu. Urvalsunderlag är inte genererade porträtt.</p>',
        fixed_conflicts_section(data), reading_section(data), diagnostics_section(data), baseline_section(data, Path(root)), pipeline_section(data, Path(root)),
        '<footer class="footer">Rapporten är en fristående ögonblicksbild. Sökning och ordberäkning sker lokalt i webbläsaren. Inga externa skript, typsnitt eller nätverksanrop används; källänkar öppnas bara när du väljer dem.</footer>',
        '</main></div></div><script>', SCRIPT, '</script></body></html>',
    ])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if not args.run.is_dir():
        parser.error('--run must be an existing run directory')
    data = load_run(args.run)
    result = render_report(data)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(result, encoding='utf-8')
    print(json.dumps({'report': str(args.output.resolve()), 'profiles': len(data['profiles']), 'bytes': len(result.encode('utf-8'))}))


if __name__ == '__main__':
    main()
