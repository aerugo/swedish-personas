"""Render a read-only, matched whole-portrait development comparison."""
import argparse
import html
import json
import os
from pathlib import Path


FIELDS = (
    ("persona", "Porträtt"),
    ("cultural_background", "Bakgrund och sammanhang"),
    ("professional_persona", "Arbetsliv och vardag"),
    ("skills_and_expertise", "Kunskaper och färdigheter"),
    ("hobbies_and_interests", "Intressen"),
    ("career_goals_and_ambitions", "Planer och ambitioner"),
    ("sports_persona", "Rörelse och idrott"),
    ("arts_persona", "Konst och kultur"),
    ("travel_persona", "Resor och utflykter"),
    ("culinary_persona", "Mat och måltider"),
    ("healthcare_persona", "Hälsa och omsorg"),
)


def read_run(path):
    path = Path(path)
    manifest = json.loads((path / "manifest.json").read_text())
    profiles = {p["id"]: p for p in map(json.loads, (path / "profiles.jsonl").read_text().splitlines())}
    selection = manifest.get("development_selection", {}).get("selected_ids", [])
    return manifest, profiles, selection


def esc(value):
    return html.escape(str(value), quote=True)


def portrait(profile):
    if profile is None:
        return '<p class="missing">No completed portrait. Inspect the run failure receipt.</p>'
    return "".join(
        f'<section><h4>{esc(label)}</h4><p>{esc(profile["texts"].get(key, ""))}</p></section>'
        for key, label in FIELDS
    ) + "".join(
        f'<section><h4>{esc(label)}</h4><p>{esc(", ".join(profile.get(key, [])))}</p></section>'
        for key, label in (("skills_and_expertise_list", "Kunskapslista"),
                           ("hobbies_and_interests_list", "Intresselista"))
    )


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--control", type=Path, required=True)
    ap.add_argument("--personality", type=Path, required=True)
    ap.add_argument("--output", type=Path, required=True)
    ap.add_argument("--control-label")
    ap.add_argument("--personality-label")
    ap.add_argument("--description")
    ap.add_argument("--reading", type=Path)
    args = ap.parse_args()
    cm, cp, ci = read_run(args.control)
    pm, pp, pi = read_run(args.personality)
    if ci != pi or not ci or cm["seed"] != pm["seed"]:
        raise ValueError("Runs do not have the same declared people and seed")
    control_label = args.control_label or cm['recipe']
    personality_label = args.personality_label or pm['recipe']
    title = control_label + ' / ' + personality_label
    description = args.description or (
        'Matched development people. Work and life details can differ between arms; '
        'this comparison is not a release acceptance or a population estimate. '
        'Inspect each full run for the exact method and preserved failures.')
    reading = ''
    if args.reading:
        import hashlib
        note = json.loads(args.reading.read_text())
        for label, path in [('control', args.control), ('personality', args.personality)]:
            if note['profile_hashes'][label] != hashlib.sha256((path/'profiles.jsonl').read_bytes()).hexdigest():
                raise ValueError('Reading does not match displayed profiles: ' + label)
        reading = '<section><h2>Reading and decision</h2><p>' + esc(note['summary']) + '</p><ul>' + ''.join(
            '<li><strong>' + esc(f['title']) + '</strong> ' + esc(f['description']) + '</li>'
            for f in note.get('findings', [])) + '</ul><p>' + esc(note['scope']) + '</p></section>'
    args.output.parent.mkdir(parents=True, exist_ok=True)
    control_link = os.path.relpath(args.control / "report.html", args.output.parent)
    personality_link = os.path.relpath(args.personality / "report.html", args.output.parent)
    blocks = []
    for i, ident in enumerate(ci, 1):
        a, b = cp.get(ident), pp.get(ident)
        p = a or b
        name = p["base"]["name"] if p else ident
        age = p["base"]["age"] if p else "?"
        assignment = next((x for x in b.get("initial_components", [])
                           if x["id"] == "personality_big_five"), None) if b else None
        scores = ", ".join(f"{k}: {v}" for k, v in assignment["value"].items()) if assignment else "No completed personality profile"
        aspects = next((x for x in b.get('initial_components', [])
                        if x['id']=='personality_bfas_aspects'), None) if b else None
        aspect_text = ', '.join(f'{k}: {v}' for k,v in aspects['value'].items()) if aspects else ''
        sketch = (b.get("temperament_tolkning") or {}).get("skiss", "") if b else ""
        sketch_label = personality_label
        if not sketch and a:
            sketch = (a.get('temperament_tolkning') or {}).get('skiss', '')
            sketch_label = control_label
        blocks.append(
            f'<article id="person-{i}"><header><h2>{esc(name)} <small>{esc(age)} år</small></h2>'
            f'<p class="meta">{esc(ident)} · PIAAC-modelled scores: {esc(scores)}</p>'
            + (f'<p class="meta">Ten modeled BFAS aspects: {esc(aspect_text)}</p>' if aspects else '') +
            f'<p class="sketch">Sketch supplied to {esc(sketch_label)}: {esc(sketch)}</p></header>'
            f'<div class="pair"><div><h3>{esc(control_label)}</h3>{portrait(a)}</div>'
            f'<div><h3>{esc(personality_label)}</h3>{portrait(b)}</div></div></article>'
        )
    nav = " ".join(f'<a href="#person-{i}">{esc((cp.get(x) or pp.get(x))["base"]["name"])}</a>'
                   for i, x in enumerate(ci, 1) if cp.get(x) or pp.get(x))
    page = f'''<!doctype html><html lang="sv"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Matched Swedish Personas: {esc(title)}</title>
<style>body{{font:17px/1.55 system-ui,sans-serif;color:#20242a;background:#f6f5f1;margin:0}}main{{max-width:1500px;margin:auto;padding:2rem}}h1,h2,h3,h4{{line-height:1.2}}h1{{font-size:2.2rem}}h2{{font-size:1.8rem}}h4{{margin-bottom:.3rem}}a{{color:#07516f}}nav a{{margin-right:1rem}}article{{background:white;border:1px solid #d9d9d2;border-radius:12px;padding:1.4rem;margin:2rem 0}}small,.meta{{color:#555}}.pair{{display:grid;grid-template-columns:1fr 1fr;gap:1.8rem}}.pair>div{{min-width:0}}section{{border-top:1px solid #e3e3dc;padding:.15rem 0 1rem}}section p{{margin-top:0;white-space:pre-wrap}}.sketch{{background:#eef2ee;padding:.8rem;border-left:4px solid #59836d}}.missing{{color:#8b2b2b}}@media(max-width:800px){{.pair{{grid-template-columns:1fr}}.pair>div+div{{border-top:3px solid #444}}}}</style>
<main><h1>{esc(title)}</h1>
<p>{esc(description)}</p>{reading}
<p><a href="{esc(control_link)}">Full control run and production explanation</a> · <a href="{esc(personality_link)}">Full personality run and production explanation</a></p>
<nav>{nav}</nav>{''.join(blocks)}</main></html>'''
    args.output.write_text(page, encoding="utf-8")
    print(json.dumps({"output": str(args.output.resolve()), "people": len(ci), "bytes": args.output.stat().st_size}))


if __name__ == "__main__":
    main()
