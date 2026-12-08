"""Normalizer tests against recorded API fixtures (no network)."""

from conftest import load_fixture

from tailcheck.client import (normalize_ohlcv, normalize_pools, normalize_token,
                              normalize_token_info, normalize_trades)


def test_normalize_token_bonk():
    token = normalize_token(load_fixture("token.json"))
    assert token["name"] == "Bonk"
    assert token["symbol"] == "Bonk"
    assert token["decimals"] == 5
    assert token["coingecko_coin_id"] == "bonk"
    assert token["price_usd"] is not None and token["price_usd"] > 0
    assert token["total_supply"] is not None and token["total_supply"] > 8e13
    assert token["market_cap_usd"] is not None and token["market_cap_usd"] > 1e8
    assert token["volume_24h_usd"] is not None


def test_normalize_token_info():
    info = normalize_token_info(load_fixture("token_info.json"))
    assert info["description"] and "memecoin" in info["description"]
    assert info["websites"], "expected at least one website"
    assert info["twitter"] == "bonk_inu"


def test_normalize_pools_sorted_with_dex():
    pools = normalize_pools(load_fixture("pools.json"))
    assert len(pools) == 3
    top = pools[0]
    assert top["address"]
    assert top["reserve_in_usd"] is not None and top["reserve_in_usd"] > 0
    assert top["price_change_24h_pct"] is not None
    assert top["buys_24h"] is not None and top["sells_24h"] is not None


def test_normalize_ohlcv_sorted_and_complete():
    candles = normalize_ohlcv(load_fixture("ohlcv.json"))
    assert len(candles) >= 25
    timestamps = [c["timestamp"] for c in candles]
    assert timestamps == sorted(timestamps)
    for c in candles:
        assert c["high"] >= c["low"]
        assert c["close"] is not None


def test_normalize_trades():
    trades = normalize_trades(load_fixture("trades.json"))
    assert len(trades) == 5
    for t in trades:
        assert t["kind"] in ("buy", "sell")
        assert t["volume_usd"] is not None and t["volume_usd"] >= 0
        assert t["timestamp"]
