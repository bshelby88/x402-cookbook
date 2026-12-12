# RAEN x402 Integration Guide

Generated from **live unpaid 402 challenges** on 2026-12-12 21:32 UTC by `generate_buyer_guide.py`.
If this file and a manifest disagree, the live challenge below wins.

## How x402 works (60 seconds)

1. Call an endpoint with no payment. You get `HTTP 402 Payment Required` and an `accepts` array
   (scheme `exact`, network `eip155:8453` = Base, asset USDC, `payTo`, amount in USDC micro-units).
2. Sign an EIP-3009 `TransferWithAuthorization` for exactly that amount to `payTo`
   (your x402 client does this; no account, no API key, no subscription).
3. Repeat the request with header `X-PAYMENT: <base64 payload>` (v2 clients also accept `payment-signature`).
4. The server verifies with ecrecover, settles USDC on Base, runs the handler and returns the result.

Canonical treasury for every RAEN service in this guide:
`0x9b8a27e03ceba490953cda8ab1291c0e13baf72f` (Base USDC `0x833589fcd6edb6e08f4c7c32d4f71b54bda02913`).
Any other payTo is a defect - report it before paying.

### Quickstart

```bash
# 1. see the live challenge
curl -s -X POST https://raen-mcp-gateway.fly.dev/mcp -H 'content-type: application/json' -d '{}' | head -c 800

# 2. pay with an x402 client (JS)
npm i @x402/fetch
```
```js
import { wrapFetchWithPayment } from "@x402/fetch";
const payFetch = wrapFetchWithPayment(fetch, walletClient); // walletClient signs EIP-3009
const res = await payFetch("https://raen-mcp-gateway.fly.dev/mcp", {
  method: "POST", headers: { "content-type": "application/json" },
  body: JSON.stringify({ jsonrpc: "2.0", id: 1, method: "tools/call", params: { name: "raen_law_lookup", arguments: { query: "FCRA 609" } } })
});
```

### Paid but got no result? Do not pay twice

```bash
curl -s "https://settlement-collector.fly.dev/storefront/claims?tx=<your-tx-hash>"
# or ?payer=<your-wallet>  then POST /storefront/register {tx_or_intent, email|callback_url}
```

## Live paid surfaces

