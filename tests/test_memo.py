"""Memo rendering: sections, citation markers, and the sources table."""

from conftest import load_fixture

from tailcheck.client import (normalize_ohlcv, normalize_pools, normalize_token,
                              normalize_token_info, normalize_trades)
from tailcheck.memo import build_memo
from tailcheck.risk import (evaluate_risks, holder_concentration, ohlcv_summary,
                            trades_summary, verdict)
from tailcheck.solana import normalize_largest_accounts, parse_mint_account
from tailcheck.sources import SourceLog

import base64


def _full_report() -> dict:
    sources = SourceLog()
    token = normalize_token(load_fixture("token.json"))
    m_token = sources.add("Token market data", "GET /networks/solana/tokens/X")
    info = normalize_token_info(load_fixture("token_info.json"))
    m_info = sources.add("Token info", "GET /networks/solana/tokens/X/info")
    pools = normalize_pools(load_fixture("pools.json"))
    m_pools = sources.add("Top liquidity pools", "GET /networks/solana/tokens/X/pools")
    candles = normalize_ohlcv(load_fixture("ohlcv.json"))
    m_ohlcv = sources.add("Pool OHLCV (daily)", "GET /networks/solana/pools/P/ohlcv/day")
    trades = normalize_trades(load_fixture("trades.json"))
    m_trades = sources.add("Recent pool trades", "GET /networks/solana/pools/P/trades")
    raw_mint = load_fixture("mint_account.json")
    mint_info = parse_mint_account(base64.b64decode(raw_mint["result"]["value"]["data"][0]))
    mint_info["owner_program"] = raw_mint["result"]["value"]["owner"]
    m_mint = sources.add("Solana mint account", "RPC getAccountInfo(X)")
    holders = normalize_largest_accounts(load_fixture("largest_accounts.json"), 5)
    m_holders = sources.add("Largest token accounts", "RPC getTokenLargestAccounts(X)")

    report = {
        "mint_address": "DezXAZ8z7PnrnRJjz3wXBoRgixCa6xjnB7YaB1pPB263",
        "generated_at": "2026-12-08T00:00:00Z",
        "provider": "GeckoTerminal public API (test)",
        "rpc_url": "https://api.mainnet-beta.solana.com",
        "token": token, "token_marker": m_token,
        "info": info, "info_marker": m_info,
        "pools": pools, "pools_marker": m_pools, "top_pool": pools[0],
        "ohlcv": candles, "ohlcv_marker": m_ohlcv,
        "ohlcv_summary": ohlcv_summary(candles),
        "trades_marker": m_trades, "trades_summary": trades_summary(trades),
        "mint_info": mint_info, "mint_marker": m_mint,
        "concentration": holder_concentration(holders, token["total_supply"]),
        "holders_marker": m_holders,
        "api_holders": None, "api_holders_marker": None,
        "gaps": [], "sources": sources,
    }
    flags, positives = evaluate_risks(report)
    level, text = verdict(flags, positives, token)
    report.update(flags=flags, positives=positives,
                  verdict_level=level, verdict_text=text)
    return report


def test_memo_has_all_sections():
    memo = build_memo(_full_report())
    for heading in ("## Verdict", "## 1. Token identity", "## 2. Market snapshot",
                    "## 3. Price history", "## 4. On-chain mint inspection",
                    "## 5. Holder concentration", "## 6. Recent trade activity",
                    "## 7. Risk flags", "## Sources"):
        assert heading in memo, f"missing section: {heading}"


def test_memo_figures_carry_citations():
    memo = build_memo(_full_report())
    assert "**Price:**" in memo and "[S1]" in memo
    assert "Mint authority:** none (revoked) [S6]" in memo
    assert "Top 10 accounts:" in memo and "[S7]" in memo
    # Sources table maps markers to endpoints + timestamps.
    assert "| S1 | Token market data |" in memo
    assert "RPC getTokenLargestAccounts(X)" in memo


def test_memo_verdict_and_identity():
    memo = build_memo(_full_report())
    assert memo.startswith("# TailCheck Due-Diligence Memo — Bonk (Bonk)")
    assert "DezXAZ8z7PnrnRJjz3wXBoRgixCa6xjnB7YaB1pPB263" in memo
    assert "not financial advice" in memo
