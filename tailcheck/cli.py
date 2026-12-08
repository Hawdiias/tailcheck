"""TailCheck CLI: assemble a due-diligence report for one Solana mint.

Usage:
    python -m tailcheck <MINT_ADDRESS> [--days 30] [--out FILE] [--no-save]
    tailcheck <MINT_ADDRESS>
"""

from __future__ import annotations

import argparse
import sys
from datetime import datetime, timezone

from .client import MarketDataClient, TailCheckError
from .config import load_config
from .memo import build_memo
from .risk import (evaluate_risks, holder_concentration, ohlcv_summary,
                   trades_summary, verdict)
from .solana import SolanaRPC
from .sources import SourceLog, utcnow_iso


def assemble_report(mint_address: str, days: int = 30) -> dict:
    """Fetch everything, compute derived stats and risk flags."""
    config = load_config()
    sources = SourceLog()
    client = MarketDataClient(config, sources)
    rpc = SolanaRPC(config.solana_rpc_url, sources)
    gaps: list[str] = []

    token, token_marker = client.fetch_token(mint_address)

    info, info_marker = client.fetch_token_info(mint_address)
    if info is None:
        gaps.append("Token info endpoint returned no data (description/links unavailable).")

    pools, pools_marker = [], None
    top_pool = None
    try:
        pools, pools_marker = client.fetch_top_pools(mint_address)
        top_pool = pools[0] if pools else None
    except TailCheckError as exc:
        gaps.append(f"Top pools could not be fetched: {exc}")

    candles, ohlcv_marker, ohlcv_sum = [], None, None
    trades, trades_marker, trades_sum = [], None, None
    if top_pool:
        try:
            candles, ohlcv_marker = client.fetch_ohlcv(top_pool["address"], days=days)
            ohlcv_sum = ohlcv_summary(candles)
        except TailCheckError as exc:
            gaps.append(f"OHLCV could not be fetched: {exc}")
        try:
            trades, trades_marker = client.fetch_trades(top_pool["address"])
            trades_sum = trades_summary(trades)
        except TailCheckError as exc:
            gaps.append(f"Recent trades could not be fetched: {exc}")
    else:
        gaps.append("No liquidity pools found for this token.")

    mint_info, mint_marker = None, None
    try:
        mint_info, mint_marker = rpc.fetch_mint_account(mint_address)
    except Exception as exc:  # RPC failure should not kill the whole memo
        gaps.append(f"Solana mint account could not be read: {exc}")

    decimals = (mint_info or {}).get("decimals")
    if decimals is None:
        decimals = token.get("decimals") or 0
    supply = (mint_info or {}).get("supply") or token.get("total_supply")

    concentration, holders_marker = None, None
    try:
        largest, holders_marker = rpc.fetch_largest_accounts(mint_address, decimals)
        concentration = holder_concentration(largest, supply)
    except Exception as exc:
        gaps.append(f"Largest token accounts could not be read: {exc}")

    api_holders, api_holders_marker = client.fetch_top_holders(mint_address)
    if api_holders and concentration is None:
        total_pct = sum(h.get("percentage") or 0 for h in api_holders[:10])
        concentration = {
            "accounts_sampled": len(api_holders),
            "top1_pct": api_holders[0].get("percentage") or 0.0,
            "top5_pct": sum(h.get("percentage") or 0 for h in api_holders[:5]),
            "top10_pct": total_pct,
            "top20_pct": sum(h.get("percentage") or 0 for h in api_holders[:20]),
        }
        holders_marker = api_holders_marker

    report = {
        "mint_address": mint_address,
        "generated_at": utcnow_iso(),
        "provider": config.provider,
        "rpc_url": config.solana_rpc_url,
        "token": token, "token_marker": token_marker,
        "info": info, "info_marker": info_marker,
        "pools": pools, "pools_marker": pools_marker, "top_pool": top_pool,
        "ohlcv": candles, "ohlcv_marker": ohlcv_marker, "ohlcv_summary": ohlcv_sum,
        "trades_marker": trades_marker, "trades_summary": trades_sum,
        "mint_info": mint_info, "mint_marker": mint_marker,
        "concentration": concentration, "holders_marker": holders_marker,
        "api_holders": api_holders, "api_holders_marker": api_holders_marker,
        "gaps": gaps,
        "sources": sources,
    }
    flags, positives = evaluate_risks(report)
    level, text = verdict(flags, positives, token)
    report["flags"] = flags
    report["positives"] = positives
    report["verdict_level"] = level
    report["verdict_text"] = text
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="tailcheck",
        description="TailCheck — Solana token due-diligence memo generator.",
    )
    parser.add_argument("mint", help="Solana token mint address")
    parser.add_argument("--days", type=int, default=30,
                        help="days of daily OHLCV history (default: 30)")
    parser.add_argument("--out", help="write the memo to this file path")
    parser.add_argument("--no-save", action="store_true",
                        help="print only; do not save a memo file")
    args = parser.parse_args(argv)

    try:
        report = assemble_report(args.mint, days=args.days)
    except TailCheckError as exc:
        print(f"tailcheck: error: {exc}", file=sys.stderr)
        return 1

    memo = build_memo(report)
    print(memo)

    if not args.no_save:
        symbol = (report["token"].get("symbol") or "token").lower()
        stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
        path = args.out or f"tailcheck-{symbol}-{stamp}.md"
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(memo)
        print(f"\n[memo saved to {path}]", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
