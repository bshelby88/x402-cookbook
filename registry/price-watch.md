# Price Watch (tool 68) — buyer card

**What it is:** a baseline-and-diff watch over the live MCP price surface. It answers "did a price I depend on change, and is the advertised price the charged price?"

**Why a machine buyer cares:** an autonomous agent budgets from a catalog it read earlier. If a wall is silently repriced, the agent over- or under-spends with no signal. A stored baseline turns a silent change into a named, dated event.

**What it never does:** sign, attach `X-PAYMENT`, pay, move funds, change a price, or deploy. Probes are unpaid `tools/list` + `tools/call {}`.

**Run:**

```bash
python3 scripts/price-watch.py --save       # first run: record the baseline
python3 scripts/price-watch.py            # later: what changed?
python3 scripts/price-watch.py --check    # CI gate: advertised must equal live
```

**Snapshot 2026-12-05:** gateway, 5 tools, all `exact` / Base / canonical payTo, advertised == live == resource description. `registry/price-watch.json`.