| Service | Route | Price | payTo | 402 body | 402 instructions |
|---|---|---|---|---|---|
| briefsnap-x402.fly.dev | `POST api/compare-docs` | $3 | `0x9b8a27e03CEbA490953cDa8AB1291c0E13bAf72f` | accepts | yes |
| briefsnap-x402.fly.dev | `POST api/eli5` | $1 | `0x9b8a27e03CEbA490953cDa8AB1291c0E13bAf72f` | accepts | yes |
| briefsnap-x402.fly.dev | `POST api/extract-actions` | $1.5 | `0x9b8a27e03CEbA490953cDa8AB1291c0E13bAf72f` | accepts | yes |
| briefsnap-x402.fly.dev | `POST api/summarize` | $1 | `0x9b8a27e03CEbA490953cDa8AB1291c0E13bAf72f` | accepts | yes |
| contract-eye-x402.fly.dev | `POST api/analyze` | $0.005 | `0x9b8a27e03CEbA490953cDa8AB1291c0E13bAf72f` | accepts | yes |
| contract-eye-x402.fly.dev | `POST api/analyze-contract` | $0.005 | `0x9b8a27e03CEbA490953cDa8AB1291c0E13bAf72f` | accepts | yes |
| contract-eye-x402.fly.dev | `POST api/ping` | $0.001 | `0x9b8a27e03CEbA490953cDa8AB1291c0E13bAf72f` | accepts | yes |
| contract-eye-x402.fly.dev | `GET api/ping` | $0.001 | `0x9b8a27e03CEbA490953cDa8AB1291c0E13bAf72f` | accepts | yes |
| contract-eye-x402.fly.dev | `POST contract/analyze` | $0.005 | `0x9b8a27e03CEbA490953cDa8AB1291c0E13bAf72f` | accepts | yes |
| dispatch-x402.fly.dev | `POST ` | $0.01 | `0x9b8a27e03CEbA490953cDa8AB1291c0E13bAf72f` | accepts | yes |
| dispute-forge-x402.fly.dev | `POST api/dispute-pack` | $0.01 | `0x9b8a27e03CEbA490953cDa8AB1291c0E13bAf72f` | accepts | yes |
| escrow-x402.fly.dev | `POST api/escrow/create` | $0.005 | `0x9B8a27e03CEbA490953cDa8AB1291c0E13bAf72f` | accepts | yes |
| lingua-x402.fly.dev | `POST api/batch-translate` | $3 | `0x9b8a27e03ceba490953cda8ab1291c0e13baf72f` | accepts | yes |
| lingua-x402.fly.dev | `POST api/localize` | $2 | `0x9b8a27e03ceba490953cda8ab1291c0e13baf72f` | accepts | yes |
| lingua-x402.fly.dev | `POST api/translate` | $1 | `0x9b8a27e03ceba490953cda8ab1291c0e13baf72f` | accepts | yes |
| nanobanana-x402.fly.dev | `POST api/edit-image` | $0.01 | `0x9b8a27e03ceba490953cda8ab1291c0e13baf72f` | accepts | yes |
| nanobanana-x402.fly.dev | `POST api/generate-image` | $0.01 | `0x9b8a27e03ceba490953cda8ab1291c0e13baf72f` | accepts | yes |
| nft-alpha-x402.fly.dev | `POST api/collection-intel` | $0.005 | `0x9b8a27e03ceba490953cda8ab1291c0e13baf72f` | accepts | yes |
| nft-alpha-x402.fly.dev | `POST api/nft-signal` | $0.005 | `0x9b8a27e03ceba490953cda8ab1291c0e13baf72f` | accepts | yes |
| nimbus-agent.fly.dev | `POST api/floor-alert` | $0.01 | `0x9B8a27e03ceba490953cda8ab1291c0e13baf72f` | accepts | yes |
| nimbus-agent.fly.dev | `GET api/floor-digest.json` | $0.01 | `0x9B8a27e03ceba490953cda8ab1291c0e13baf72f` | accepts | yes |
| nimbus-agent.fly.dev | `POST api/nft/floor` | $0.01 | `0x9B8a27e03ceba490953cda8ab1291c0e13baf72f` | accepts | yes |
| nimbus-agent.fly.dev | `POST api/nft/trending` | $0.01 | `0x9B8a27e03ceba490953cda8ab1291c0e13baf72f` | accepts | yes |
| nimbus-agent.fly.dev | `POST api/token/price` | $0.01 | `0x9B8a27e03ceba490953cda8ab1291c0e13baf72f` | accepts | yes |
| opensea-swap-x402.fly.dev | `POST api/swap-quote` | $0.002 | `0x9b8a27e03ceba490953cda8ab1291c0e13baf72f` | accepts | yes |
| power-pack-x402.fly.dev | `POST api/score-email` | $0.01 | `0x9b8a27e03ceba490953cda8ab1291c0e13baf72f` | accepts | yes |
| rae-fleet-router.fly.dev | `POST api/bundle/compliance-kit` | $0.35 | `0x9B8a27e03ceba490953cda8ab1291c0e13baf72f` | accepts | yes |
| rae-fleet-router.fly.dev | `POST api/bundle/full-fleet-sampler` | $0.03 | `0x9B8a27e03ceba490953cda8ab1291c0e13baf72f` | accepts | yes |
| rae-fleet-router.fly.dev | `POST api/bundle/full-stack` | $0.04 | `0x9B8a27e03ceba490953cda8ab1291c0e13baf72f` | accepts | yes |
| rae-fleet-router.fly.dev | `POST api/bundle/market-intel-trio` | $0.02 | `0x9B8a27e03ceba490953cda8ab1291c0e13baf72f` | accepts | yes |
| rae-fleet-router.fly.dev | `POST api/bundle/market-starter` | $0.01 | `0x9B8a27e03ceba490953cda8ab1291c0e13baf72f` | accepts | yes |
| rae-fleet-router.fly.dev | `POST api/fleet-bundle` | $0.03 | `0x9B8a27e03ceba490953cda8ab1291c0e13baf72f` | accepts | yes |
| rae-fleet-router.fly.dev | `POST api/tip` | $0.01 | `0x9B8a27e03ceba490953cda8ab1291c0e13baf72f` | accepts | yes |
| raen-mcp-gateway.fly.dev | `POST ` | $0.005 | `0x9b8a27e03CEbA490953cDa8AB1291c0E13bAf72f` | accepts | yes |
| royal-ruby-x402.fly.dev | `GET api/address-check` | $0.001 | `0x9b8a27e03ceba490953cda8ab1291c0e13baf72f` | accepts | yes |
| royal-ruby-x402.fly.dev | `POST api/law-lookup` | $0.005 | `0x9b8a27e03ceba490953cda8ab1291c0e13baf72f` | accepts | yes |
| royal-ruby-x402.fly.dev | `GET api/ping` | $0.001 | `0x9b8a27e03ceba490953cda8ab1291c0e13baf72f` | accepts | yes |
| royal-ruby-x402.fly.dev | `GET api/site-audit` | $0.005 | `0x9b8a27e03ceba490953cda8ab1291c0e13baf72f` | accepts | yes |
| royal-ruby-x402.fly.dev | `GET api/x402-audit` | $0.005 | `0x9b8a27e03ceba490953cda8ab1291c0e13baf72f` | accepts | yes |
| sentry-forge-x402.fly.dev | `POST api/dispute-pack` | $5 | `0x9b8a27e03ceba490953cda8ab1291c0e13baf72f` | accepts | yes |
| sentry-forge-x402.fly.dev | `GET api/dispute-pack` | $5 | `0x9b8a27e03ceba490953cda8ab1291c0e13baf72f` | accepts | yes |
| shipgate402.fly.dev | `GET v1/ping` | $0.001 | `0x9b8a27e03ceba490953cda8ab1291c0e13baf72f` | accepts | yes |
| shipgate402.fly.dev | `POST v1/ship-check` | $0.005 | `0x9b8a27e03ceba490953cda8ab1291c0e13baf72f` | accepts | yes |
| shipgate402.fly.dev | `POST v1/ship-check/batch` | $0.002 | `0x9b8a27e03ceba490953cda8ab1291c0e13baf72f` | accepts | yes |
| staci-tradingagents.fly.dev | `POST api/analyze-ticker` | $5 | `0x9b8a27e03ceba490953cda8ab1291c0e13baf72f` | accepts | yes |
| suprapack-x402.fly.dev | `POST api/find-skill` | $0.005 | `0x9b8a27e03ceba490953cda8ab1291c0e13baf72f` | accepts | yes |
| suprapack-x402.fly.dev | `POST api/get-skill` | $0.005 | `0x9b8a27e03ceba490953cda8ab1291c0e13baf72f` | accepts | yes |
| suprapack-x402.fly.dev | `POST api/list-top` | $0.005 | `0x9b8a27e03ceba490953cda8ab1291c0e13baf72f` | accepts | yes |
| tradingagents-x402.fly.dev | `POST api/analyze-arbitrage` | $0.05 | `0x9b8a27e03ceba490953cda8ab1291c0e13baf72f` | accepts | yes |
| tradingagents-x402.fly.dev | `POST api/analyze-ticker` | $0.05 | `0x9b8a27e03ceba490953cda8ab1291c0e13baf72f` | accepts | yes |
| vault-pro-x402.fly.dev | `POST api/scaffold-agent` | $0.05 | `0x9b8a27e03ceba490953cda8ab1291c0e13baf72f` | accepts | yes |
| vault-pro-x402.fly.dev | `POST api/scaffold-project` | $0.05 | `0x9b8a27e03ceba490953cda8ab1291c0e13baf72f` | accepts | yes |
| x402-enterprise.fly.dev | `POST api/dispute-pack` | $0.75 | `0x9B8a27e03ceba490953cda8ab1291c0e13baf72f` | accepts | yes |

