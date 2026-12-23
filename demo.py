#!/usr/bin/env python3
"""Demo: clean run + each planted break in isolation, with $ impact."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from martech_flow_contract_kit.cli import main

if __name__ == "__main__":
    raise SystemExit(main(["demo"]))
