"""Cheap ten-aspect definition probe; no biography edits or production promotion."""
import argparse
import hashlib
import json
from pathlib import Path

from inference_client import GroundedClient, completion_failure
from rich_pipeline import parse_json
from rich_temperament_aspects import payload, validate

SYSTEM = """Du får tio modellerade BFAS-aspektpoäng för en fiktiv vuxen. T-skala 20–80,
50 är modellens mittpunkt, 10 poäng är ungefär en standardavvikelse.
Värden nära 50 anger ingen stark särprägel; 57 är inte en extrem.

Begreppens betydelse i just BFAS:
compassion: känslighet för andras känslor och behov.
politeness: respektfullhet, återhållsamhet i motsättningar och social hänsyn.
industriousness: uthållighet, självdisciplin och att få uppgifter gjorda.
orderliness: ordningsbehov och att vilja ha saker organiserade.
assertiveness: att ta plats, föra fram sin mening och ta ledningen.
enthusiasm: social värme, sällskapsglädje och positiva känslouttryck.
volatility: lättväckt irritation och känslomässig reaktivitet.
withdrawal: oro, osäkerhet och benägenhet att tappa modet inför svårigheter.
intellect: intresse för och engagemang i idéer och abstrakta resonemang.
openness: estetisk mottaglighet och fantasi.

Withdrawal betyder här INTE introversion, social isolering eller att undvika
stora grupper. Openness är en egen aspekt, inte hela domänen Openness/Intellect.
Flit är inte perfektionism; intellect-poängen är inget uppmätt IQ-värde.
Aspekterna inom ett par kan skilja sig åt. Ingen poäng bevisar en händelse.

Skriv 35–70 ord på naturlig svenska med högst två möjliga vardagliga handlings-
eller reaktionsmönster som passar kombinationen. Välj det som skiljer profilen;
räkna inte upp alla drag eller skriv en klinisk bedömning. Du vet inget om
personens namn, kön, ålder, familj, yrke, tro, hälsa eller fritidsintressen och
ska inte tilldela sådana uppgifter. Inget obligatoriskt beröm, problem eller
försonande slut. Svara endast med JSON: {"skiss":"text"}."""


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--run", type=Path, required=True)
    ap.add_argument("--output", type=Path, required=True)
    ap.add_argument("--key-file", required=True)
    args = ap.parse_args()
    manifest = json.loads((args.run / "manifest.json").read_text())
    rows = json.loads((args.run / "sampled.json").read_text())
    args.output.mkdir(parents=True, exist_ok=False)
    client = GroundedClient(manifest["model"], key_file=args.key_file, timeout=180)
    index = []
    for row in rows:
        scores = next(a["value"] for a in row["components"]["assignments"] if a["id"] == "personality_bfas_aspects")
        # Only numeric aspects enter the model request. Names are local report metadata.
        response = client.chat([{"role": "system", "content": SYSTEM},
                                {"role": "user", "content": json.dumps(payload(scores))}],
                               max_tokens=420, temperature=.7)
        errors = [completion_failure(response)] if completion_failure(response) else []
        value = None
        if not errors:
            try:
                value = parse_json(response["text"])
                errors = validate(value)
            except ValueError as error:
                errors = [str(error)]
        result = {"id": row["id"], "name": row["base"]["name"], "scores": scores,
                  "prompt_sha256": hashlib.sha256(SYSTEM.encode()).hexdigest(),
                  "definition_source": "https://ipip.ori.org/BFASKeys.htm",
                  "result": value, "errors": errors, "receipt": response}
        (args.output / (row["id"] + ".json")).write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
        index.append({k: result[k] for k in ("id", "name", "result", "errors")})
        print(json.dumps(index[-1], ensure_ascii=False), flush=True)
    (args.output / "summary.json").write_text(json.dumps(index, ensure_ascii=False, indent=2) + "\n")


if __name__ == "__main__":
    main()
