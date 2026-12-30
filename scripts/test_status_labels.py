#!/usr/bin/env python3
"""Test the cookbook status labels are in sync with the live fleet (re-probed 2026-12-30).

Run: python3 scripts/test_status_labels.py
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "scripts" / "status-labels.py"

STALE = [
    "RETIRED 2026-11-24",
    "deploy rolling out",
    "12 x402 services",
    "not purchase-eligible",
    "law citations $0.05",
    "intent router $0.50",
]


def main() -> int:
    rc = subprocess.call([sys.executable, str(SCRIPT), "--check"])
    assert rc == 0, f"status-labels --check failed (rc={rc})"
    for rel in ["README.md", "recipes/09-briefsnap.md", "recipes/12-vault-pro.md",
                "recipes/14-sentry-forge.md", "recipes/16-tradingagents.md",
                "recipes/18-staci-tradingagents.md", "registry/payto-registry.json"]:
        text = (ROOT / rel).read_text(encoding="utf-8")
        for s in STALE:
            assert s not in text, f"{rel} still contains {s!r}"
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert "12 priced SKUs across 7 services" in readme
    assert "live 402 verified 2026-12-30" in readme
    print("OK: cookbook status labels in sync")
    return 0


if __name__ == "__main__":
    sys.exit(main())
