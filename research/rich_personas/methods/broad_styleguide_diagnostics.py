"""Descriptive corpus checks, not an automated literary acceptance judgment."""
import argparse
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import re
import statistics


def measure(profiles):
    shared = defaultdict(set)
    people = []
    for p in profiles:
        fields = {}
        for field, text in p["texts"].items():
            words = re.findall(r"[\wåäöÅÄÖ]+", text.lower())
            for i in range(len(words)-4):
                shared[" ".join(words[i:i+5])].add(p["id"])
            sentences = re.split(r"(?<=[.!?])\s+", text)
            fields[field] = {"words": len(text.split()), "opening": sentences[0],
                             "ending": sentences[-1],
                             "negation_sentences_for_reading": [s for s in sentences if re.search(r"\b(inte|inga|ingen|inget|aldrig|saknar)\b",s,re.I)]}
        people.append({"id":p["id"],"name":p["base"]["name"],"age":p["base"]["age"],
                       "total_words":sum(f["words"] for f in fields.values()),"fields":fields})
    counts = [p["total_words"] for p in people]
    phrases = [{"phrase":s,"person_count":len(ids),"person_ids":sorted(ids)}
               for s,ids in shared.items() if len(ids)>=3]
    phrases.sort(key=lambda x:(-x["person_count"],x["phrase"]))
    return {"n":len(profiles), "text_fields":sum(len(p["texts"]) for p in profiles),
            "median_words":statistics.median(counts) if counts else None,
            "min_words":min(counts) if counts else None,"max_words":max(counts) if counts else None,
            "people":people,"five_word_phrases_in_at_least_three_people":phrases}


def main(run):
    cases = json.loads((run/"cases.json").read_text())
    profiles = list(map(json.loads,(run/"profiles.jsonl").read_text().splitlines()))
    ids = {p["id"] for p in profiles}
    prior = [c["source_profile"] for c in cases if c["id"] in ids]
    usage = {"prompt_tokens":0,"completion_tokens":0,"total_tokens":0}
    receipts=[]
    for path in sorted((run/"stages").glob("*/prose.attempt*.json")):
        r=json.loads(path.read_text())["receipt"]
        receipts.append({"path":str(path.relative_to(run)),"usage":r.get("usage"),
                         "elapsed_seconds":r.get("elapsed_seconds")})
        for key in usage: usage[key]+=r.get("usage",{}).get(key,0)
    result={"profile_file_sha256":hashlib.sha256((run/"profiles.jsonl").read_bytes()).hexdigest(),
            "scope":"Descriptive measurements only. Negation flags are reading aids, not forbidden-language matches; repeated phrases may be normal Swedish.",
            "current":measure(profiles),"prior_same_people":measure(prior),
            "usage_known_receipts":usage,"saved_response_count":len(receipts),"receipts":receipts}
    (run/"corpus_diagnostics.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n")
    print(json.dumps({"n":len(profiles),"current_median_words":result["current"]["median_words"],
                     "prior_median_words":result["prior_same_people"]["median_words"],"usage":usage},ensure_ascii=False))


if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--run",type=Path,required=True)
    main(ap.parse_args().run)
