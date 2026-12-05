#!/usr/bin/env python3
"""Price Watch - tool 68 (RAEN x402 cookbook).

Machine-buyer acquisition: the price an agent sees at DISCOVERY must equal the
price it is CHARGED later, and a price change must be visible, not silent. No
prior tool keeps a baseline: tools 18/61/57/58 re-read the live surface each run
and forget it. This tool snapshots the live MCP bridge price surface, stores it
as a baseline, and on later runs reports ADDED / REMOVED / REPRICED tools with
exact deltas, plus advertised-vs-live drift inside a single run.

READ-ONLY, stdlib-only. Probes tools/list (free) and tools/call with EMPTY
arguments and NO X-PAYMENT header, so no paid handler can execute. Never signs,
never pays, never moves funds, never changes a price (pricing is owner-gated:
this tool REPORTS, it never fixes).

Usage:
  python3 scripts/price-watch.py                      # compare to default baseline
  python3 scripts/price-watch.py --save               # write/refresh the baseline
  python3 scripts/price-watch.py --baseline my.json --out snap.json
  python3 scripts/price-watch.py --check              # CI: exit 1 on advertised!=live

Exit: 0 = consistent and diff-free (or diff only reported), 1 = price-surface
mismatch on --check, 2 = gateway unreachable / no tool decoded.
"""
import argparse
import base64
import json
import os
import re
import sys
import urllib.error
import urllib.request

CANON = "0x9b8a27e03ceba490953cda8ab1291c0e13baf72f"
EXACT_NETWORK = "eip155:8453"
DEFAULT_URL = "https://raen-mcp-gateway.fly.dev/mcp"
DEFAULT_BASELINE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                               "registry", "price-watch-baseline.json")
UA = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
    "Accept": "application/json, text/event-stream",
    "Content-Type": "application/json",
}


