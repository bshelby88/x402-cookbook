#!/usr/bin/env python3
"""buyer-smoke.py - fleet-level, zero-spend end-to-end check of YOUR buyer client.

Recipes 23 (preflight), 42 (challenge conformance) and 44 (client bootstrap) each
grade ONE wall. This one runs the whole public buyer journey in a single command,
exactly as a new machine buyer's integration would: discovery -> every SKU in the
public buy table -> free tools -> clearing re-quote. It is the gate to run in your
CI before you spend your first USDC, and after any client change.

Every check is read-only: an unauthenticated GET, or an unpaid POST that only
elicits a 402 challenge. No wallet, no key, no X-PAYMENT, no payment is ever sent.

Usage:
  python3 scripts/buyer-smoke.py                # human-readable PASS/FAIL matrix
  python3 scripts/buyer-smoke.py --json         # machine-readable result
  python3 scripts/buyer-smoke.py --catalog URL  # a different agents.json

Exit code 0 = all checks passed, 1 = at least one FAIL.

Stdlib only (python3.8+).
"""
import argparse
import base64
import json
import sys
import time
import urllib.error
import urllib.request

DEFAULT_CATALOG = "https://bshelby88.github.io/raen-agent-directory/agents.json"
CLEARING = "https://settlement-collector.fly.dev"
UA = "raen-buyer-smoke/1.0 (+https://github.com/bshelby88/x402-cookbook)"
CANON_NETWORK = "eip155:8453"


def fetch(url, data=None, timeout=30):
    req = urllib.request.Request(url, data=data, headers={"User-Agent": UA})
    if data is not None:
        req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, dict(r.headers), r.read()
    except urllib.error.HTTPError as e:
        return e.code, dict(e.headers), e.read()
    except Exception as e:  # noqa: BLE001 - report, don't crash the run
        return None, {}, str(e).encode()


def decode_payment_required(headers):
    raw = None
    for k, v in headers.items():
        if k.lower() == "payment-required":
            raw = v
    if not raw:
        return None
    for decode in (
        lambda s: base64.b64decode(s),
        lambda s: base64.urlsafe_b64decode(s + "=" * (-len(s) % 4)),
    ):
        try:
            return json.loads(decode(raw))
        except Exception:  # noqa: BLE001
            continue
    return None


def probe_sku(endpoint, route, table_price):
    url = endpoint.rstrip("/") + route
    code, headers, _body = fetch(url, data=b"{}")
    checks = [("http_402", code == 402, f"http={code}")]
    challenge = decode_payment_required(headers)
    checks.append(("payment_required_header", challenge is not None,
                   "header present" if challenge else "missing"))
    if challenge:
        accepts = challenge.get("accepts") or []
        acc = accepts[0] if accepts else {}
        try:
            live = int(str(acc.get("amount"))) / 1e6
        except (TypeError, ValueError):
            live = None
        checks.append(("scheme_exact", acc.get("scheme") == "exact", f"scheme={acc.get('scheme')}"))
        checks.append(("network_base", acc.get("network") == CANON_NETWORK, f"network={acc.get('network')}"))
        checks.append(("payTo_present", bool(acc.get("payTo")), f"payTo={acc.get('payTo')}"))
        checks.append(("price_matches_catalog",
                       live is not None and table_price is not None and abs(live - table_price) < 1e-9,
                       f"live={live} catalog={table_price}"))
    return url, checks


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--catalog", default=DEFAULT_CATALOG)
    ap.add_argument("--json", action="store_true", dest="as_json")
    ap.add_argument("--timeout", type=int, default=30)
    args = ap.parse_args()

    code, _h, body = fetch(args.catalog, timeout=args.timeout)
    if code != 200:
        print(f"FAIL discovery: {args.catalog} -> {code}")
        return 1
    cat = json.loads(body)
    result = {"catalog": args.catalog,
              "checked_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
              "skus": [], "free_tools": [], "clearing": None, "ok": True}

    for svc in cat.get("services", []):
        for sku in svc.get("skus", []):
            url, checks = probe_sku(svc["endpoint"], sku["route"], sku.get("price_usd"))
            ok = all(c[1] for c in checks)
            result["skus"].append({"service": svc["name"], "sku": sku["name"], "url": url, "ok": ok,
                                   "checks": [{"name": n, "ok": o, "detail": d} for n, o, d in checks]})
            result["ok"] = result["ok"] and ok
            if not args.as_json:
                print(f"[{'PASS' if ok else 'FAIL'}] {svc['name']}/{sku['name']} {url}")
                for n, o, d in checks:
                    if not o:
                        print(f"    - {n}: {d}")
            time.sleep(0.5)

    for name, url in (cat.get("free_tools") or {}).items():
        c, _h, _b = fetch(url, timeout=args.timeout)
        ok = c == 200
        result["free_tools"].append({"name": name, "url": url, "http": c, "ok": ok})
        result["ok"] = result["ok"] and ok
        if not args.as_json:
            print(f"[{'PASS' if ok else 'FAIL'}] free tool {name} -> {c}")

    # Zero-spend clearing re-quote for the cheapest flagship SKU.
    intent = {"buyer": "0x0000000000000000000000000000000000000001",
              "service": "royal-ruby", "sku": "law-lookup"}
    c, _h, b = fetch(CLEARING + "/clearing/intent", data=json.dumps(intent).encode(), timeout=args.timeout)
    try:
        q = json.loads(b) if c == 200 else {}
    except ValueError:
        q = {}
    quote = q.get("step_2_quote") or {}
    ok = c == 200 and bool(q.get("clearing_id")) and quote.get("http_status") == 402
    result["clearing"] = {"http": c, "clearing_id": q.get("clearing_id"),
                          "quote_usd": quote.get("amount_usd"), "payTo": quote.get("payTo"), "ok": ok}
    result["ok"] = result["ok"] and ok
    if not args.as_json:
        print(f"[{'PASS' if ok else 'FAIL'}] clearing re-quote {q.get('clearing_id')} ${quote.get('amount_usd')}")

    if args.as_json:
        print(json.dumps(result, indent=1))
    else:
        total = sum(len(s["checks"]) for s in result["skus"]) + len(result["free_tools"]) + 1
        passed = (sum(sum(1 for c in s["checks"] if c["ok"]) for s in result["skus"])
                  + sum(1 for f in result["free_tools"] if f["ok"])
                  + (1 if (result["clearing"] or {}).get("ok") else 0))
        print(f"\n{passed}/{total} checks passed -> {'ALL PASS' if result['ok'] else 'FAILURES PRESENT'}")
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
