"""Replay the reach finding and a witness path against a finished run's store."""
import json
from pathlib import Path

from tracehound.cli import Command, CommandResult, register
from tracehound.errors import ExitCode, UsageError
from tracehound.graph.interface import open_store
from tracehound.report.export import file_sha256, read_report
from tracehound.runs import check_run_name


def verify(folder: Path) -> CommandResult:
    report = read_report(folder / "report" / "report.json")
    database = folder / (folder.name + ".rl")
    section = report["sections"].get("reach", {})
    query = section.get("query")
    if query not in {"reach", "editorial_reach"} or not section.get("rows"):
        raise UsageError("This report has no saved reach ranking.", code="usage.report")
    with open_store(database, read_only=True) as store:
        checks = {"store_hash": file_sha256(database) == report["run"].get("graph_sha256")}
        rows = store.read(query, section["params"])
        checks["ranking"] = rows == section["rows"]
        if not rows:
            raise UsageError("The graph contains no ranked documents.", code="usage.report")
        top = rows[0]
        finding = next((f for f in report["findings"] if f["key"] == "largest_reach"), None)
        if finding:
            checks["finding"] = all(finding["figures"][k]["count"] == top[k]
                                    and finding["figures"][k]["base"] == top["others"]
                                    for k in ("direct", "total"))
        params = dict(id=top["id"], mode="all", omit_from="", omit_to="", omit_kind="")
        paths = store.read("evidence_paths", params)
        excluded = set(section["params"].get("excluded", []))
        paths = [p for p in paths if p["id"] not in excluded]
        checks["paths"] = (len(paths) == top["total"] and
                           sum(p["hops"] == 1 for p in paths) == top["direct"])
        documented = store.read("evidence_paths", {**params, "mode": "documented"})
        actual_direct = {p["id"] for p in documented if p["hops"] == 1 and p["id"] not in excluded}
        bundle = json.loads((folder / "report" / "graph.json").read_bytes())
        counted = {n["key"] for n in bundle["nodes"] if n["label"] == "Document"
                   and n["properties"].get("counted")} - excluded - {top["id"]}
        exported_direct = {e["from_key"] for e in bundle["relationships"] if e["type"] == "CITES"
                           and e["to_label"] == "Document" and e["to_key"] == top["id"]
                           and e["from_key"] in counted
                           and e["properties"].get("resolution") not in {"name", "claim_date"}}
        checks["documented_direct_ids"] = actual_direct == exported_direct
        witness = paths[-1] if paths else None
    result = {"checks": checks, "query": query, "params": section["params"], "headline": top["headline"],
              "direct": top["direct"], "documented_direct": len(actual_direct), "total": top["total"], "others": top["others"],
              "witness_citing_to_cited": list(reversed(witness["nodes"])) if witness else []}
    passed = all(checks.values())
    titles = {n["key"]: n["properties"].get("headline") or n["key"] for n in bundle["nodes"]
              if n["label"] == "Document"}
    text = [f"{'Verified' if passed else 'Verification failed for'} {folder.name}", top["headline"],
            f"Direct citations: {top['direct']}. Reachable documents: {top['total']} of {top['others']} other records."]
    coverage = report.get("limits", {}).get("completeness", {})
    if coverage.get("status") == "measured":
        totals = coverage["totals"]
        capped = sum(r.get("skipped_cap", 0) for r in coverage.get("rows", []))
        result["collection"] = {**totals, "skipped_cap": capped}
        text.append(f"Collection: {totals['found']} found, {totals['read_full']} read in full, "
                    f"{totals['read_partial']} read in part, {totals['unreadable']} unreadable.")
        if capped:
            text.append(f"Collection limits skipped {capped:,} listing entries.")
    if witness:
        text.append("Citation path (citing to cited): " +
                    " -> ".join(titles.get(key, key) for key in result["witness_citing_to_cited"]))
    text.extend(f"FAILED {name}" for name, ok in checks.items() if not ok)
    return CommandResult(run=folder.name, result=result, text="\n".join(text),
                         exit_code=ExitCode.OK if passed else ExitCode.ERROR)


def configure(parser):
    parser.add_argument("example", help="finished investigation under examples/ or --runs-dir")


def handler(args, ctx):
    name = check_run_name(args.example)
    folder = Path(ctx.runs_dir) / name
    if not folder.exists() and Path(ctx.runs_dir) == Path("runs") and (Path("examples") / name).is_dir():
        folder = Path("examples") / name
    return verify(folder)


register(Command("verify", "check the store hash and replay the report's reach finding", configure, handler))
