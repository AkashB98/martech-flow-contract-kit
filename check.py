#!/usr/bin/env python3
"""Golden-eval check: exit 0 when every pinned expectation holds, else 1.

This follows the sibling-kit pattern (e.g. best-of-n-selection-eval-kit):
check.py verifies the golden evals — clean run at zero findings and each
planted break caught by name with its pinned pipeline-$ impact. It does
NOT exit 1 merely because broken data exists; the broken flows are part
of the eval fixtures and are expected to be caught.
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from martech_flow_contract_kit.evals import golden_checks

if __name__ == "__main__":
    ok, failures = golden_checks()
    for f in failures:
        print(f"FAIL: {f}")
    print("golden evals: PASS" if ok else "golden evals: FAIL")
    raise SystemExit(0 if ok else 1)
