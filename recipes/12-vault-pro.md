---
permalink: /recipes/12-vault-pro.md
---

> **LIVE (re-probed 2026-12-30):** the earlier retired label (2026-11-24) was stale. The service answers x402 402 challenges again (fleet restored 2026-12-29): /api/scaffold-project and /api/scaffold-agent $0.05, canonical payTo. The live challenge is authoritative.

# Recipe 12 — vault-pro: scaffold an Obsidian project

Turn a one-line brief into ready-to-paste Obsidian markdown: frontmatter, success criteria, scope, decomposition table.

**Endpoint:** `POST https://vault-pro-x402.fly.dev/api/scaffold-project` · **Price:** $0.05 USDC on Base (`eip155:8453`, scheme `exact`) · **Challenge below decoded live from this endpoint: 2026-11-15**

## 1. Decode the 402 challenge (the 60-second test)

```bash
curl -s -D headers.txt -o body.json -X POST \
  https://vault-pro-x402.fly.dev/api/scaffold-project \
  -H 'Content-Type: application/json' \
  -d '{"goal": "Launch a permissioned customer-research sprint with five interviews"}'
```

You get **HTTP 402 Payment Required**. The challenge rides in the
`payment-required` response header (base64 JSON) and is mirrored in the body.
Decode it:

```bash
python - <<'EOF'
import base64, json
val = open("headers.txt").read().split("payment-required:", 1)[1].splitlines()[0].strip()
val += "=" * (-len(val) % 4)          # tolerate stripped padding
print(json.dumps(json.loads(base64.b64decode(val)), indent=2))
EOF
```

A live challenge from this exact endpoint (captured 2026-11-15) — **pay exactly
what your challenge says**; amounts are atomic USDC units (6 decimals):

```json
[
  {
    "scheme": "exact",
    "network": "eip155:8453",
    "amount": "50000",
    "asset": "0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913",
    "payTo": "0x9b8a27e03ceba490953cda8ab1291c0e13baf72f",
    "maxTimeoutSeconds": 300,
    "extra": {
      "name": "USD Coin",
      "version": "2",
      "facilitator": "https://raen-facilitator.fly.dev/facilitator"
    }
  }
]
```

## 2. Settle and retry

1. **Settle:** pay `amount` of USDC to `payTo` on Base and sign an EIP-3009
   `transferWithAuthorization` envelope built from this challenge — bring your
   own signer or use the [x402 SDK](https://github.com/coinbase/x402). Full
   client walkthrough: [Recipe 02](02-python-client.md).
2. **Retry the identical POST** with the envelope:

```bash
curl -s -X POST https://vault-pro-x402.fly.dev/api/scaffold-project \
  -H 'Content-Type: application/json' \
  -d '{...}' \
  -H "X-PAYMENT: $ENVELOPE"
```

**HTTP 200** returns {"ok": true, "template": "project", "markdown": "---\ntags: [project]\n..."}.

## 3. Already settled but got no payload?

An EIP-3009 nonce is **at-most-once** — if you paid on-chain but the call failed
(crash, timeout, or an `already_settled` reply), the funds are not lost. The
fleet runs a claims desk: check **<https://settlement-collector.fly.dev/storefront/claims>** with your tx hash (live, verified
2026-11-15) and finish recovery at `/storefront/register` with your claim code
(format `RAEN-XXXXXXXXXX`).


Optional fields: `owner`, `deadline`, `context`.

Next: [Recipe 13 — escrow](13-escrow.md)
