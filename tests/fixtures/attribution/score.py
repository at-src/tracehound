"""Replay the frozen cases on private copies of the two published graphs."""
import json
import shutil
import tempfile
from collections import Counter, defaultdict
from pathlib import Path

from tracehound.analyse.resolve import resolve_credits
from tracehound.graph.interface import open_store

CASES = Path(__file__).with_name("cases.json")
EXAMPLES = CASES.resolve().parents[3] / "examples"


def score():
    groups = defaultdict(list)
    for case in json.loads(CASES.read_bytes()):
        groups[case["run"]].append(case)
    counts = defaultdict(Counter)
    mistakes = []
    with tempfile.TemporaryDirectory() as tmp:
        for run, cases in groups.items():
            copied = Path(tmp) / (run + ".rl")
            shutil.copyfile(EXAMPLES / run / copied.name, copied)
            with open_store(copied) as store:
                resolve_credits(store, sorted({c["from_id"] for c in cases}))
                for case in cases:
                    rows = store.read("cites_from", {"id": case["from_id"], "limit": 100000})
                    matches = [r for r in rows if r["kind"] == case["kind"] and
                               r["evidence"] == case["evidence"] and case["sentence_index"] in r["sentence_indexes"]]
                    docs = {r["to_id"] for r in matches if r["to_label"] == "Document"}
                    outlets = {r["to_id"] for r in matches if r["to_label"] == "Source"}
                    expected = case["expected_document"]
                    stats = counts[case["reviewer"]]
                    stats["cases"] += 1
                    if expected:
                        stats["document_cases"] += 1
                        ok = docs == {expected}
                        stats["correct_documents"] += int(ok)
                    else:
                        stats["outlet_cases"] += 1
                        stats["correct_outlets"] += int(case["source"] in outlets)
                        stats["correctly_left_at_outlet"] += int(not docs and case["source"] in outlets)
                        ok = not docs and case["source"] in outlets
                    stats["false_document_assignments"] += len(docs - ({expected} if expected else set()))
                    if not ok:
                        mistakes.append({"from":case["from_id"], "expected":expected or case["source"],
                                         "documents":sorted(docs), "outlets":sorted(outlets)})
    return {"by_reviewer": dict(counts), "mistakes": mistakes}


if __name__ == "__main__":
    result = score()
    print(json.dumps(result, indent=2))
    raise SystemExit(bool(result["mistakes"]))

