#!/usr/bin/env python3
"""agents-truth.py - tool 69 (RAEN x402 cookbook). Machine buy-table truth auditor.

agents.json is the machine-readable BUY TABLE autonomous agents actually parse,
but it is maintained by separate commits from the live services, so it drifts:
a listed price can be stale, a "live" row can be dead, a retired row can still
serve a paid 402, and an excluded surface can quietly start charging. A buyer
that trusts the table pays the wrong amount or calls a dead route - and never
comes back.

This tool audits the table against LIVE evidence, for every listed SKU:

  * fetch the live agents.json (or a local copy)
  * probe each SKU route (POST, then GET on 404/405) with EMPTY arguments and
    NO X-PAYMENT header, and decode the 402 challenge
  * compare listed price_usd vs accepts[0].amount / 1e6
  * check accepts[0].payTo (case-insensitive) against the canonical payee, the
    top-level payTo, scheme=exact and network=eip155:8453
  * flag a service marked live whose /health is not 200, and a service marked
    retired whose paid route still issues a challenge
  * flag a table whose verified_at is older than --max-age-days

READ-ONLY and stdlib-only. It never signs, never builds an X-PAYMENT header,
never spends, never mutates a service, never deploys. Pricing is owner-gated:
this tool REPORTS drift, it never fixes it.

Usage:
  python3 scripts/agents-truth.py
  python3 scripts/agents-truth.py --check          # CI: exit 1 on any drift
  python3 scripts/agents-truth.py --agents-json registry/agents-2026-12-06.json --out report.json

Exit codes: 0 = clean (or drift only reported), 1 = drift found with --check,
2 = agents.json could not be fetched/parsed.
"""
import argparse
import base64
import json
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone

CANON = "0x9b8a27e03ceba490953cda8ab1291c0e13baf72f"
NETWORK = "eip155:8453"
SCHEME = "exact"
DEFAULT_AGENTS = "https://bshelby88.github.io/raen-agent-directory/agents.json"
UA = {
    "User-Agent": "Mozilla/5.0 (compatible; RAEN-agents-truth/1.0; +https://github.com/bshelby88/x402-cookbook)",
    "Accept": "application/json",
    "Content-Type": "application/json",
}