def rpc(url, method, params, rid=1, timeout=40):
    body = json.dumps({"jsonrpc": "2.0", "id": rid, "method": method, "params": params}).encode()
    req = urllib.request.Request(url, data=body, headers=UA, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status, dict(resp.headers), resp.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, dict(e.headers), e.read().decode("utf-8", "replace")
    except Exception as e:  # network/DNS failure is a finding, not a crash
        return 0, {}, "ERR " + repr(e)


def parse_mcp(body):
    if "data:" in body:
        body = "\n".join(l[5:].strip() for l in body.splitlines() if l.startswith("data:"))
    return json.loads(body)


def decode_challenge(headers, body):
    raw = None
    for k, v in headers.items():
        if k.lower() in ("payment-required", "x-payment-required"):
            raw = v
            break
    if raw:
        try:
            return json.loads(base64.b64decode(raw + "=" * (-len(raw) % 4)))
        except Exception:
            pass
    try:
        j = json.loads(body)
        if "accepts" in j:
            return j
    except Exception:
        pass
    return None


def price_from_text(text):
    m = re.search(r"\$\s*([0-9]+(?:\.[0-9]+)?)", text or "")
    return float(m.group(1)) if m else None


def snapshot(url):
    st, _, body = rpc(url, "tools/list", {})
    if st != 200:
        return None, ["tools/list HTTP %s - bridge is down or gated" % st]
    try:
        tools = parse_mcp(body).get("result", {}).get("tools", [])
    except Exception as e:
        return None, ["tools/list unparseable: %r" % e]
    findings, snap = [], {}
    for t in tools:
        name = t.get("name", "?")
        advertised = price_from_text(t.get("description", ""))
        st2, h2, b2 = rpc(url, "tools/call", {"name": name, "arguments": {}}, rid=2)
        row = {"advertised_usd": advertised}
        ch = decode_challenge(h2, b2)
        if st2 == 200:
            row["live"] = None
            findings.append("%s: FREE_BACKDOOR (tools/call returned 200 with no payment)" % name)
        elif st2 == 402 and ch:
            acc = (ch.get("accepts") or [{}])[0]
            try:
                atoms = int(acc.get("amount", "0"))
            except Exception:
                atoms = None
            row["amount_atoms"] = atoms
            row["live_usd"] = (atoms / 1e6) if atoms is not None else None
            row["payTo_ok"] = str(acc.get("payTo", "")).lower() == CANON
            row["network_ok"] = acc.get("network") == EXACT_NETWORK
            row["scheme"] = acc.get("scheme")
            row["resource_desc_usd"] = price_from_text((ch.get("resource") or {}).get("description", ""))
            if advertised is not None and row["live_usd"] is not None and abs(advertised - row["live_usd"]) > 1e-9:
                findings.append("%s: advertised $%.4f != live $%.4f" % (name, advertised, row["live_usd"]))
        else:
            row["live_usd"] = None
            findings.append("%s: expected 402 challenge, got HTTP %s" % (name, st2))
        snap[name] = row
    return snap, findings


def diff(base, cur):
    out = {"added": [], "removed": [], "repriced": [], "same": []}
    for name in sorted(set(cur) | set(base)):
        if name not in base:
            out["added"].append(name)
        elif name not in cur:
            out["removed"].append(name)
        elif base[name].get("amount_atoms") != cur[name].get("amount_atoms"):
            out["repriced"].append({
                "tool": name,
                "from_atoms": base[name].get("amount_atoms"),
                "to_atoms": cur[name].get("amount_atoms"),
                "from_usd": base[name].get("live_usd"),
                "to_usd": cur[name].get("live_usd"),
            })
        else:
            out["same"].append(name)
    return out


def main():
    ap = argparse.ArgumentParser(description="RAEN Price Watch - baseline diff of the live MCP price surface")
    ap.add_argument("--url", default=DEFAULT_URL)
    ap.add_argument("--baseline", default=DEFAULT_BASELINE)
    ap.add_argument("--save", action="store_true", help="write the current snapshot as the new baseline")
    ap.add_argument("--out", help="write the full snapshot JSON here")
    ap.add_argument("--check", action="store_true", help="exit 1 when advertised != live or a hard-envelope defect exists")
    args = ap.parse_args()

    cur, findings = snapshot(args.url)
    if cur is None:
        print(json.dumps({"status": "UNREACHABLE", "findings": findings}, indent=1))
        return 2

    base = {}
    if os.path.exists(args.baseline):
        try:
            base = json.load(open(args.baseline)).get("tools", {})
        except Exception:
            base = {}
    d = diff(base, cur)

    hard = [f for f in findings if "FREE_BACKDOOR" in f]
    for name, row in cur.items():
        if not row.get("payTo_ok", False) and row.get("live_usd") is not None:
            hard.append("%s: payTo is not canonical" % name)
        if not row.get("network_ok", True) and row.get("live_usd") is not None:
            hard.append("%s: network is not %s" % (name, EXACT_NETWORK))

    result = {
        "tool": "price-watch",
        "gateway_url": args.url,
        "baseline": args.baseline,
        "baseline_found": bool(base),
        "tools": len(cur),
        "diff": {k: d[k] for k in ("added", "removed", "repriced") if d[k]},
        "unchanged": len(d["same"]),
        "findings": findings,
        "hard_defects": hard,
        "status": "FAIL" if hard else ("MISMATCH" if findings else ("CHANGED" if any(d[k] for k in ("added", "removed", "repriced")) else "OK")),
    }
    print(json.dumps(result, indent=1))

    if args.out:
        with open(args.out, "w") as f:
            json.dump({"gateway_url": args.url, "tools": cur}, f, indent=1, sort_keys=True)
    if args.save:
        os.makedirs(os.path.dirname(os.path.abspath(args.baseline)), exist_ok=True)
        with open(args.baseline, "w") as f:
            json.dump({"gateway_url": args.url, "saved_utc": __import__("datetime").datetime.now(
                __import__("datetime").timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "tools": cur}, f, indent=1, sort_keys=True)

    if args.check and (hard or findings):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
