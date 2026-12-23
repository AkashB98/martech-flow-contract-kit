"""Stdlib-only / no-network guard: scan the package sources for banned
imports and network calls, following the sibling-kit pattern."""
import pathlib
import unittest

ROOT = pathlib.Path(__file__).parent.parent
BANNED = ("socket", "urllib", "requests", "http.client", "ftplib")


class TestNoNetwork(unittest.TestCase):
    def test_no_banned_imports(self):
        offenders = []
        for py in ROOT.rglob("*.py"):
            if ".git" in py.parts:
                continue
            text = py.read_text()
            for mod in BANNED:
                if f"import {mod}" in text or f"from {mod}" in text:
                    offenders.append(f"{py.name}: {mod}")
        self.assertEqual(offenders, [])


if __name__ == "__main__":
    unittest.main()
