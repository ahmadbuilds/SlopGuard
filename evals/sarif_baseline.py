"""Write SARIF logs for every recorded evaluation report, for side-by-side review."""

from __future__ import annotations

import glob
import json
from pathlib import Path

from slopguard.sarif import build_sarif

REPORTS = "evals/reports/*.json"
OUT_DIR = Path("evals/sarif")


def main() -> None:
    OUT_DIR.mkdir(exist_ok=True)
    for path in glob.glob(REPORTS):
        report = json.load(open(path))
        log = build_sarif(report)
        name = Path(path).stem + ".sarif"
        (OUT_DIR / name).write_text(json.dumps(log))
        print(f"wrote {name}")


if __name__ == "__main__":
    main()
