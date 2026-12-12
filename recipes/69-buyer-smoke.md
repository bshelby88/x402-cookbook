---
permalink: /recipes/69-buyer-smoke.md
---

# Recipe 69 — Buyer smoke test: the whole public buyer journey in one zero-spend command

**Innovation 2026-12-12 (Tiffany, machine-buyer acquisition).** Recipes 23 (preflight),
42 (challenge conformance) and 44 (client bootstrap) each grade **one wall**. A new
machine buyer's integration, though, talks to the whole public catalog: it discovers
via `agents.json`, probes every SKU, follows the free-tool links, and asks the clearing
API for a live re-quote. This recipe ships the fleet-level gate for exactly that loop.

The script: [`scripts/buyer-smoke.py`](../scripts/buyer-smoke.py) (Python 3 stdlib only;
no dependencies, no signing, no `X-PAYMENT`, no money movement).

## Why this exists

Integration failures, not price objections, are what kill a machine buyer before its
first USDC: a catalog SKU that no longer serves a 402, a challenge whose `amount` drifted
from the published price, a dead "try before you buy" link, a clearing quote that errors.
Each is cheap to detect and expensive to discover after wiring a client. One command,
run in CI, turns them into a red build instead of a support ticket.

It validates the **buyer's path through the public surfaces**:

1. `agents.json` parses and lists services.
2. For every listed SKU: unpaid POST returns `402` with a decodable `payment-required`
   header carrying `scheme=exact`, `network=eip155:8453`, a `payTo`, and an `amount`
   that matches the catalog's `price_usd`.
3. Every link in `free_tools` answers `200`.
4. `POST /clearing/intent` returns a `clearing_id` plus a live 402 quote.

## Run it (costs nothing — it never settles)

```bash
python3 scripts/buyer-smoke.py            # PASS/FAIL matrix
python3 scripts/buyer-smoke.py --json     # machine-readable for CI
```

Exit code `0` = all checks passed, `1` = at least one FAIL. Use `--catalog URL` to point
it at a different buy table.

Live output 2026-12-12 18:4xZ:

```
[PASS] royal-ruby/law-lookup https://royal-ruby-x402.fly.dev/api/law-lookup
[PASS] royal-ruby/ping https://royal-ruby-x402.fly.dev/api/ping
[PASS] contract-eye/analyze-contract https://contract-eye-x402.fly.dev/api/analyze-contract
[PASS] nanobanana/generate-image https://nanobanana-x402.fly.dev/api/generate-image
[PASS] dispute-forge/dispute-pack https://dispute-forge-x402.fly.dev/api/dispute-pack
[PASS] briefsnap/summarize https://briefsnap-x402.fly.dev/api/summarize
[PASS] sentry-forge/dispute-pack https://sentry-forge-x402.fly.dev/api/dispute-pack
[PASS] free tool playground -> 200
[PASS] free tool decoder -> 200
[PASS] free tool cookbook -> 200
[PASS] free tool law_pages -> 200
[PASS] free tool llms_txt -> 200
[PASS] free tool first_call_free -> 200
[PASS] free tool udap_explorer -> 200
[PASS] clearing re-quote clr_mxkrsti3_z87q7d $0.005

50/50 checks passed -> ALL PASS
```

## What it does NOT do

No signing, no `X-PAYMENT`, no funds, no deploy, no external comms. It never asserts a
payTo is *canonical* (that is recipe 23/33's job, with the full-42-char compare) — it
asserts that the catalog, the live challenge and the clearing quote agree with each
other, so drift between the surfaces a buyer reads is caught in one pass.

## CI snippet

```yaml
- run: python3 scripts/buyer-smoke.py --json > buyer-smoke.json
```
