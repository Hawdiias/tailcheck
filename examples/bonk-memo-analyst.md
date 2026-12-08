# TailCheck Due-Diligence Memo — Bonk (Bonk)

- **Mint address:** `DezXAZ8z7PnrnRJjz3wXBoRgixCa6xjnB7YaB1pPB263`
- **Generated:** 2026-12-08T01:14:12Z
- **Market data provider:** CoinGecko API (Analyst plan, via Muse connector custom.coingecko)
- **Solana RPC:** https://api.mainnet-beta.solana.com

## Verdict

**MODERATE RISK** — Bonk shows one medium-severity concern: high holder concentration. On the positive side: Mint authority is revoked — supply cannot be inflated by minting. No freeze authority — nobody can freeze holder accounts. Deep liquidity: $1,296,873 across tracked pools. This is a data summary, not investment advice — verify the project, team and contracts independently before any decision.

## 1. Token identity

- **Name / symbol:** Bonk (Bonk) [S1]
- **Decimals:** 5 [S1]
- **Total supply (API):** 87,994,262,192,036.70 Bonk [S1]
- **CoinGecko coin id:** `bonk` [S1]
- **Logo:** https://coin-images.coingecko.com/coins/images/28600/large/bonk.jpg?1696527587
- **Description:** Bonk is a dog-themed memecoin on the Solana blockchain, launched on Christmas Day 2022 to revitalize the Solana community following the FTX collapse. Created by an anonymous team of 22 Solana developers and builders, Bonk distributed 50% of its total 100 trillion token supply via airdrop to community members including NFT collectors, developers, and artists. 

The project positions itself as "the first Solana dog coin for the people, by the people," explicitly rejecting venture capital backing i… [S2]
- **Links:** [website](https://www.bonkcoin.com) · [X/Twitter](https://x.com/bonk_inu) · [Discord](https://discord.gg/ubqvDDFUhf) [S2]
- **GeckoTerminal score:** 59/100 [S2]

## 2. Market snapshot

- **Price:** $0.000001923505 [S1]
- **24h change:** +2.72% [S3]
- **Market cap:** $169,257,430 [S1]
- **Fully diluted valuation:** $169,257,430 [S1]
- **Total liquidity (all tracked pools):** $1,296,873 [S1]
- **24h volume (all tracked pools):** $1,086,517 [S1]

**Top pool:** Bonk / SOL on orca [S3]
- **Pool address:** `5zpyutJu9ee6jFymDGoK7F6S5Kczqtc9FomP3ueKuyA9`
- **Pool liquidity:** $186,165 [S3]
- **Pool 24h volume:** $448,296 [S3]
- **Pool 24h transactions:** 7402 buys / 8902 sells [S3]
- **Pool created:** 2026-05-01 [S3]

## 3. Price history (daily OHLCV, top pool)

- **Window:** 30 days [S4]
- **Change over window:** -31.23% ($0.000002796841 → $0.000001923505) [S4]
- **Window high / low:** $0.000002889238 / $0.000001550176 [S4]
- **Average daily volume:** $294,626 [S4]
- **Widest daily range:** 26.2% of open [S4]

| Date | Close | Volume (USD) |
|---|---|---|
| 2026-12-02 | $0.000002091135 | $2,151,298 |
| 2026-12-03 | $0.000002057173 | $342,111 |
| 2026-12-04 | $0.000001699499 | $697,357 |
| 2026-12-05 | $0.0000017471 | $380,347 |
| 2026-12-06 | $0.000001872553 | $217,518 |
| 2026-12-07 | $0.000001928085 | $451,605 |
| 2026-12-08 | $0.000001923505 | $5,723 |

## 4. On-chain mint inspection (Solana RPC)

- **Mint authority:** none (revoked) [S6]
- **Freeze authority:** none [S6]
- **Supply from mint account:** 87,994,262,192,035.80 Bonk (raw 8,799,426,219,203,579,496, 5 decimals) [S6]
- **Token program:** `TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA` [S6]

## 5. Holder concentration

- **Accounts sampled:** 10 largest token accounts [S7]
- **Top 1 account:** 10.40% of supply [S7]
- **Top 5 accounts:** 31.99% of supply [S7]
- **Top 10 accounts:** 41.05% of supply [S7]
- **Top 20 accounts:** 41.05% of supply [S7]

_Note: the largest token accounts include liquidity-pool vaults and exchange wallets, so concentration is an upper bound on individual holder control._

## 6. Recent trade activity (top pool)

- **Trades sampled:** 300 most recent [S5]
- **Buys / sells:** 110 / 190 [S5]
- **Sampled volume:** $4,453 [S5]
- **Largest single trade:** $132 [S5]
- **Most recent trade:** 2026-12-08 01:12 UTC [S5]

## 7. Risk flags

- **🟠 MEDIUM — High holder concentration.** The 10 largest token accounts hold 41.1% of supply (threshold: 30%).

**Positives:**
- ✅ Mint authority is revoked — supply cannot be inflated by minting.
- ✅ No freeze authority — nobody can freeze holder accounts.
- ✅ Deep liquidity: $1,296,873 across tracked pools.

## Data gaps

- Largest token accounts could not be read: Solana RPC getTokenLargestAccounts failed after retries (HTTP 429). The public cluster API rate-limits this method — set SOLANA_RPC_URL to an endpoint with a higher limit.

## Sources

| ID | Source | Endpoint | Fetched (UTC) |
|---|---|---|---|
| S1 | Token market data | `GET /networks/solana/tokens/DezXAZ8z7PnrnRJjz3wXBoRgixCa6xjnB7YaB1pPB263` | 2026-12-08T01:12:45Z |
| S2 | Token info | `GET /networks/solana/tokens/DezXAZ8z7PnrnRJjz3wXBoRgixCa6xjnB7YaB1pPB263/info` | 2026-12-08T01:12:45Z |
| S3 | Top liquidity pools | `GET /networks/solana/tokens/DezXAZ8z7PnrnRJjz3wXBoRgixCa6xjnB7YaB1pPB263/pools` | 2026-12-08T01:12:47Z |
| S4 | Pool OHLCV (daily) | `GET /networks/solana/pools/5zpyutJu9ee6jFymDGoK7F6S5Kczqtc9FomP3ueKuyA9/ohlcv/day` | 2026-12-08T01:12:48Z |
| S5 | Recent pool trades | `GET /networks/solana/pools/5zpyutJu9ee6jFymDGoK7F6S5Kczqtc9FomP3ueKuyA9/trades` | 2026-12-08T01:12:50Z |
| S6 | Solana mint account | `RPC getAccountInfo(DezXAZ8z7PnrnRJjz3wXBoRgixCa6xjnB7YaB1pPB263)` | 2026-12-08T01:12:52Z |
| S7 | Top holders (API) | `GET /networks/solana/tokens/DezXAZ8z7PnrnRJjz3wXBoRgixCa6xjnB7YaB1pPB263/top_holders` | 2026-12-08T01:14:12Z |

---
_Generated by TailCheck. Market data: CoinGecko API / GeckoTerminal. On-chain data: Solana JSON-RPC. This memo is a research aid, not financial advice._
