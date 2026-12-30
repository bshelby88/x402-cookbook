#!/usr/bin/env python3
"""status-labels.py - keep the cookbook's status labels in sync with the live fleet.

Re-probed 2026-12-30 (Base mainnet x402 402 challenges, canonical payTo
0x9b8a27e03ceba490953cda8ab1291c0e13baf72f, eip155:8453, scheme exact):
  briefsnap        /api/summarize $1.00, /api/extract-actions $1.50,
                    /api/eli5 $1.00, /api/compare-docs $3.00
  vault-pro        /api/scaffold-project $0.05, /api/scaffold-agent $0.05
  sentry-forge     /api/dispute-pack $5.00
  tradingagents     /api/analyze-arbitrage $0.05, /api/analyze-ticker $0.05
  staci-tradingagents /api/analyze-ticker $5.00
The 2026-11-24 fleet-wide RETIRED label and the "deploy rolling out" ladder
notes are stale since the fleet was restored (2026-12-29).

Usage:
  python3 scripts/status-labels.py           # rewrite README + recipes + registry notes
  python3 scripts/status-labels.py --check   # exit 1 if stale text remains
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LIVE = "live 402 verified 2026-12-30"

LADDER_OLD = "rolling out (repriced per the owner-approved 2026-11-24 ladder; deploy rolling out — until it lands, your live 402 challenge shows the pre-ladder price and is authoritative)"
LADDER_NEW = f"(repriced per the owner-approved 2026-11-24 ladder; {LIVE}; your live 402 challenge is authoritative)"

LADDER_LIST_OLD = "(ladder, rolling out (repriced per the owner-approved 2026-11-24 ladder; deploy rolling out — until it lands, your live 402 challenge shows the pre-ladder price and is authoritative))"
LADDER_LIST_NEW = f"(ladder; repriced per the owner-approved 2026-11-24 ladder; {LIVE}; your live 402 challenge is authoritative)"

BANNER_OLD_A = "> **RETIRED 2026-11-24 (owner decision):** this service is scaled to zero (reversible). It is no longer purchase-eligible; this recipe is kept for the record, annotated — not deleted. Do not send payments to it."
BANNER_OLD_B = "> **RETIRED 2026-11-24 (owner decision):** this service is scaled to zero (reversible). It is no longer purchase-eligible; rows and recipes are kept for the record, annotated — not deleted. Do not send payments to it."

BANNER_BY_FILE = {
    "recipes/09-briefsnap.md": f"> **LIVE (re-probed 2026-12-30):** the earlier retired label (2026-11-24) was stale. The service answers x402 402 challenges again (fleet restored 2026-12-29): summarize $1.00, extract-actions $1.50, eli5 $1.00, compare-docs $3.00, canonical payTo. The live challenge is authoritative.",
    "recipes/12-vault-pro.md": f"> **LIVE (re-probed 2026-12-30):** the earlier retired label (2026-11-24) was stale. The service answers x402 402 challenges again (fleet restored 2026-12-29): /api/scaffold-project and /api/scaffold-agent $0.05, canonical payTo. The live challenge is authoritative.",
    "recipes/14-sentry-forge.md": f"> **LIVE (re-probed 2026-12-30):** the earlier retired label (2026-11-24) was stale. The service answers x402 402 challenges again (fleet restored 2026-12-29): /api/dispute-pack $5.00, canonical payTo. The live challenge is authoritative.",
    "recipes/16-tradingagents.md": f"> **LIVE (re-probed 2026-12-30):** the earlier retired label (2026-11-24) was stale. The service answers x402 402 challenges again (fleet restored 2026-12-29): /api/analyze-arbitrage and /api/analyze-ticker $0.05, canonical payTo. The live challenge is authoritative. Note: the arbitrage route serves a synthetic degraded demo payload; the ticker route returns an honest 503 rather than synthetic output when real analysis is unavailable.",
    "recipes/18-staci-tradingagents.md": f"> **LIVE (re-probed 2026-12-30):** the earlier retired label (2026-11-24) was stale. The service answers x402 402 challenges again (fleet restored 2026-12-29): /api/analyze-ticker $5.00, canonical payTo. The live challenge is authoritative.",
}

# (old, new) literal replacements, applied in order to every .md/.json file
PAIRS = [
    # --- README header count
    ("Copy-paste recipes for paying RAEN's 12 x402 services with USDC on Base mainnet from any agent (Python, Node, curl, MCP).",
     "Copy-paste recipes for paying RAEN's x402 services with USDC on Base mainnet from any agent (Python, Node, curl, MCP). The canonical priced kit is [machine-buyer-kit/kit.json](https://bshelby88.github.io/raen-agent-directory/buyer-kit/kit.json): 12 priced SKUs across 7 services ($0.001–$5.00), generated 2026-12-12 and re-probed live 2026-12-30. The live 402 challenge is always authoritative."),

    # --- README fleet table: retired rows -> live
    ("| [tradingagents](https://tradingagents-x402.fly.dev/.well-known/x402.json) | Synthetic degraded demo payload (currently in demo mode). **RETIRED 2026-11-24** — scale-to-zero (reversible); not purchase-eligible | ~~$0.05~~ RETIRED |",
     f"| [tradingagents](https://tradingagents-x402.fly.dev/.well-known/x402.json) | Multi-agent ticker consensus — arbitrage route serves a synthetic degraded demo payload; ticker route returns an honest 503 when real analysis is unavailable | **$0.05** ({LIVE}; was mislabelled RETIRED; the live challenge is authoritative) |"),
    ("| [briefsnap](https://briefsnap-x402.fly.dev/.well-known/x402.json) | Document summarization + action items. **RETIRED 2026-11-24** — scale-to-zero (reversible); not purchase-eligible | ~~$1.00-$3.00~~ RETIRED |",
     f"| [briefsnap](https://briefsnap-x402.fly.dev/.well-known/x402.json) | Document summarization, action-item extraction, ELI5, doc compare | **$1.00** summarize · $1.50 extract-actions · $1.00 eli5 · $3.00 compare-docs ({LIVE}; was mislabelled RETIRED; the live challenge is authoritative) |"),
    ("| [vault-pro](https://vault-pro-x402.fly.dev/.well-known/x402.json) | Obsidian project/agent scaffolding markdown. **RETIRED 2026-11-24** — scale-to-zero (reversible); not purchase-eligible | ~~$0.05~~ RETIRED |",
     f"| [vault-pro](https://vault-pro-x402.fly.dev/.well-known/x402.json) | Obsidian project/agent scaffolding markdown | **$0.05** scaffold-project · scaffold-agent ({LIVE}; was mislabelled RETIRED; the live challenge is authoritative) |"),
    ("| [sentry-forge](https://sentry-forge-x402.fly.dev/.well-known/x402.json) | One collection notice → 8 review-ready dispute docs. **RETIRED 2026-11-24** — scale-to-zero (reversible); not purchase-eligible (human-billed $5.00 held) | ~~$5.00~~ RETIRED |",
     f"| [sentry-forge](https://sentry-forge-x402.fly.dev/.well-known/x402.json) | One collection notice → 8 review-ready dispute docs | **$5.00** ({LIVE}; was mislabelled RETIRED; the live challenge is authoritative) |"),

    # --- ladder rolling-out notes (table + list)
    (LADDER_OLD, LADDER_NEW),
    (LADDER_LIST_OLD, LADDER_LIST_NEW),

    # --- tidy double parens produced when the ladder note sat inside "(ladder, rolling out (...))"
    ("(ladder, (repriced per the owner-approved 2026-11-24 ladder; live 402 verified 2026-12-30; your live 402 challenge is authoritative))",
     "(ladder; repriced per the owner-approved 2026-11-24 ladder; live 402 verified 2026-12-30; your live 402 challenge is authoritative)"),

    # --- README recipe list: retired -> live
    ("9. **[briefsnap — summarize any document](recipes/09-briefsnap.md)** — **RETIRED 2026-11-24** (scale-to-zero, reversible; was $1.00-$3.00).",
     f"9. **[briefsnap — summarize any document](recipes/09-briefsnap.md)** — **$1.00** summarize, $1.50 extract-actions, $1.00 eli5, $3.00 compare-docs ({LIVE}; was mislabelled RETIRED)."),
    ("12. **[vault-pro — Obsidian project scaffolding](recipes/12-vault-pro.md)** — **RETIRED 2026-11-24** (scale-to-zero, reversible; was $0.05).",
     f"12. **[vault-pro — Obsidian project scaffolding](recipes/12-vault-pro.md)** — **$0.05** ({LIVE}; was mislabelled RETIRED)."),
    ("14. **[sentry-forge — 8 dispute docs from one notice](recipes/14-sentry-forge.md)** — **RETIRED 2026-11-24** (scale-to-zero, reversible; human-billed $5.00 held).",
     f"14. **[sentry-forge — 8 dispute docs from one notice](recipes/14-sentry-forge.md)** — **$5.00** ({LIVE}; was mislabelled RETIRED)."),
    ("16. **[tradingagents — ticker consensus (demo)](recipes/16-tradingagents.md)** — **RETIRED 2026-11-24** (scale-to-zero, reversible; ladder would have been $0.005).",
     f"16. **[tradingagents — ticker consensus (demo)](recipes/16-tradingagents.md)** — **$0.05** ({LIVE}; was mislabelled RETIRED)."),
    ("18. **[staci-tradingagents — full pipeline run](recipes/18-staci-tradingagents.md)** — **RETIRED 2026-11-24** (scale-to-zero, reversible; was $5.00 human-billed).",
     f"18. **[staci-tradingagents — full pipeline run](recipes/18-staci-tradingagents.md)** — **$5.00** ({LIVE}; was mislabelled RETIRED)."),

    # --- per-recipe ladder notes
    ("owner-approved 2026-11-24 ladder price; repriced deploy rolling out — until it lands, your live 402 challenge shows the pre-ladder $0.50 and is authoritative.",
     f"owner-approved 2026-11-24 ladder price; {LIVE}; your live 402 challenge is authoritative."),
    ("owner-approved 2026-11-24 ladder price; repriced deploy rolling out — until it lands, your live 402 challenge shows the pre-ladder $0.02 and is authoritative.",
     f"owner-approved 2026-11-24 ladder price; {LIVE}; your live 402 challenge is authoritative."),
    ("owner-approved 2026-11-24 ladder price; repriced deploy rolling out — until it lands, your live 402 challenge shows the pre-ladder $0.03 and is authoritative.",
     f"owner-approved 2026-11-24 ladder price; {LIVE}; your live 402 challenge is authoritative."),
    ("owner-approved 2026-11-24 ladder price; repriced deploy rolling out — until it lands, your live 402 challenge shows the pre-ladder $0.05 and is authoritative.",
     f"owner-approved 2026-11-24 ladder price; {LIVE}; your live 402 challenge is authoritative."),
    ("\"price\": \"$0.005 (ladder, rolling out — was $0.05)\"", "\"price\": \"$0.005 (ladder, live 402 verified 2026-12-30; was $0.05)\""),
    ("The create-fee challenge ($0.005 under the 2026-11-24 ladder, rolling out; $0.05 on the pre-ladder wire)",
     "The create-fee challenge ($0.005 under the 2026-11-24 ladder, live 402 verified 2026-12-30; $0.05 on the pre-ladder wire)"),
    ("($0.005 under the ladder, rolling out)", "($0.005 under the ladder, live 402 verified 2026-12-30)"),

    # --- registry notes
    ("\"retired_2026_11_24\": \"RETIRED (owner decision 2026-11-24): scale-to-zero, reversible, not purchase-eligible. Human-billed $5.00 held. Do not send payments; recipe kept for the record.\"",
     f"\"was_retired_2026_11_24\": \"Was RETIRED (owner decision 2026-11-24): scale-to-zero, reversible. Re-probed 2026-12-30: live 402, $5.00, canonical payTo - fleet restored 2026-12-29. The live 402 challenge is authoritative.\""),
    ("\"retired_2026_11_24\": \"RETIRED (scale-to-zero, reversible) \\u2014 not purchase-eligible; entry kept for payTo-verification history.\"",
     f"\"was_retired_2026_11_24\": \"Was RETIRED (scale-to-zero, reversible); re-probed 2026-12-30: live 402, $5.00, canonical payTo - fleet restored 2026-12-29. Entry kept for payTo-verification history.\""),
    ("\"pricing_note_2026_11_24\": \"Owner-approved 2026-11-24 price ladder is rolling out (deploy in progress). The price_usd fields below remain the LIVE-verified pre-ladder challenge prices; ladder price per route: royal-ruby law-lookup $0.005, contract-eye $0.005, gateway tools/call $0.005, nanobanana $0.01 (kept), sentry-forge RETIRED (scale-to-zero, reversible \\u2014 not purchase-eligible). The live 402 challenge is authoritative at call time. payTo verification is unaffected by pricing.\"",
     f"\"pricing_note_2026_11_24\": \"Owner-approved 2026-11-24 price ladder is live (re-probed 2026-12-30). The price_usd fields below are pre-ladder snapshots; live ladder prices: royal-ruby law-lookup $0.005, contract-eye $0.005, gateway tools/call $0.001-$0.01, nanobanana $0.01 (kept), sentry-forge $5.00 (live again). The live 402 challenge is authoritative at call time. payTo verification is unaffected by pricing.\""),
]

STALE = [
    "RETIRED 2026-11-24",
    "deploy rolling out",
    "12 x402 services",
    "not purchase-eligible",
]


def fix_file(p: Path, text: str) -> str:
    rel = p.relative_to(ROOT).as_posix()
    for old, new in PAIRS:
        text = text.replace(old, new)
    if rel in BANNER_BY_FILE:
        text = text.replace(BANNER_OLD_A, BANNER_BY_FILE[rel]).replace(BANNER_OLD_B, BANNER_BY_FILE[rel])
    return text


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args(argv)

    files = [ROOT / "README.md"] + sorted((ROOT / "recipes").glob("*.md")) + sorted((ROOT / "registry").glob("*.json"))
    changed, remaining = [], []
    for p in files:
        text = p.read_text(encoding="utf-8")
        new = fix_file(p, text)
        if new != text:
            changed.append(p.relative_to(ROOT).as_posix())
            if not args.check:
                p.write_text(new, encoding="utf-8", newline="\n")
        for pat in STALE:
            if pat in new:
                remaining.append((p.relative_to(ROOT).as_posix(), pat))
    print(f"scanned {len(files)} files; {'would change' if args.check else 'changed'} {len(changed)}")
    if args.check:
        for name in changed[:20]:
            print(f"  WOULD CHANGE {name}")
        for name, pat in remaining[:40]:
            print(f"  STALE {name}: {pat}")
        return 1 if (changed or remaining) else 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
