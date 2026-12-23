#!/usr/bin/env python3
"""Regenerate eval_report.json (deterministic, byte-stable) and run the
golden checks against it."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from martech_flow_contract_kit.evals import golden_checks, report_bytes

if __name__ == "__main__":
    root = pathlib.Path(__file__).parent
    data = report_bytes()
    (root / "eval_report.json").write_text(data)
    ok, failures = golden_checks()
    for f in failures:
        print(f"FAIL: {f}")
    print("eval_report.json written; golden evals:",
          "PASS" if ok else "FAIL")
    raise SystemExit(0 if ok else 1)
