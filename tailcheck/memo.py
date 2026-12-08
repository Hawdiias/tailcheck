"""Markdown memo rendering.

Every figure is printed next to the citation marker of the fetch that
produced it (e.g. ``[S1]``); the memo ends with a sources table mapping each
marker to the exact API endpoint / RPC call and its UTC fetch timestamp.
"""

from __future__ import annotations

from datetime import datetime, timezone

from .risk import iso_to_human


# ---------------------------------------------------------------------------
# Formatting helpers
# ---------------------------------------------------------------------------

def fmt_usd(value: float | None, decimals: int = 0) -> str:
    if value is None:
        return "n/a"
    return f"${value:,.{decimals}f}"


def fmt_price(value: float | None) -> str:
    """Adaptive precision so micro-prices (e.g. BONK) stay readable."""
    if value is None:
        return "n/a"
    if value >= 1:
        return f"${value:,.4f}"
    if value >= 0.01:
        return f"${value:,.6f}"
    text = f"{value:.12f}".rstrip("0")
    return f"${text}"


def fmt_pct(value: float | None) -> str:
    if value is None:
        return "n/a"
    return f"{value:+.2f}%"


def fmt_num(value: float | None) -> str:
    if value is None:
        return "n/a"
    if value == int(value):
        return f"{int(value):,}"
    return f"{value:,.2f}"


def short_addr(address: str | None) -> str:
    if not address or len(address) <= 12:
        return address or "n/a"
    return f"{address[:6]}…{address[-4:]}"


def _cite(marker: str | None) -> str:
    return f" [{marker}]" if marker else ""


# ---------------------------------------------------------------------------
# Memo builder
# ---------------------------------------------------------------------------

