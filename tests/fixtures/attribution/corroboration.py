"""Evaluate outlet-credit resolution against a separate URL edge in the Jensen snapshot."""
import json
import shutil
import tempfile
from collections import Counter, defaultdict
from pathlib import Path

from tracehound.analyse.resolve import resolve_credits
from tracehound.graph.interface import open_store

folder = Path(__file__).resolve().parents[3] / "examples/jensen-coverage"
graph = json.loads((folder / "report/graph.json").read_bytes())
documents = {n["key"]: n["properties"] for n in graph["nodes"] if n["label"] == "Document"}
publishers = defaultdict(set)
links = defaultdict(set)
credits = set()
for edge in graph["relationships"]:
    a, b, props = edge["from_key"], edge["to_key"], edge["properties"]
    if edge["type"] == "PUBLISHED":
        publishers[b].add(a)
    elif edge["type"] == "CITES":
        if props.get("resolution") == "url" and edge["to_label"] == "Document":
            links[a].add(b)
        if props.get("kind") in {"credit", "first_credit"}:
            outlet = props.get("credited_source") or (b if edge["to_label"] == "Source" else None)
            if outlet:
                credits.add((a, outlet, props["kind"], props.get("evidence")))
cases = []
for citing, outlet, kind, evidence in sorted(credits):
    matches = [d for d in links[citing] if outlet in publishers[d]]
    if len(matches) == 1:
        cases.append((citing, outlet, kind, evidence, matches[0]))
counts = Counter()
latest_counts = Counter()


def latest_from_outlet(citing, outlet):
    """Most recent eligible publication, leaving timestamp ties unresolved."""
    origin = documents[citing]
    if not origin.get("date"):
        return None
    cutoff = origin.get("published_at") or origin["date"] + "T23:59:59Z"
    eligible = defaultdict(list)
    for key, doc in documents.items():
        if key == citing or outlet not in publishers[key] or not doc.get("counted") or not doc.get("date"):
            continue
        stamp = doc.get("published_at") or doc["date"] + "T00:00:00Z"
        if stamp <= cutoff:
            eligible[stamp].append(key)
    newest = eligible[max(eligible)] if eligible else []
    return newest[0] if len(newest) == 1 else None


with tempfile.TemporaryDirectory() as tmp:
    db = Path(tmp) / "copy.rl"
    shutil.copyfile(folder / "jensen-coverage.rl", db)
    with open_store(db) as store:
        resolve_credits(store, sorted({c[0] for c in cases}))
        for citing, outlet, kind, evidence, target in cases:
            rows = store.read("cites_from", {"id": citing, "limit": 100000})
            assigned = {r["to_id"] for r in rows if r["to_label"] == "Document"
                        and outlet in publishers[r["to_id"]] and r["kind"] == kind and r["evidence"] == evidence}
            outcome = "agrees_with_url" if assigned == {target} else "different_article" if assigned else "abstained"
            counts[outcome] += 1
            latest = latest_from_outlet(citing, outlet)
            latest_counts["abstained" if latest is None else "agrees_with_url" if latest == target else "different_article"] += 1
print(json.dumps({"cases": len(cases), "distinct_link_targets": len({c[-1] for c in cases}), **counts,
                  "latest_from_outlet": latest_counts, "outlet_only": {"abstained": len(cases)}}, indent=2))
