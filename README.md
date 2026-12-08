# TailCheck — Solana Token Due-Diligence Agent

**TailCheck** takes a Solana token mint address and produces a
due-diligence memo you can actually audit: every figure in the report is
printed next to a citation marker that resolves — in the memo's own sources
table — to the exact API endpoint or RPC call it came from and the UTC time
it was fetched. Risk flags are *computed* from the data (holder
concentration, liquidity depth, volatility, and on-chain mint/freeze
authorities read straight from the mint account), never asserted.

Built for the Superteam Earn × CoinGecko **"Long Tail: AI Agents with
CoinGecko Data"** hackathon track.

## What it does

```
python -m tailcheck DezXAZ8z7PnrnRJjz3wXBoRgixCa6xjnB7YaB1pPB263
```

prints a Markdown memo (and saves a copy as `tailcheck-<symbol>-<timestamp>.md`)
with:

1. **Token identity** — name, symbol, decimals, supply, description, links
2. **Market snapshot** — price, 24h change, market cap / FDV, total
   liquidity, top pool detail
3. **Price history** — 30 days of daily OHLCV for the top pool, summarized
4. **On-chain mint inspection** — mint & freeze authorities parsed byte-by-byte
   from the mint account via Solana JSON-RPC
5. **Holder concentration** — top 1 / 5 / 10 / 20 token-account shares of supply
6. **Recent trade activity** — buy/sell mix, sampled volume, latest trade
7. **Risk flags & verdict** — computed flags with stated thresholds, positives,
   and a plain-language summary

Real sample outputs are committed in `examples/`: BONK via the public
no-key path ([`examples/bonk-memo.md`](examples/bonk-memo.md)) and via
the Analyst path ([`examples/bonk-memo-analyst.md`](examples/bonk-memo-analyst.md)),
plus a contrasting HIGH RISK case — RAWdex, a brand-new micro-cap whose
top holder held 100% of supply at run time
([`examples/rawdex-memo-analyst.md`](examples/rawdex-memo-analyst.md)).

## Setup

Requires Python 3.10+.

```bash
git clone <this-repo> && cd tailcheck
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt        # just `requests`
# …or, to also get the console script:
pip install -e .
```

**No API key is required.** Out of the box TailCheck runs on the
GeckoTerminal public API — the public face of the same CoinGecko onchain
data family — and labels that source in every memo.

To use your CoinGecko API key (e.g. the complimentary Analyst key issued
for this hackathon), copy `.env.example` to `.env` and fill it in:

```bash
cp .env.example .env
# COINGECKO_API_KEY=<your key>
# COINGECKO_PRO_API=1   # if the key is a Pro/Analyst key
```

Keys are read from the environment only — never hardcode or commit one
(`.env` is gitignored). With a key set, TailCheck additionally uses the
CoinGecko top-holders endpoint and holder-distribution data when available.

**Connector option (no key handling at all):** if the CoinGecko Analyst
key is registered as a Muse custom connector (`custom.coingecko`), run
with

```bash
TAILCHECK_VIA_CONNECTOR=1 python -m tailcheck <MINT_ADDRESS>
```

TailCheck then fetches every CoinGecko endpoint through the connector
helper (`~/workspace/custom-connectors/custom.coingecko/bin/coingecko.py`),
passing only URLs — the key lives in the connector and never appears in
this process, its arguments, or its environment. The memo labels this
provider as "CoinGecko API (Analyst plan, via Muse connector
custom.coingecko)"; a sample is committed at
[`examples/bonk-memo-analyst.md`](examples/bonk-memo-analyst.md).

Optionally set `SOLANA_RPC_URL` to your own Solana RPC endpoint. Note: the
public cluster API rate-limits the `getTokenLargestAccounts` method
per-IP; if holder concentration shows as a data gap, point
`SOLANA_RPC_URL` at an endpoint with a higher limit.

## Usage

```bash
# Module form
python -m tailcheck <MINT_ADDRESS> [--days 30] [--out memo.md] [--no-save]

# Console script (after pip install -e .)
tailcheck <MINT_ADDRESS>
```

Examples:

```bash
# BONK
python -m tailcheck DezXAZ8z7PnrnRJjz3wXBoRgixCa6xjnB7YaB1pPB263

# JUP, 14 days of history, print only
python -m tailcheck JUPyiwrYJFskUPiHa7hkeR8VUtAeFoSYbKedZNsDvCN --days 14 --no-save
```

Exit code is `0` on success; API/auth/404 problems are reported with a
clear message and exit code `1`. If an individual data source fails, the
memo is still produced and the failure is listed under **Data gaps** —
TailCheck never fabricates a figure to fill a hole.

## How CoinGecko API is used

All market data comes from CoinGecko's **onchain** endpoints (base
`https://api.coingecko.com/api/v3`, `/onchain` prefix; Pro keys use
`https://pro-api.coingecko.com/api/v3` with the `x-cg-pro-api-key` header,
Demo keys use `x-cg-demo-api-key`). Without a key, the identical data
family is read from the GeckoTerminal public API
(`https://api.geckoterminal.com/api/v2`), whose response shapes mirror the
CoinGecko onchain endpoints — one normalizer layer serves both, and the
memo always names the active provider.