def build_memo(r: dict) -> str:
    token = r["token"]
    name = token.get("name") or "Unknown token"
    symbol = token.get("symbol") or "?"
    lines: list[str] = []
    add = lines.append

    add(f"# TailCheck Due-Diligence Memo — {name} ({symbol})")
    add("")
    add(f"- **Mint address:** `{r['mint_address']}`")
    add(f"- **Generated:** {r['generated_at']}")
    add(f"- **Market data provider:** {r['provider']}")
    add(f"- **Solana RPC:** {r['rpc_url']}")
    add("")
    add("## Verdict")
    add("")
    add(f"**{r['verdict_level']}** — {r['verdict_text']}")
    add("")

    # -- 1. Identity -------------------------------------------------------
    add("## 1. Token identity")
    add("")
    m = r["token_marker"]
    add(f"- **Name / symbol:** {name} ({symbol}){_cite(m)}")
    add(f"- **Decimals:** {token.get('decimals')}{_cite(m)}")
    add(f"- **Total supply (API):** {fmt_num(token.get('total_supply'))} {symbol}{_cite(m)}")
    if token.get("coingecko_coin_id"):
        add(f"- **CoinGecko coin id:** `{token['coingecko_coin_id']}`{_cite(m)}")
    if token.get("image_url"):
        add(f"- **Logo:** {token['image_url']}")
    info = r.get("info")
    if info:
        mi = r["info_marker"]
        if info.get("description"):
            desc = info["description"]
            if len(desc) > 500:
                desc = desc[:500].rstrip() + "…"
            add(f"- **Description:** {desc}{_cite(mi)}")
        links = []
        for site in info.get("websites") or []:
            links.append(f"[website]({site})")
        if info.get("twitter"):
            links.append(f"[X/Twitter](https://x.com/{info['twitter']})")
        if info.get("telegram"):
            links.append(f"[Telegram](https://t.me/{info['telegram']})")
        if info.get("discord"):
            links.append(f"[Discord]({info['discord']})")
        if links:
            add(f"- **Links:** {' · '.join(links)}{_cite(mi)}")
        if info.get("gt_score") is not None:
            add(f"- **GeckoTerminal score:** {info['gt_score']:.0f}/100{_cite(mi)}")
    add("")

    # -- 2. Market snapshot -------------------------------------------------
    add("## 2. Market snapshot")
    add("")
    add(f"- **Price:** {fmt_price(token.get('price_usd'))}{_cite(m)}")
    change = token.get("price_change_24h_pct")
    change_marker = m
    if change is None and r.get("top_pool"):
        change = r["top_pool"].get("price_change_24h_pct")
        change_marker = r["pools_marker"]
    add(f"- **24h change:** {fmt_pct(change)}{_cite(change_marker)}")
    add(f"- **Market cap:** {fmt_usd(token.get('market_cap_usd'))}{_cite(m)}")
    add(f"- **Fully diluted valuation:** {fmt_usd(token.get('fdv_usd'))}{_cite(m)}")
    add(f"- **Total liquidity (all tracked pools):** {fmt_usd(token.get('total_reserve_in_usd'))}{_cite(m)}")
    add(f"- **24h volume (all tracked pools):** {fmt_usd(token.get('volume_24h_usd'))}{_cite(m)}")
    if token.get("holders_count"):
        add(f"- **Holder count (API):** {fmt_num(token['holders_count'])}{_cite(m)}")
    pool = r.get("top_pool")
    if pool:
        mp = r["pools_marker"]
        add("")
        add(f"**Top pool:** {pool.get('name') or short_addr(pool.get('address'))}"
            + (f" on {pool['dex']}" if pool.get("dex") else "") + _cite(mp))
        add(f"- **Pool address:** `{pool.get('address')}`")
        add(f"- **Pool liquidity:** {fmt_usd(pool.get('reserve_in_usd'))}{_cite(mp)}")
        add(f"- **Pool 24h volume:** {fmt_usd(pool.get('volume_24h_usd'))}{_cite(mp)}")
        if pool.get("buys_24h") is not None or pool.get("sells_24h") is not None:
            add(f"- **Pool 24h transactions:** {pool.get('buys_24h')} buys / "
                f"{pool.get('sells_24h')} sells{_cite(mp)}")
        if pool.get("pool_created_at"):
            add(f"- **Pool created:** {pool['pool_created_at'][:10]}{_cite(mp)}")
    add("")

    # -- 3. Price history -----------------------------------------------------
    add("## 3. Price history (daily OHLCV, top pool)")
    add("")
    summary = r.get("ohlcv_summary")
    candles = r.get("ohlcv") or []
    if summary:
        mo = r["ohlcv_marker"]
        add(f"- **Window:** {summary['days']} days{_cite(mo)}")
        add(f"- **Change over window:** {fmt_pct(summary['change_pct'])} "
            f"({fmt_price(summary['first_close'])} → {fmt_price(summary['last_close'])}){_cite(mo)}")
        add(f"- **Window high / low:** {fmt_price(summary['window_high'])} / "
            f"{fmt_price(summary['window_low'])}{_cite(mo)}")
        add(f"- **Average daily volume:** {fmt_usd(summary['avg_daily_volume_usd'])}{_cite(mo)}")
        if summary.get("max_daily_range_pct") is not None:
            add(f"- **Widest daily range:** {summary['max_daily_range_pct']:.1f}% of open{_cite(mo)}")
        add("")
        add("| Date | Close | Volume (USD) |")
        add("|---|---|---|")
        for c in candles[-7:]:
            day = datetime.fromtimestamp(c["timestamp"], tz=timezone.utc).strftime("%Y-%m-%d")
            add(f"| {day} | {fmt_price(c['close'])} | {fmt_usd(c['volume'])} |")
        add("")
    else:
        add("_No OHLCV data available for the top pool._")
        add("")

    # -- 4. On-chain mint inspection ------------------------------------------
    add("## 4. On-chain mint inspection (Solana RPC)")
    add("")
    mint = r.get("mint_info")
    if mint:
        mm = r["mint_marker"]
        auth = mint.get("mint_authority")
        add(f"- **Mint authority:** {'`' + auth + '` — STILL ACTIVE' if auth else 'none (revoked)'}{_cite(mm)}")
        freeze = mint.get("freeze_authority")
        add(f"- **Freeze authority:** {'`' + freeze + '` — PRESENT' if freeze else 'none'}{_cite(mm)}")
        add(f"- **Supply from mint account:** {fmt_num(mint.get('supply'))} {symbol} "
            f"(raw {fmt_num(mint.get('supply_raw'))}, {mint.get('decimals')} decimals){_cite(mm)}")
        if mint.get("owner_program"):
            add(f"- **Token program:** `{mint['owner_program']}`{_cite(mm)}")
    else:
        add("_Mint account could not be read (RPC unavailable)._")
    add("")

    # -- 5. Holder concentration ----------------------------------------------
    add("## 5. Holder concentration")
    add("")
    conc = r.get("concentration")
    if conc:
        mh = r["holders_marker"]
        add(f"- **Accounts sampled:** {conc['accounts_sampled']} largest token accounts{_cite(mh)}")
        add(f"- **Top 1 account:** {conc['top1_pct']:.2f}% of supply{_cite(mh)}")
        add(f"- **Top 5 accounts:** {conc['top5_pct']:.2f}% of supply{_cite(mh)}")
        add(f"- **Top 10 accounts:** {conc['top10_pct']:.2f}% of supply{_cite(mh)}")
        add(f"- **Top 20 accounts:** {conc['top20_pct']:.2f}% of supply{_cite(mh)}")
        add("")
        add("_Note: the largest token accounts include liquidity-pool vaults and "
            "exchange wallets, so concentration is an upper bound on individual "
            "holder control._")
    elif r.get("api_holders"):
        total_pct = sum(h["percentage"] or 0 for h in r["api_holders"][:10])
        add(f"- **Top 10 holders (API):** {total_pct:.2f}% of supply{_cite(r['api_holders_marker'])}")
    else:
        add("_Holder data unavailable._")
    if token.get("holders_top10_pct_api") is not None:
        add(f"- **Top 10 holders (CoinGecko distribution):** "
            f"{token['holders_top10_pct_api']:.2f}% of supply{_cite(m)}")
    add("")

    # -- 6. Recent trade activity ----------------------------------------------
    add("## 6. Recent trade activity (top pool)")
    add("")
    ts = r.get("trades_summary")
    if ts:
        mt = r["trades_marker"]
        add(f"- **Trades sampled:** {ts['count']} most recent{_cite(mt)}")
        add(f"- **Buys / sells:** {ts['buys']} / {ts['sells']}{_cite(mt)}")
        add(f"- **Sampled volume:** {fmt_usd(ts['total_volume_usd'])}{_cite(mt)}")
        add(f"- **Largest single trade:** {fmt_usd(ts['largest_trade_usd'])}{_cite(mt)}")
        add(f"- **Most recent trade:** {iso_to_human(ts['latest_timestamp'])}{_cite(mt)}")
    else:
        add("_No recent trades returned for the top pool._")
    add("")

    # -- 7. Risk flags ----------------------------------------------------------
    add("## 7. Risk flags")
    add("")
    icons = {"high": "🔴 HIGH", "medium": "🟠 MEDIUM", "low": "🟡 LOW"}
    if r["flags"]:
        for flag in r["flags"]:
            add(f"- **{icons[flag.severity]} — {flag.title}.** {flag.detail}")
    else:
        add("- No risk flags triggered by the measured checks.")
    if r["positives"]:
        add("")
        add("**Positives:**")
        for p in r["positives"]:
            add(f"- ✅ {p}")
    add("")

    if r.get("gaps"):
        add("## Data gaps")
        add("")
        for gap in r["gaps"]:
            add(f"- {gap}")
        add("")

    # -- Sources ------------------------------------------------------------------
    add("## Sources")
    add("")
    add(r["sources"].render_table())
    add("")
    add("---")
    add("_Generated by TailCheck. Market data: CoinGecko API / GeckoTerminal. "
        "On-chain data: Solana JSON-RPC. This memo is a research aid, not "
        "financial advice._")
    add("")
    return "\n".join(lines)
