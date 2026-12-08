"""Risk-flag logic: thresholds, authorities, and the verdict summary."""

from tailcheck.risk import (evaluate_risks, ohlcv_summary, trades_summary,
                            verdict)

CLEAN_TOKEN = {
    "name": "CleanCoin", "symbol": "CLN", "decimals": 6,
    "total_supply": 1_000_000_000.0, "price_usd": 0.5,
    "market_cap_usd": 50_000_000.0, "fdv_usd": 50_000_000.0,
    "total_reserve_in_usd": 2_500_000.0, "volume_24h_usd": 400_000.0,
    "price_change_24h_pct": 1.2, "holders_count": 12_000,
    "holders_top10_pct_api": None, "coingecko_coin_id": "cleancoin",
    "image_url": None,
}


def _report(**overrides):
    report = {
        "token": dict(CLEAN_TOKEN),
        "mint_info": {"mint_authority": None, "freeze_authority": None,
                      "supply": 1_000_000_000.0, "supply_raw": 10 ** 15,
                      "decimals": 6},
        "concentration": {"accounts_sampled": 20, "top1_pct": 2.0,
                          "top5_pct": 6.0, "top10_pct": 10.0, "top20_pct": 16.0},
        "top_pool": {"reserve_in_usd": 2_000_000.0, "price_change_24h_pct": 1.2},
        "ohlcv_summary": {"days": 30, "change_pct": 4.0, "max_daily_range_pct": 9.0,
                          "avg_daily_volume_usd": 300_000.0, "first_close": 0.48,
                          "last_close": 0.5, "window_high": 0.55, "window_low": 0.44},
        "trades_summary": {"count": 120, "buys": 70, "sells": 50,
                           "total_volume_usd": 90_000.0, "largest_trade_usd": 4_000.0,
                           "latest_timestamp": "2026-12-08T00:00:00Z"},
    }
    report.update(overrides)
    return report


def test_clean_token_has_no_flags_and_positives():
    flags, positives = evaluate_risks(_report())
    assert flags == []
    assert any("Mint authority is revoked" in p for p in positives)
    assert any("No freeze authority" in p for p in positives)
    level, text = verdict(flags, positives, CLEAN_TOKEN)
    assert level.startswith("LOW RISK")
    assert "passes every check" in text


def test_active_mint_and_freeze_authorities_are_high_flags():
    report = _report(mint_info={"mint_authority": "Auth111", "freeze_authority": "Frz222",
                                "supply": 1_000_000_000.0, "supply_raw": 10 ** 15,
                                "decimals": 6})
    flags, positives = evaluate_risks(report)
    titles = [f.title for f in flags if f.severity == "high"]
    assert "Mint authority is still active" in titles
    assert "Freeze authority is present" in titles
    level, _ = verdict(flags, positives, report["token"])
    assert level == "HIGH RISK"


def test_extreme_concentration_flags():
    report = _report(concentration={"accounts_sampled": 20, "top1_pct": 25.0,
                                    "top5_pct": 48.0, "top10_pct": 62.0,
                                    "top20_pct": 75.0})
    flags, _ = evaluate_risks(report)
    titles = {f.title for f in flags}
    assert "Extreme holder concentration" in titles
    assert "Single dominant holder" in titles


def test_medium_concentration_flag():
    report = _report(concentration={"accounts_sampled": 20, "top1_pct": 8.0,
                                    "top5_pct": 20.0, "top10_pct": 35.0,
                                    "top20_pct": 44.0})
    flags, _ = evaluate_risks(report)
    medium = [f for f in flags if f.severity == "medium"]
    assert any(f.title == "High holder concentration" for f in medium)


def test_thin_liquidity_and_volatility_flags():
    token = dict(CLEAN_TOKEN, total_reserve_in_usd=7_500.0,
                 price_change_24h_pct=-64.0, market_cap_usd=80_000.0)
    flags, _ = evaluate_risks(_report(token=token))
    titles = {f.title for f in flags}
    assert "Critically thin liquidity" in titles
    assert "Extreme 24h volatility" in titles
    assert "Micro-cap token" in titles


def test_no_trades_flag():
    report = _report(trades_summary={"count": 0, "buys": 0, "sells": 0,
                                     "total_volume_usd": 0.0,
                                     "largest_trade_usd": None,
                                     "latest_timestamp": None})
    flags, _ = evaluate_risks(report)
    assert any(f.title == "No recent trades in the top pool" for f in flags)


def test_supply_mismatch_flag():
    report = _report(mint_info={"mint_authority": None, "freeze_authority": None,
                                "supply": 900_000_000.0, "supply_raw": 9 * 10 ** 14,
                                "decimals": 6})
    flags, _ = evaluate_risks(report)
    assert any(f.title.startswith("Supply mismatch") for f in flags)


def test_ohlcv_and_trades_summaries():
    candles = [
        {"timestamp": 1, "open": 10.0, "high": 12.0, "low": 9.0, "close": 11.0, "volume": 100.0},
        {"timestamp": 2, "open": 11.0, "high": 13.0, "low": 10.0, "close": 12.0, "volume": 300.0},
    ]
    s = ohlcv_summary(candles)
    assert s["days"] == 2
    assert abs(s["change_pct"] - (100.0 / 11.0)) < 1e-9  # closes 11 -> 12
    assert s["avg_daily_volume_usd"] == 200.0
    assert ohlcv_summary([]) is None

    trades = [
        {"kind": "buy", "volume_usd": 50.0, "timestamp": "2026-12-08T01:00:00Z"},
        {"kind": "sell", "volume_usd": 150.0, "timestamp": "2026-12-08T02:00:00Z"},
    ]
    ts = trades_summary(trades)
    assert ts["count"] == 2 and ts["buys"] == 1 and ts["sells"] == 1
    assert ts["largest_trade_usd"] == 150.0
    assert ts["latest_timestamp"] == "2026-12-08T02:00:00Z"
    assert trades_summary([]) is None