| Purpose | Endpoint |
|---|---|
| Token market data (price, mcap, FDV, liquidity, volume) | `GET /onchain/networks/solana/tokens/{address}` |
| Description & links | `GET /onchain/networks/solana/tokens/{address}/info` |
| Top liquidity pools | `GET /onchain/networks/solana/tokens/{address}/top_pools` (GeckoTerminal: `/pools`) |
| Daily price history | `GET /onchain/networks/solana/pools/{pool}/ohlcv/day` |
| Recent trades | `GET /onchain/networks/solana/pools/{pool}/trades` |
| Top holders (keyed plans) | `GET /onchain/networks/solana/tokens/{address}/top_holders` |

Requests use exponential backoff on HTTP 429/5xx, honor `Retry-After`, and
fail with actionable messages on auth errors. CoinGecko attribution: data
by [CoinGecko](https://www.coingecko.com/en/api) / GeckoTerminal.

## How Solana is used

TailCheck reads the chain directly via **Solana JSON-RPC** — this is what
turns the memo from a data roundup into due diligence:

- **`getAccountInfo` on the mint account.** The 82-byte SPL Token mint
  layout is parsed byte-by-byte (`tailcheck/solana.py`): the COption tags
  reveal whether a **mint authority** (supply can be inflated at will) or a
  **freeze authority** (holder accounts can be frozen) is still set, and
  the on-chain supply is cross-checked against the API figure.
- **`getTokenLargestAccounts`** returns the 20 largest token accounts;
  their balances are summed against total supply to compute holder
  concentration (top 1/5/10/20 shares) — the input to the concentration
  risk flags. (Largest accounts include pool/exchange vaults; the memo
  says so.)

No wallet, signature, or transaction is involved — the agent is read-only.

## Risk flags (computed, thresholds stated in the memo)

- Mint authority still active / freeze authority present (RPC) — **high**
- Top-10 accounts ≥ 50% of supply — **high**; ≥ 30% — **medium**
- Single largest account ≥ 20% of supply — **high**
- Total liquidity < $10k — **high**; < $50k — **medium**
- |24h price change| ≥ 50% — **high**; ≥ 25% — **medium**
- Widest daily candle range ≥ 60% of open (30d) — **medium**
- Market cap < $100k — **medium**; 24h volume < $1k — **medium**
- No recent trades in the top pool — **high**
- API vs on-chain supply mismatch > 1% — **low**

## Tests

Unit tests run fully offline against recorded JSON fixtures (real BONK
responses captured from the APIs, in `tests/fixtures/`):

```bash
pip install -r requirements-dev.txt
python -m pytest -q
```

They cover the API normalizers, mint-account parsing (including a
synthetic mint with active authorities), holder-concentration math,
every risk-flag threshold, and memo rendering with citations.

## Project layout

```
tailcheck/
  config.py    env/.env configuration (keys never hardcoded)
  client.py    CoinGecko / GeckoTerminal client + normalizers
  solana.py    Solana JSON-RPC: mint parsing, largest accounts
  risk.py      derived stats, risk-flag engine, verdict
  memo.py      Markdown memo rendering with per-figure citations
  sources.py   provenance log (endpoint + fetch timestamp per figure)
  cli.py       argument parsing and report assembly
tests/         pytest suite + recorded fixtures
examples/      a real generated memo (BONK)
```

## Screenshots

Rendered from real memo output (the committed `examples/` files) — no
figures were altered.

**1. A clean, established token — BONK (Analyst path): command, header,
verdict, market snapshot**

![BONK run: verdict and market snapshot](docs/screenshot-1-bonk-verdict.png)

**2. BONK on-chain mint inspection and holder concentration (§4–5)**

![BONK sections 4-5: mint inspection and holder concentration](docs/screenshot-2-bonk-onchain-holders.png)

**3. A brand-new micro-cap — RAWdex (RAW): HIGH RISK verdict and the
computed risk flags behind it**

![RAWdex run: HIGH RISK flags](docs/screenshot-3-rawdex-risk-flags.png)

**4. Provenance: every figure resolves to an endpoint + fetch time**

![Sources table](docs/screenshot-4-sources.png)

**Demo video:** [`docs/demo.mp4`](docs/demo.mp4) (~75 s) walks through
both runs — BONK first, then the flagged RAWdex memo — ending on the
sources table.

## What was built during the hackathon

Everything in this repository was built from scratch during the hackathon
period (from 1 Dec 2026): the CoinGecko onchain client and normalizers,
the Solana mint-account parser and holder-concentration engine, the
risk-flag engine with stated thresholds, the citation/provenance system,
the CLI, the offline fixture-based test suite, and this README. No
pre-existing project code was reused.

## Disclaimer

TailCheck is a research aid. It summarizes public market and on-chain
data; it is not financial advice, and a clean memo is not a guarantee of
safety.
