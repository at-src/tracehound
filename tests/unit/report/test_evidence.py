"""Cross-engine checks on the published stores and updates to the news findings."""
import json
import runpy
import shutil
import subprocess
from pathlib import Path

import pytest

from tracehound.graph.interface import open_store
from tracehound.report.verify import verify

ROOT = Path(__file__).resolve().parents[3]
EXAMPLES = ROOT / "examples"


@pytest.mark.parametrize("folder", sorted(EXAMPLES.iterdir()), ids=lambda p: p.name)
def test_finished_investigation(folder):
    result = verify(folder)
    assert all(result.result["checks"].values())
    for asset in ("evidence.html", "evidence.js"):
        assert (folder / "report" / asset).read_bytes() == (ROOT / "src/tracehound/report/site" / asset).read_bytes()


@pytest.mark.parametrize(("run", "target", "mode"), [
    ("jensen-coverage", "d-c895f70060475804", "documented"),
    ("react-papers", "d-ef56f396a2c2ec3c", "reliance"),
    ("loper-bright-rulings", "d-10f024158ccd8d09", "direct"),
])
def test_worker_and_native_return_same_documents(run, target, mode):
    node = shutil.which("node")
    if not node:
        pytest.skip("Node is required to run the bundled browser WASM worker")
    folder = EXAMPLES / run
    base = dict(id=target, mode="all", omit_from="", omit_to="", omit_kind="")
    with open_store(folder / (run + ".rl"), read_only=True) as store:
        all_rows = store.read("evidence_paths", base)
        first = all_rows[0]
        cases = [base, {**base, "mode": mode}, {**base, "omit_from": first["id"],
                 "omit_to": target, "omit_kind": first["kinds"][0]}]
        expected = [[[row["id"], row["hops"]] for row in store.read("evidence_paths", params)] for params in cases]
        graph = json.loads((folder / "report/graph.json").read_bytes())
        relay = next(e["from_key"] for e in graph["relationships"] if e["type"] == "PUBLISHED")
        cases.append({"id": target, "source": relay})
        expected.append([[r["id"], r["hops"]] for r in store.read("without_intermediary", cases[-1])])
    script = Path(__file__).with_name("evidence-worker.mjs")
    result = subprocess.run([node, "--experimental-default-type=module", str(script), str(folder / "report"),
                             json.dumps(cases)], capture_output=True, text=True, check=True, timeout=120)
    assert json.loads(result.stdout) == expected
    if run == "jensen-coverage":
        assert [sum(hops == 1 for _, hops in rows) for rows in expected[:2]] == [177, 57]
    if run == "react-papers":
        assert len(expected[1]) == 8


def test_editorial_ranking_separates_quote_page_and_external_domain():
    folder = EXAMPLES / "musk-trump-accounts-full"
    report = json.loads((folder / "report/report.json").read_bytes())
    reach = report["sections"]["reach"]
    quote = "d-4a23e86b0ec9fad9"
    assert quote not in {row["id"] for row in reach["rows"]}
    assert any(row["id"] == quote and row["record_class"] == "linked page"
               for row in reach["parts"]["linked_pages"]["rows"])
    finding = next(f for f in report["findings"] if f["key"] == "most_cited")
    assert "external domain" in finding["title"] and "x.com" in finding["details"][0]
    graph = json.loads((folder / "report/graph.json").read_bytes())
    edges = [e for e in graph["relationships"] if e["type"] == "CITES" and e["to_label"] == "Document"]
    assert len(edges) == 134 and all(e["properties"]["resolution"] == "url" for e in edges)


def test_frozen_attribution_benchmark():
    score = runpy.run_path(str(ROOT / "tests/fixtures/attribution/score.py"))["score"]
    result = score()
    assert result["mistakes"] == []
    assert result["by_reviewer"]["agent"] == {
        "cases": 10, "document_cases": 2, "correct_documents": 2,
        "outlet_cases": 8, "correct_outlets": 8, "correctly_left_at_outlet": 8,
        "false_document_assignments": 0,
    }
