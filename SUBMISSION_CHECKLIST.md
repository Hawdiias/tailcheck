# TailCheck — Submission Checklist

Track: Superteam Earn × CoinGecko — **"Long Tail: AI Agents with CoinGecko Data"**
Listing: https://superteam.fun/earn/listing/long-tail-ai-agents-with-coingecko-data
**Deadline: 15 December 2026, 23:59 UTC** (16 Dec, 06:59 WIB)

## ⬜ Still to do — Diaz (manual steps only)

- Nothing. **Submitted 2026-12-08** (a week before the deadline).
  Winners are announced 2026-12-22 per the listing's prize terms.
   - Short description (from the README intro): *TailCheck is a Solana
     token due-diligence agent — give it a mint address and it produces
     an auditable memo in which every figure cites the exact CoinGecko
     endpoint or Solana RPC call it came from, with risk flags computed
     from holder concentration, liquidity, volatility and the on-chain
     mint/freeze authorities.*
4. Optional (suggested by the listing, not required): one build-in-public
   post tagging @coingecko_api and @superteam.

## ✅ Already done

- [x] **Submitted on Superteam Earn** (2026-12-08, "Submission created
      successfully") — AI Agents track, repo + demo + pitch + CoinGecko /
      Solana role answers filed under the @hawdiias profile.
- [x] Demo video posted on X (2026-12-08, 75.2 s, verified live):
      https://x.com/HawDias16/status/2130112003570352202
- [x] Public GitHub repo created and pushed (2026-12-08):
      https://github.com/Hawdiias/tailcheck — README, docs (4
      screenshots + demo.mp4), examples, source and tests all present.
- [x] Superteam Earn profile created (@hawdiias); CoinGecko Analyst
      access form submitted (12 Dec form deadline met early, 8 Dec);
      Analyst key received and stored in the secure vault — never in
      this repo.
- [x] Agent built and runnable from the README: CLI
      (`python -m tailcheck <MINT>`), CoinGecko onchain client with
      keyed / connector / no-key GeckoTerminal paths, Solana JSON-RPC
      mint-account parser, holder-concentration engine, risk-flag
      engine with stated thresholds, per-figure citation system.
- [x] Verified end-to-end on the Analyst path via the
      `custom.coingecko` connector (key never touches the repo or the
      process environment).
- [x] Real example memos committed: BONK (no-key + Analyst) and a
      contrasting HIGH RISK run — RAWdex (RAW), 100% single-holder
      concentration — in `examples/`.
- [x] README complete: setup steps, `.env.example`, "How CoinGecko API
      is used", "How Solana is used", CoinGecko attribution,
      screenshots section, built-during-the-hackathon note.
- [x] 4 screenshots in `docs/`, rendered from the real memo output.
- [x] Demo video rendered: `docs/demo.mp4` (~75 s ≤ 3 min limit).
- [x] Test suite: **26/26 passing** (`python -m pytest -q`, offline
      fixture-based).
- [x] Secret scan clean: no API key or key-like string anywhere in the
      repo; `.env` is gitignored and absent.