def http(url, method="GET", body=None, timeout=25):
    data = body.encode() if body is not None else None
    req = urllib.request.Request(url, data=data, headers=UA, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, dict(r.headers), r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, dict(e.headers), e.read().decode("utf-8", "replace")
    except Exception as e:  # DNS/network failure is a finding, not a crash
        return 0, {}, "ERR " + repr(e)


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
        if isinstance(j, dict) and "accepts" in j:
            return j
    except Exception:
        pass
    return None


def probe_sku(base, route):
    """Return (finding_dict, accepted_route). Tries POST, then GET on 404/405."""
    attempts = []
    for method in ("POST", "GET"):
        st, hdrs, body = http(base.rstrip("/") + route, method=method,
                              body="{}" if method == "POST" else None)
        attempts.append((method, st))
        if st == 402:
            ch = decode_challenge(hdrs, body)
            acc = ((ch or {}).get("accepts") or [{}])[0]
            atoms = None
            raw = acc.get("amount", acc.get("maxAmountRequired"))
            try:
                atoms = int(raw) if raw is not None else None
            except Exception:
                atoms = None
            return {
                "route": route,
                "method": method,
                "status": 402,
                "amount_atoms": atoms,
                "live_usd": (atoms / 1e6) if atoms is not None else None,
                "payTo": acc.get("payTo"),
                "network": acc.get("network"),
                "scheme": acc.get("scheme"),
                "decoded": ch is not None,
            }, True
        if st not in (404, 405):
            break
    return {"route": route, "method": attempts[-1][0], "status": attempts[-1][1],
            "attempts": attempts}, False


def audit(table, max_age_days):
    findings = []
    rows = []

    top_payto = str(table.get("payTo", "")).lower()
    if top_payto and top_payto != CANON:
        findings.append("TOP_LEVEL_PAYTO: %s != canonical" % table.get("payTo"))

    va = table.get("verified_at")
    if va:
        try:
            age = (datetime.now(timezone.utc) - datetime.fromisoformat(va.replace("Z", "+00:00"))).days
            if age > max_age_days:
                findings.append("STALE_TABLE: verified_at %s is %d days old (max %d)" % (va, age, max_age_days))
        except Exception:
            findings.append("UNPARSEABLE_VERIFIED_AT: %r" % va)

    for svc in table.get("services") or []:
        name = svc.get("name", "?")
        base = svc.get("endpoint") or ""
        status = svc.get("status", "?")
        health = None
        if base:
            st, _, _ = http(base.rstrip("/") + "/health")
            health = st
        if status == "live" and health is not None and health != 200:
            findings.append("%s: STATUS_LIVE_BUT_HEALTH_%s" % (name, health))
        for sku in svc.get("skus") or []:
            route = sku.get("route")
            listed = sku.get("price_usd")
            if not base or not route:
                continue
            res, is_402 = probe_sku(base, route)
            row = {"service": name, "listed_usd": listed, "service_status": status,
                   "health": health, **res}
            rows.append(row)
            if not is_402:
                if status == "live":
                    findings.append("%s%s: LISTED_LIVE_BUT_NO_402 (status %s)"
                                    % (name, route, res.get("status")))
                continue
            if status == "retired" or str(status).startswith("retired"):
                findings.append("%s%s: RETIRED_BUT_SERVING_402 ($%s)"
                                % (name, route, res.get("live_usd")))
            if not res.get("decoded"):
                findings.append("%s%s: 402_WITHOUT_DECODABLE_CHALLENGE" % (name, route))
            if res.get("network") != NETWORK:
                findings.append("%s%s: NETWORK %r != %s" % (name, route, res.get("network"), NETWORK))
            if res.get("scheme") != SCHEME:
                findings.append("%s%s: SCHEME %r != %s" % (name, route, res.get("scheme"), SCHEME))
            live_payto = str(res.get("payTo") or "").lower()
            if live_payto != CANON:
                findings.append("%s%s: PAYTO %r != canonical" % (name, route, res.get("payTo")))
            elif top_payto and top_payto != live_payto:
                findings.append("%s%s: table payTo != live payTo" % (name, route))
            if listed is not None and res.get("live_usd") is not None:
                if abs(float(listed) - res["live_usd"]) > 1e-9:
                    findings.append("%s%s: LISTED $%.4f != LIVE $%.4f"
                                    % (name, route, float(listed), res["live_usd"]))
    return findings, rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--agents-json", default=DEFAULT_AGENTS,
                    help="URL or local path to agents.json (default: live directory)")
    ap.add_argument("--max-age-days", type=int, default=7)
    ap.add_argument("--out", help="write the full report JSON here")
    ap.add_argument("--check", action="store_true", help="exit 1 if any finding")
    args = ap.parse_args()

    src = args.agents_json
    if src.startswith("http"):
        st, _, body = http(src)
        if st != 200:
            print("FETCH_FAILED %s HTTP %s" % (src, st))
            return 2
    else:
        try:
            body = open(src, encoding="utf-8").read()
        except OSError as e:
            print("READ_FAILED %s %r" % (src, e))
            return 2
    try:
        table = json.loads(body)
    except Exception as e:
        print("PARSE_FAILED %r" % e)
        return 2

    findings, rows = audit(table, args.max_age_days)
    report = {"source": src, "generated_at": datetime.now(timezone.utc).isoformat(),
              "findings": findings, "skus": rows}

    print("agents-truth: %d SKU probe(s), %d finding(s)" % (len(rows), len(findings)))
    for r in rows:
        print("  %-14s %-22s listed=%-6s live=%-6s %s"
              % (r["service"], r["route"], r["listed_usd"], r.get("live_usd"),
                 "402" if r.get("status") == 402 else "status=%s" % r.get("status")))
    for f in findings:
        print("  FINDING " + f)
    if args.out:
        with open(args.out, "w", encoding="utf-8") as fh:
            json.dump(report, fh, indent=1)
        print("report -> " + args.out)
    return 1 if (args.check and findings) else 0


if __name__ == "__main__":
    sys.exit(main())
