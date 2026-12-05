# 68 — Price Watch: the baseline diff for machine-buyer price truth

**Question it answers:** *The price I saw at discovery last week is not the price I am quoted today. What changed, when, and did anyone announce it?*

Tools 18/57/58/61 re-read the live price surface on every run and then forget it. None keeps a **baseline**, so a silent reprice between two runs is invisible: a buyer that budgeted from an old catalog pays a different number, and a seller cannot prove whether a price change was intentional. This tool keeps the snapshot and diffs it.

## Run it

```bash
python3 scripts/price-watch.py                                   # compare to registry/price-watch-baseline.json
python3 scripts/price-watch.py --save                            # write/refresh the baseline
python3 scripts/price-watch.py --baseline my.json --out snap.json
python3 scripts/price-watch.py --check                           # CI: exit 1 on advertised != live
```

Stdlib only. No dependencies, no wallet, no signing, no `X-PAYMENT`, no funds moved, no price changed, no deploy.

## What it reads (all public, all unpaid)

| Source | Facts used |
|---|---|
| `POST https://raen-mcp-gateway.fly.dev/mcp` `tools/list` (JSON-RPC 2.0 envelope) | tool names + the `$X USDC` each tool advertises in its description |
| `POST /mcp` `tools/call` with `{}` arguments and **no** `X-PAYMENT` | live 402 `accepts[0]`: `amount` (atomic), `payTo`, `scheme`, `network`, and `resource.description` |
| the stored baseline JSON | the previous `amount_atoms` per tool |

The JSON-RPC envelope matters: a bare `{method, params}` body is answered by the payment gate with a generic `$0.005` challenge before validation, which makes every tool look repriced.

## Output

```json
{
 "status": "OK | CHANGED | MISMATCH | FAIL",
 "tools": 5,
 "diff": {"added": [], "removed": [],
          "repriced": [{"tool": "raen_ticker_analysis",
                        "from_atoms": 5000, "to_atoms": 1000,
                        "from_usd": 0.005, "to_usd": 0.001}]},
 "findings": ["raen_ticker_analysis: advertised $0.0050 != live $0.0010"],
 "hard_defects": []
}
```

| Status | Meaning | `--check` |
|---|---|---|
| `OK` | baseline matches, advertised == live == resource description | 0 |
| `CHANGED` | a tool was added, removed or repriced since the baseline | 0 (report) |
| `MISMATCH` | advertised price in `tools/list` != live 402 amount, or no challenge | **1** |
| `FAIL` | free backdoor, non-canonical payTo, or wrong network | **1** |
| `UNREACHABLE` | `tools/list` is not 200 | 2 |

Pricing is owner-gated: this tool **reports** a reprice, it never changes one.

## Live result — 2026-12-05 08:1x CT

The gateway's live image had been serving an older `tools.js` than `origin/main` (the image was tagged with the newer commit, but the running file md5 matched the previous commit's blob), so `tools/list` advertised `$0.005` for `raen_ticker_analysis` and `$0.10` for `raen_dispute_letter` while the live 402 charged `$0.001` and `$0.01`. A clean redeploy from `origin/main` fixed it; this snapshot is the post-fix baseline: five tools, all `exact` / `eip155:8453` / canonical payTo, advertised == live == resource description. Snapshot: `registry/price-watch.json`; buyer card: `registry/price-watch.md`.

## Boundaries

Read-only. Never signs, never sends `X-PAYMENT`, never moves funds, never changes a price, never deploys. A price mismatch is a finding for the owner, not an action.
