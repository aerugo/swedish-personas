"""Experimental, order-swapped comparison of an original and a proposed change.

Candidate generation never implies permission to apply it. The judge never sees
which candidate is original, prior criticism, scores, or the editor's rationale.
The executable default is retain; retaining an invalid original is NOT acceptance.
Two judgments by the same model are correlated evidence, not independent proof.
"""
import copy
import random

from rich_assessment import quoted_at
from rich_pipeline import StageRunner, digest, write_json

VERSION = "rich-blind-choice-0.1"
SYSTEM = """Jämför två kandidater till samma fiktiva svenska personporträtt.
Välj vilken som bäst uppfyller det givna målet och de fasta förutsättningarna.
Det finns ingen förväntan att någon ska vinna. Likvärdiga och osäkra jämförelser
är egna utfall. Kandidaternas ordning säger inget om kvalitet eller tillkomst.
Du ska inte skriva om dem eller föreslå ändringar.

Bedöm konkreta relationer, vardagsdetaljer, naturlig svenska och faktisk förenlighet
med underlaget. Längre text är inte automatiskt bättre. Ett stillsamt eller nöjt
liv behöver ingen konflikt. En ovanlig men möjlig kombination är inte ett fel.
Vanliga fiktiva detaljer och personliga motiv får utvecklas utöver grunduppgifterna;
att de saknar egen statistik är inte en nackdel. Större fasta livsfakta ska bevaras.
Mätkategorier behåller sina perioder, nämnare och trösklar.

JSON:
{"verdict":"A|B|equivalent|uncertain",
 "advantages":[{"candidate":"A|B", "path":"/texts/persona", "quote":"exakt citat",
                 "reason":"konkret fördel i jämförelsen"}],
 "regressions":[{"candidate":"A|B", "path":"/texts/persona", "quote":"exakt citat",
                  "severity":"material|minor", "reason":"konkret förlust eller fel jämfört med den andra"}],
 "uncertainties":["olöst fråga som påverkar valet"],
 "reason":"kort jämförande motivering"}.
Citera endast befintlig text på angiven JSON-sökväg i respektive kandidat.
Tomma listor är giltiga. Vid likvärdighet behöver inga skillnader uppfinnas.
"""


def validate_choice(result, candidates):
    errors = []
    if not isinstance(result, dict):
        return ["Comparison must be an object"]
    if result.get("verdict") not in {"A", "B", "equivalent", "uncertain"}:
        errors.append("verdict must be A, B, equivalent or uncertain")
    for key in ("advantages", "regressions"):
        records = result.get(key)
        if not isinstance(records, list):
            errors.append(key + " must be a list, possibly empty")
            continue
        for record in records:
            if not isinstance(record, dict):
                errors.append(key + " entries must be objects")
                continue
            candidate = record.get("candidate")
            if candidate not in candidates or not quoted_at(candidates.get(candidate, {}), record.get("path"), record.get("quote")):
                errors.append(key + " requires an exact quotation at the path in the named candidate")
            if not isinstance(record.get("reason"), str) or not record["reason"].strip():
                errors.append(key + " requires a concrete reason")
            if key == "regressions" and record.get("severity") not in {"material", "minor"}:
                errors.append("regression severity must be material or minor")
    if not isinstance(result.get("uncertainties"), list) or any(not isinstance(x, str) for x in result.get("uncertainties", [])):
        errors.append("uncertainties must be a list of strings")
    if not isinstance(result.get("reason"), str) or not result["reason"].strip():
        errors.append("Comparison needs a reason")
    return errors


def decide(comparisons, original_errors=(), proposed_errors=()):
    """Apply a fixed decision rule, never a model's self-rated confidence."""
    original_errors, proposed_errors = list(original_errors), list(proposed_errors)
    selected, reason = "original", "comparison_incomplete"
    winners = []
    if len(comparisons) == 2:
        winner_maps = [c["label_map"] for c in comparisons]
        if any(set(m) != {"A", "B"} or set(m.values()) != {"original", "proposed"} for m in winner_maps):
            raise ValueError("Both comparisons require exact original/proposed maps")
        if winner_maps[0] == winner_maps[1]:
            raise ValueError("Second comparison must reverse candidate order")
        winners = [c["label_map"].get(c["result"]["verdict"], c["result"]["verdict"]) for c in comparisons]
        if proposed_errors:
            reason = "proposal_failed_hard_checks"
        elif winners != ["proposed", "proposed"]:
            reason = "no_order_stable_proposal_advantage"
        else:
            grounded_advantage = all(any(c["label_map"][a["candidate"]] == "proposed" for a in c["result"]["advantages"]) for c in comparisons)
            loss = any(c["label_map"][a["candidate"]] == "proposed" and a["severity"] == "material" for c in comparisons for a in c["result"]["regressions"])
            uncertainty = any(c["result"]["uncertainties"] for c in comparisons)
            if not grounded_advantage:
                reason = "no_located_proposal_advantage"
            elif loss:
                reason = "proposal_has_material_regression"
            elif uncertainty:
                reason = "unresolved_comparison"
            else:
                selected, reason = "proposed", "order_stable_advantage_without_reported_material_loss"
    return {"selected": selected, "reason": reason, "normalized_verdicts": winners,
            "hard_check_status": "unresolved" if (original_errors if selected == "original" else proposed_errors) else "passed",
            "original_errors": original_errors, "proposed_errors": proposed_errors,
            "semantic_acceptance": "not_established_by_selection"}


def compare_candidates(person_id, original, proposed, context, output, client,
                       *, stage="blind_choice", seed=0, original_errors=(), proposed_errors=()):
    """Preserve both candidates and receipts. No profile is mutated here."""
    from pathlib import Path
    receipt = {"version": VERSION, "original_sha256": digest(original), "proposed_sha256": digest(proposed),
               "context_sha256": digest(context), "comparisons": [], "model": client.model}
    if original == proposed:
        receipt["decision"] = {"selected": "original", "reason": "identical_candidates_no_inference",
                               "hard_check_status": "unresolved" if original_errors else "passed",
                               "original_errors": list(original_errors), "proposed_errors": list(proposed_errors),
                               "semantic_acceptance": "not_established_by_selection"}
    else:
        runner = StageRunner(output, client)
        order = ["original", "proposed"]
        random.Random(digest([seed, person_id, stage])).shuffle(order)
        values = {"original": original, "proposed": proposed}
        for index in range(2):
            mapping = dict(zip(("A", "B"), order if index == 0 else list(reversed(order))))
            candidates = {label: copy.deepcopy(values[value]) for label, value in mapping.items()}
            payload = {"context": context, "candidates": candidates}
            result = runner.run(person_id, stage + "_order" + str(index), SYSTEM, payload,
                                lambda response: validate_choice(response, candidates), temperature=0, max_tokens=2400)
            receipt["comparisons"].append({"label_map": mapping, "result": result})
        receipt["decision"] = decide(receipt["comparisons"], original_errors, proposed_errors)
    receipt["limitations"] = ["Same-model order swaps are correlated, not independent votes.",
                               "Quoted evidence validates location, not the judge's interpretation.",
                               "Retaining a candidate does not establish quality or population realism."]
    write_json(Path(output) / "choices" / person_id / (stage + ".json"), receipt)
    return receipt
