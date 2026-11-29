#!/usr/bin/env -S uv run --quiet
# /// script
# requires-python = ">=3.10"
# ///
"""Run every URL in bench/urls.tsv through loop_browser.py with one engine.

  bench/run.py <engine> <run-name>
      Writes bench/runs/<run-name>/<n>.txt and bench/runs/<run-name>/results.tsv
      (n, expected, state, http, chars, signals, title, url). One host is never hit twice in a run.
"""
import csv
import json
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
GAP_SECONDS = 3


def main(engine: str, run_name: str) -> int:
    rows = list(csv.DictReader((HERE / "urls.tsv").open(), delimiter="\t"))
    run_dir = HERE / "runs" / run_name
    run_dir.mkdir(parents=True, exist_ok=True)
    lines = ["n\ttruth\tstate\thttp\tchars\tsignals\ttitle\turl\n"]
    for n, row in enumerate(rows, 1):
        out = run_dir / f"{n:02d}.txt"
        proc = subprocess.run(
            ["uv", "run", "--quiet", str(HERE.parent / "loop_browser.py"), "open", row["url"], "--out", str(out), "--engine", engine],
            capture_output=True, text=True, timeout=120,
        )
        last = (proc.stdout.strip().splitlines() or ["{}"])[-1]
        r = json.loads(last) if last.startswith("{") else {"state": "error", "error": proc.stderr[-200:]}
        signals = ";".join(r.get("signals", [])) or r.get("error", "")
        title = r.get("title", "").replace("\t", " ")
        lines.append(f"{n:02d}\t{row['truth']}\t{r['state']}\t{r.get('http', '')}\t{r.get('chars', '')}\t{signals}\t{title}\t{row['url']}\n")
        sys.stderr.write(lines[-1])
        time.sleep(GAP_SECONDS)
    (run_dir / "results.tsv").write_text("".join(lines))
    return 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:3]))
