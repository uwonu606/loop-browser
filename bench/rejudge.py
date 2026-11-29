#!/usr/bin/env -S uv run --quiet
# /// script
# requires-python = ">=3.10"
# ///
"""Re-classify a saved bench run with the current classifier and score it against bench/urls.tsv.

  bench/rejudge.py <run-name>
      Prints per-row truth/state and a score line. No network.
      "gates caught" counts gate pages (truth != ok) reported as anything but ok;
      "false gates" counts content pages (truth == ok) reported as a gate.
"""
import csv
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from loop_browser import classify  # noqa: E402


def read_saved(path: Path) -> tuple[int | None, str, str, str]:
    head, _, text = path.read_text().partition("\n\n")
    lines = head.splitlines()
    title = lines[0].removeprefix("# ")
    final_url = lines[1].removeprefix("URL: ")
    http_raw = lines[2].removeprefix("HTTP: ")
    return int(http_raw) if http_raw.isdigit() else None, title, final_url, text


def main(run_name: str) -> int:
    truths = [r["truth"] for r in csv.DictReader((HERE / "urls.tsv").open(), delimiter="\t")]
    run_dir = HERE / "runs" / run_name
    gates = caught = exact = false_gates = 0
    for n, truth in enumerate(truths, 1):
        saved = run_dir / f"{n:02d}.txt"
        if not saved.exists():
            print(f"{n:02d}\t{truth}\tmissing")
            continue
        verdict = classify(*read_saved(saved))
        exact += verdict.state == truth
        if truth == "ok":
            false_gates += verdict.state != "ok"
        else:
            gates += 1
            caught += verdict.state != "ok"
        print(f"{n:02d}\t{truth}\t{verdict.state}\t{';'.join(verdict.signals)}")
    print(f"gates caught {caught}/{gates} · false gates {false_gates}/{len(truths) - gates} · exact label {exact}/{len(truths)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
