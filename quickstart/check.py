"""Exercise the public CLI with fixture answers for the fictional neutral headlines."""
import json
import subprocess
import tempfile
from pathlib import Path


def main():
    with tempfile.TemporaryDirectory() as tmp:
        def cli(command, *args, expected=0):
            proc = subprocess.run(["tracehound", command, "harbor-trace", *args, "--runs-dir", tmp, "--json"],
                                  capture_output=True, encoding="utf-8")
            if proc.returncode != expected:
                raise RuntimeError(proc.stdout + proc.stderr)
            return json.loads(proc.stdout)["result"]

        cli("init", "--from-config", "quickstart/run.toml")
        assert cli("run", expected=3)["stopped_at"] == "tone"
        folder = Path(tmp) / "harbor-trace"
        requests = list(folder.glob("model/tone/*/input.json"))
        assert len(requests) == 3
        for request in requests:
            user = json.loads(request.read_bytes())["user"]
            items = json.loads(user.split("<<<QUOTED_DATA\n")[1].split("\nQUOTED_DATA>>>")[0])
            reply = {"scores": [{"id": item["id"], "score": 0} for item in items]}
            request.with_name("response.txt").write_text(json.dumps(reply), encoding="utf-8")
        cli("run")
        result = cli("verify")
        assert (result["direct"], result["total"]) == (2, 3)
        target = result["witness_citing_to_cited"][-1]
        surviving = cli("query", "without_intermediary", "--param", "id=" + target,
                        "--param", "source=wire")["rows"]
        assert len(surviving) == 2 and all(r["hops"] == 1 for r in surviving)
        rows = cli("query", "cites_from", "--param", "id=d-3cae1f07d2532c2b", "--param", "limit=10")["rows"]
        assert [(r["to_label"], r["to_id"]) for r in rows] == [("Source", "wire")]
        assert (folder / "report/index.html").is_file()
        print("Verified two direct citations, three reachable records and an outlet-level Wire credit.")


if __name__ == "__main__":
    main()
