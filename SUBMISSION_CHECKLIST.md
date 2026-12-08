# TailCheck — Submission Checklist

Track: Superteam Earn × CoinGecko — **"Long Tail: AI Agents with CoinGecko Data"**
Listing: https://superteam.fun/earn/listing/long-tail-ai-agents-with-coingecko-data
**Deadline: 15 December 2026, 23:59 UTC** (16 Dec, 06:59 WIB)

## ⬜ Still to do — Diaz (manual steps only)

1. **Create the public GitHub repo and push this project.**
   - Create an empty public repo (e.g. `tailcheck`) under `github.com/hawdiias`.
   - Push the contents of this folder (`~/workspace/tailcheck/`). The
     `.gitignore` already excludes `.venv/`, `.env`, caches and stray
     run memos — **no API key exists anywhere in the repo** (verified by
     scan, 2026-12-08). Do NOT add any `.env` file with a real key.
   - Sanity-check after pushing: open the repo page and confirm the
     README renders with the 4 screenshots and that `docs/demo.mp4`
     is present.
2. **Upload the demo video** (`docs/demo.mp4`, ~75 s, 1920×1080, under
   the 3-minute limit) to YouTube, Loom, or X, and copy the link.
3. **Submit on Superteam Earn** before the deadline, on the listing
   above, AI Agents track, with:
   - GitHub repo URL (step 1)
   - Demo video link (step 2)
   - Superteam profile: https://superteam.fun/earn/t/hawdiias
   - Short description (from the README intro): *TailCheck is a Solana
     token due-diligence agent — give it a mint address and it produces
     an auditable memo in which every figure cites the exact CoinGecko
     endpoint or Solana RPC call it came from, with risk flags computed
     from holder concentration, liquidity, volatility and the on-chain
     mint/freeze authorities.*
4. Optional (suggested by the listing, not required): one build-in-public
   post tagging @coingecko_api and @superteam.

## ✅ Already done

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