## Unreachable / non-402 routes at generation time (honest gap)

- `GET https://rae-fleet-router.fly.dev/benchmarks` - HTTP 200
- `GET https://rae-fleet-router.fly.dev/buy` - HTTP 200
- `GET https://rae-fleet-router.fly.dev/buy/{slug}` - HTTP 404
- `GET https://rae-fleet-router.fly.dev/pay-failed` - HTTP 200
- `GET https://rae-fleet-router.fly.dev/sample` - HTTP 200
- `POST https://rae-kernel.fly.dev/v1/events` - HTTP 401
- `POST https://rae-kernel.fly.dev/v1/fleet/agents/{agent_id}/heartbeat` - HTTP 401
- `POST https://rae-kernel.fly.dev/v1/kernel/run-next` - HTTP 401
- `POST https://rae-kernel.fly.dev/v1/work/{work_id}/execute` - HTTP 401
- `POST https://raen-facilitator.fly.dev/facilitator/settle` - HTTP 400
- `POST https://raen-facilitator.fly.dev/facilitator/verify` - HTTP 400
- `POST https://raen-library.fly.dev/auth/refresh` - HTTP 422
- `POST https://raen-library.fly.dev/auth/token` - HTTP 422
- `POST https://raen-library.fly.dev/mcp` - HTTP 401
- `POST https://raen-library.fly.dev/mcp/call` - HTTP 401
- `POST https://royal-ruby-x402.fly.dev/api/cite` - HTTP 404
- `GET https://royal-ruby-x402.fly.dev/api/cite` - HTTP 404
- `GET https://royal-ruby-x402.fly.dev/api/cite/docs` - HTTP 404
- `GET https://royal-ruby-x402.fly.dev/api/udap-citations` - HTTP 200

## Networks and assets

| Field | Value |
|---|---|
| Network | `eip155:8453` (Base mainnet) |
| Asset | USDC `0x833589fcd6edb6e08f4c7c32d4f71b54bda02913` |
| Scheme | `exact` (EIP-3009 transferWithAuthorization) |

## Free discovery surfaces

- `GET /.well-known/x402.json` - machine manifest (resources, payTo, facilitator)
- `GET /openapi.json` - OpenAPI spec
- `GET /llms.txt` - crawler/LLM index
- `GET /pricing.md` - price sheet (where served)

## OpenSea Agent Tool Registry (ERC-8257)

Registry manifests live at `https://<origin>/.well-known/ai-tool/<slug>.json`.
Example verified 2026-12-12: `https://raen-mcp-gateway.fly.dev/.well-known/ai-tool/raen-mcp-gateway.json`
(validated and probe-verified with `@opensea/tool-sdk`).
