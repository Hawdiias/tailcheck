"""Risk-flag engine: pure functions over normalized data.

Every flag is *computed* from fetched data — never asserted. Thresholds are
deliberately simple and stated in the flag text so a reader can audit them.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone


@dataclass
class Flag:
    severity: str  # "high" | "medium" | "low"
    title: str
    detail: str


# ---------------------------------------------------------------------------
# Derived statistics
# ---------------------------------------------------------------------------

def holder_concentration(holders: list[dict], supply: float | None) -> dict | None:
    """Share of supply held by the largest token accounts (top 1/5/10/20)."""
    amounts = [h["amount"] for h in holders if h.get("amount") is not None]
    if not amounts or not supply:
        return None
    amounts.sort(reverse=True)

    def share(n: int) -> float:
        return sum(amounts[:n]) / supply * 100.0

    return {
        "accounts_sampled": len(amounts),
        "top1_pct": share(1),
        "top5_pct": share(5),
        "top10_pct": share(10),
        "top20_pct": share(20),
    }


def ohlcv_summary(candles: list[dict]) -> dict | None:
    if not candles:
        return None
    closes = [c["close"] for c in candles if c["close"] is not None]
    if not closes:
        return None
    first, last = closes[0], closes[-1]
    change_pct = (last - first) / first * 100.0 if first else None
    volumes = [c["volume"] or 0 for c in candles]
    ranges = []
    for c in candles:
        if c["open"] and c["high"] is not None and c["low"] is not None:
            ranges.append((c["high"] - c["low"]) / c["open"] * 100.0)
    return {
        "days": len(candles),
        "first_close": first,
        "last_close": last,
        "change_pct": change_pct,
        "window_high": max(c["high"] for c in candles if c["high"] is not None),
        "window_low": min(c["low"] for c in candles if c["low"] is not None),
        "avg_daily_volume_usd": sum(volumes) / len(volumes) if volumes else None,
        "max_daily_range_pct": max(ranges) if ranges else None,
    }


def trades_summary(trades: list[dict]) -> dict | None:
    if not trades:
        return None
    buys = [t for t in trades if t["kind"] == "buy"]
    sells = [t for t in trades if t["kind"] == "sell"]
    volumes = [t["volume_usd"] or 0 for t in trades]
    timestamps = [t["timestamp"] for t in trades if t["timestamp"]]
    return {
        "count": len(trades),
        "buys": len(buys),
        "sells": len(sells),
        "total_volume_usd": sum(volumes),
        "largest_trade_usd": max(volumes) if volumes else None,
        "latest_timestamp": max(timestamps) if timestamps else None,
    }


# ---------------------------------------------------------------------------
# Flag evaluation
# ---------------------------------------------------------------------------

def evaluate_risks(d: dict) -> tuple[list[Flag], list[str]]:
    """Return (flags, positives) for an assembled report dict."""
    flags: list[Flag] = []
    positives: list[str] = []
    token = d.get("token") or {}
    mint = d.get("mint_info") or {}
    conc = d.get("concentration")
    top_pool = d.get("top_pool") or {}
    ohlcv = d.get("ohlcv_summary")
    trades = d.get("trades_summary")

    # --- on-chain authorities -------------------------------------------
    if mint:
        if mint.get("mint_authority"):
            flags.append(Flag(
                "high", "Mint authority is still active",
                f"Address {mint['mint_authority']} can mint new tokens at any "
                "time, diluting holders. Verified directly from the mint "
                "account via Solana RPC."))
        else:
            positives.append("Mint authority is revoked — supply cannot be inflated by minting.")
        if mint.get("freeze_authority"):
            flags.append(Flag(
                "high", "Freeze authority is present",
                f"Address {mint['freeze_authority']} can freeze any holder's "
                "token account, blocking transfers. Verified directly from "
                "the mint account via Solana RPC."))
        else:
            positives.append("No freeze authority — nobody can freeze holder accounts.")

    # --- holder concentration --------------------------------------------
    if conc:
        top10 = conc["top10_pct"]
        if top10 >= 50:
            flags.append(Flag(
                "high", "Extreme holder concentration",
                f"The 10 largest token accounts hold {top10:.1f}% of supply "
                "(threshold: 50%). A few accounts can move or crash the market."))
        elif top10 >= 30:
            flags.append(Flag(
                "medium", "High holder concentration",
                f"The 10 largest token accounts hold {top10:.1f}% of supply "
                "(threshold: 30%)."))
        elif top10 < 15:
            positives.append(
                f"Holder concentration is moderate — top 10 accounts hold {top10:.1f}% of supply.")
        if conc["top1_pct"] >= 20:
            flags.append(Flag(
                "high", "Single dominant holder",
                f"The single largest token account holds {conc['top1_pct']:.1f}% "
                "of supply (threshold: 20%). Note: the largest accounts can "
                "include liquidity-pool and exchange vaults."))

    # --- liquidity ---------------------------------------------------------
    reserve = token.get("total_reserve_in_usd")
    if reserve is not None:
        if reserve < 10_000:
            flags.append(Flag(
                "high", "Critically thin liquidity",
                f"Total liquidity across tracked pools is ${reserve:,.0f} "
                "(threshold: $10,000). Even small sells will move the price heavily."))
        elif reserve < 50_000:
            flags.append(Flag(
                "medium", "Thin liquidity",
                f"Total liquidity across tracked pools is ${reserve:,.0f} "
                "(threshold: $50,000). Expect significant slippage on modest trades."))
        elif reserve > 1_000_000:
            positives.append(f"Deep liquidity: ${reserve:,.0f} across tracked pools.")

    # --- volatility ---------------------------------------------------------
    change24 = token.get("price_change_24h_pct")
    if change24 is None and top_pool:
        change24 = top_pool.get("price_change_24h_pct")
    if change24 is not None and abs(change24) >= 50:
        flags.append(Flag(
            "high", "Extreme 24h volatility",
            f"Price moved {change24:+.1f}% in 24h (threshold: ±50%)."))
    elif change24 is not None and abs(change24) >= 25:
        flags.append(Flag(
            "medium", "High 24h volatility",
            f"Price moved {change24:+.1f}% in 24h (threshold: ±25%)."))
    if ohlcv and ohlcv.get("max_daily_range_pct") is not None \
            and ohlcv["max_daily_range_pct"] >= 60:
        flags.append(Flag(
            "medium", "Violent intraday swings in the last month",
            f"The widest daily candle spanned {ohlcv['max_daily_range_pct']:.0f}% "
            "of its open (threshold: 60%)."))

    # --- market size ---------------------------------------------------------
    mcap = token.get("market_cap_usd") or token.get("fdv_usd")
    if mcap is not None and mcap < 100_000:
        flags.append(Flag(
            "medium", "Micro-cap token",
            f"Market cap / FDV is only ${mcap:,.0f} (threshold: $100,000) — "
            "prices are easy to manipulate at this size."))

    # --- trading activity -----------------------------------------------------
    if trades is not None and trades["count"] == 0:
        flags.append(Flag(
            "high", "No recent trades in the top pool",
            "The most recent trades page for the top pool is empty — the "
            "token may be effectively untradeable."))
    if token.get("volume_24h_usd") is not None and token["volume_24h_usd"] < 1_000 \
            and (token.get("market_cap_usd") or 0) > 0:
        flags.append(Flag(
            "medium", "Negligible 24h trading volume",
            f"Only ${token['volume_24h_usd']:,.0f} traded in 24h across tracked pools."))

    # --- supply cross-check ---------------------------------------------------
    api_supply = token.get("total_supply")
    if mint and api_supply:
        diff = abs(mint["supply"] - api_supply) / api_supply * 100 if api_supply else 0
        if diff > 1:
            flags.append(Flag(
                "low", "Supply mismatch between API and chain",
                f"CoinGecko reports {api_supply:,.0f} tokens while the mint "
                f"account holds {mint['supply']:,.0f} ({diff:.1f}% difference) "
                "— usually unaccounted burns or locked supply, worth a look."))

    order = {"high": 0, "medium": 1, "low": 2}
    flags.sort(key=lambda f: order[f.severity])
    return flags, positives


def verdict(flags: list[Flag], positives: list[str], token: dict) -> tuple[str, str]:
    """Plain-language verdict: (level, paragraph)."""
    highs = [f for f in flags if f.severity == "high"]
    mediums = [f for f in flags if f.severity == "medium"]
    name = token.get("name") or "This token"
    if highs:
        level = "HIGH RISK"
        lead = f"{name} carries {len(highs)} high-severity red flag(s)"
        if mediums:
            lead += f" and {len(mediums)} medium-severity concern(s)"
        lead += ": " + "; ".join(f.title.lower() for f in highs[:3]) + "."
    elif len(mediums) >= 2:
        level = "ELEVATED RISK"
        lead = (f"{name} shows no critical red flags, but {len(mediums)} "
                "medium-severity concerns stack up: "
                + "; ".join(f.title.lower() for f in mediums[:3]) + ".")
    elif mediums:
        level = "MODERATE RISK"
        lead = f"{name} shows one medium-severity concern: {mediums[0].title.lower()}."
    else:
        level = "LOW RISK (on measured checks)"
        lead = f"{name} passes every check TailCheck measures."
    if positives:
        lead += " On the positive side: " + " ".join(positives[:3])
    lead += (" This is a data summary, not investment advice — verify the "
             "project, team and contracts independently before any decision.")
    return level, lead


def iso_to_human(ts: str | None) -> str:
    if not ts:
        return "unknown"
    try:
        dt = datetime.fromisoformat(ts.replace("Z", "+00:00"))
        return dt.astimezone(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    except ValueError:
        return ts
