"""CoinGecko / GeckoTerminal onchain API client.

Primary source: the CoinGecko API onchain endpoints
(``/onchain/networks/solana/...``). When no API key is configured, the same
data family is served by the GeckoTerminal public API
(``https://api.geckoterminal.com/api/v2/networks/solana/...``), whose
JSON:API response shapes mirror the CoinGecko onchain endpoints — so one
set of normalizers serves both. A third transport runs the same CoinGecko
endpoints through the Muse ``custom.coingecko`` connector helper when
``TAILCHECK_VIA_CONNECTOR=1`` (the helper holds the Analyst key, this
process never sees it). The active provider is always labelled in the
generated memo.

All responses are normalized into plain dicts; every normalizer is a pure
function of the raw JSON so it can be unit-tested against recorded fixtures.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import time
import urllib.parse

import requests

from .config import Config
from .sources import SourceLog


class TailCheckError(Exception):
    """User-facing error with a clear, actionable message."""


def http_get_json(url: str, headers: dict, params: dict | None = None,
                  max_attempts: int = 4, timeout: int = 30) -> dict:
    """GET JSON with exponential backoff on 429 / 5xx and clear errors."""
    last_exc: Exception | None = None
    for attempt in range(max_attempts):
        try:
            resp = requests.get(url, headers=headers, params=params, timeout=timeout)
        except requests.RequestException as exc:  # network error: retry
            last_exc = exc
            time.sleep(2 ** attempt)
            continue
        if resp.status_code == 200:
            return resp.json()
        if resp.status_code in (429, 500, 502, 503, 504):
            retry_after = resp.headers.get("Retry-After")
            delay = float(retry_after) if retry_after else 2 ** attempt * 2.0
            time.sleep(min(delay, 30))
            last_exc = TailCheckError(f"HTTP {resp.status_code} from {url}")
            continue
        if resp.status_code in (401, 403):
            raise TailCheckError(
                f"HTTP {resp.status_code} from {url} — the API key was rejected. "
                "Check COINGECKO_API_KEY / COINGECKO_PRO_API in your .env, "
                "or unset the key to use the no-key GeckoTerminal fallback."
            )
        if resp.status_code == 404:
            raise TailCheckError(
                f"HTTP 404 from {url} — token or pool not found on Solana. "
                "Check that the mint address is correct."
            )
        raise TailCheckError(f"HTTP {resp.status_code} from {url}: {resp.text[:200]}")
    raise TailCheckError(
        f"Request to {url} failed after {max_attempts} attempts "
        f"(rate limit or network). Last error: {last_exc}. Try again shortly."
    )


CONNECTOR_HELPER_DEFAULT = os.path.expanduser(
    "~/workspace/custom-connectors/custom.coingecko/bin/coingecko.py")


def connector_get_json(url: str, params: dict | None = None,
                       max_attempts: int = 3, timeout: int = 120) -> dict:
    """GET JSON through the Muse ``custom.coingecko`` connector helper.

    The helper attaches the registered Analyst API key itself (as a
    surrogate that the platform swaps for the real key on the way out), so
    no credential ever appears in this process, in the subprocess arguments
    or in the environment — only the URL is passed. The helper prints the
    JSON body on stdout and reports HTTP errors on stderr with exit code 1.
    The helper path can be overridden with TAILCHECK_COINGECKO_HELPER.
    """
    if params:
        url = f"{url}?{urllib.parse.urlencode(params)}"
    helper = os.environ.get("TAILCHECK_COINGECKO_HELPER") or CONNECTOR_HELPER_DEFAULT
    last_error = ""
    for attempt in range(max_attempts):
        try:
            proc = subprocess.run(
                [sys.executable, helper, "GET", url],
                capture_output=True, text=True, timeout=timeout,
            )
        except subprocess.TimeoutExpired:
            last_error = f"connector helper timed out after {timeout}s"
            time.sleep(2 ** attempt)
            continue
        if proc.returncode == 0:
            try:
                return json.loads(proc.stdout)
            except json.JSONDecodeError as exc:
                raise TailCheckError(
                    f"connector helper returned invalid JSON for {url}: {exc}")
        last_error = (proc.stderr or "").strip()
        if "HTTP 429" in last_error or any(
                f"HTTP {code}" in last_error for code in (500, 502, 503, 504)):
            time.sleep(min(2 ** attempt * 2.0, 30))
            continue
        break
    raise TailCheckError(
        f"connector request failed for {url}: {last_error[:300]}")


def _f(value) -> float | None:
    """Best-effort float conversion; None when missing/unparseable."""
    try:
        if value is None:
            return None
        return float(value)
    except (TypeError, ValueError):
        return None


# --------------------------------------------------------------------------
# Normalizers (pure functions over raw API JSON — unit-tested with fixtures)
# --------------------------------------------------------------------------

def normalize_token(raw: dict) -> dict:
    attrs = (raw.get("data") or {}).get("attributes") or {}
    change = attrs.get("price_change_percentage") or {}
    holders = attrs.get("holders") or {}
    distribution = holders.get("distribution_percentage") or {}
    volume = attrs.get("volume_usd") or {}
    return {
        "address": attrs.get("address"),
        "name": attrs.get("name"),
        "symbol": attrs.get("symbol"),
        "decimals": attrs.get("decimals"),
        "image_url": attrs.get("image_url"),
        "coingecko_coin_id": attrs.get("coingecko_coin_id"),
        "total_supply": _f(attrs.get("normalized_total_supply")) or _f(attrs.get("total_supply")),
        "price_usd": _f(attrs.get("price_usd")),
        "market_cap_usd": _f(attrs.get("market_cap_usd")),
        "fdv_usd": _f(attrs.get("fdv_usd")),
        "total_reserve_in_usd": _f(attrs.get("total_reserve_in_usd")),
        "volume_24h_usd": _f(volume.get("h24")) if volume else None,
        "price_change_24h_pct": _f(change.get("h24")),
        "holders_count": holders.get("count"),
        "holders_top10_pct_api": _f(distribution.get("top_10")),
    }


def normalize_token_info(raw: dict) -> dict:
    attrs = (raw.get("data") or {}).get("attributes") or {}
    return {
        "description": (attrs.get("description") or "").strip() or None,
        "websites": attrs.get("websites") or [],
        "twitter": attrs.get("twitter_handle"),
        "telegram": attrs.get("telegram_handle"),
        "discord": attrs.get("discord_url"),
        "gt_score": _f(attrs.get("gt_score")),
    }


def normalize_pools(raw: dict) -> list[dict]:
    pools = []
    for item in raw.get("data") or []:
        attrs = item.get("attributes") or {}
        change = attrs.get("price_change_percentage") or {}
        volume = attrs.get("volume_usd") or {}
        txns = (attrs.get("transactions") or {}).get("h24") or {}
        pools.append({
            "address": attrs.get("address"),
            "name": attrs.get("name"),
            "dex": None,  # filled from relationships by the client when present
            "reserve_in_usd": _f(attrs.get("reserve_in_usd")),
            "base_token_price_usd": _f(attrs.get("base_token_price_usd")),
            "volume_24h_usd": _f(volume.get("h24")),
            "price_change_24h_pct": _f(change.get("h24")),
            "buys_24h": txns.get("buys"),
            "sells_24h": txns.get("sells"),
            "pool_created_at": attrs.get("pool_created_at"),
        })
    # Attach DEX ids from the included relationships block when available.
    included = {(inc.get("type"), inc.get("id")): (inc.get("attributes") or {})
                for inc in raw.get("included") or []}
    for pool, item in zip(pools, raw.get("data") or []):
        dex_id = (((item.get("relationships") or {}).get("dex") or {}).get("data") or {}).get("id")
        if dex_id:
            pool["dex"] = dex_id.split("_", 1)[-1] if "_" in dex_id else dex_id
    return pools


def normalize_ohlcv(raw: dict) -> list[dict]:
    attrs = (raw.get("data") or {}).get("attributes") or {}
    candles = []
    for row in attrs.get("ohlcv_list") or []:
        if len(row) < 6:
            continue
        candles.append({
            "timestamp": int(row[0]),
            "open": _f(row[1]), "high": _f(row[2]), "low": _f(row[3]),
            "close": _f(row[4]), "volume": _f(row[5]),
        })
    candles.sort(key=lambda c: c["timestamp"])
    return candles


def normalize_trades(raw: dict) -> list[dict]:
    trades = []
    for item in raw.get("data") or []:
        attrs = item.get("attributes") or {}
        trades.append({
            "timestamp": attrs.get("block_timestamp"),
            "kind": attrs.get("kind"),
            "volume_usd": _f(attrs.get("volume_in_usd")),
            "price_usd": _f(attrs.get("price_to_in_usd_usd"))
            or _f(attrs.get("price_from_in_usd_usd")),
            "tx_hash": attrs.get("tx_hash"),
        })
    return trades


def normalize_top_holders(raw: dict) -> list[dict]:
    attrs = (raw.get("data") or {}).get("attributes") or {}
    holders = []
    for h in attrs.get("holders") or []:
        holders.append({
            "address": h.get("address"),
            "amount": _f(h.get("amount")),
            "percentage": _f(h.get("percentage")),
        })
    return holders


# --------------------------------------------------------------------------
# Client
# --------------------------------------------------------------------------

class MarketDataClient:
    """Fetches token market data and records provenance for each call."""

    def __init__(self, config: Config, sources: SourceLog):
        self.config = config
        self.sources = sources

    def _url(self, path: str) -> str:
        return f"{self.config.api_base}{self.config.api_prefix}{path}"

    def _get(self, label: str, path: str, params: dict | None = None) -> tuple[dict, str]:
        url = self._url(path)
        if self.config.via_connector:
            raw = connector_get_json(url, params=params)
        else:
            raw = http_get_json(url, self.config.api_headers, params=params)
        marker = self.sources.add(label, f"GET {path}")
        return raw, marker

    # -- endpoints --------------------------------------------------------

    def fetch_token(self, mint: str) -> tuple[dict, str]:
        raw, marker = self._get("Token market data", f"/networks/solana/tokens/{mint}")
        return normalize_token(raw), marker

    def fetch_token_info(self, mint: str) -> tuple[dict | None, str | None]:
        try:
            raw, marker = self._get("Token info", f"/networks/solana/tokens/{mint}/info")
        except TailCheckError:
            return None, None  # info is best-effort; the memo notes its absence
        return normalize_token_info(raw), marker

    def fetch_top_pools(self, mint: str) -> tuple[list[dict], str]:
        # CoinGecko serves /top_pools; the GeckoTerminal public API serves the
        # same data (liquidity-sorted) at /pools. Try both, in that order.
        try:
            raw, marker = self._get(
                "Top liquidity pools", f"/networks/solana/tokens/{mint}/top_pools",
                params={"include": "dex"},
            )
        except TailCheckError:
            raw, marker = self._get(
                "Top liquidity pools", f"/networks/solana/tokens/{mint}/pools",
                params={"include": "dex"},
            )
        return normalize_pools(raw), marker

    def fetch_ohlcv(self, pool_address: str, days: int = 30) -> tuple[list[dict], str]:
        raw, marker = self._get(
            "Pool OHLCV (daily)",
            f"/networks/solana/pools/{pool_address}/ohlcv/day",
            params={"aggregate": 1, "limit": days},
        )
        return normalize_ohlcv(raw), marker

    def fetch_trades(self, pool_address: str) -> tuple[list[dict], str]:
        raw, marker = self._get(
            "Recent pool trades", f"/networks/solana/pools/{pool_address}/trades"
        )
        return normalize_trades(raw), marker

    def fetch_top_holders(self, mint: str) -> tuple[list[dict] | None, str | None]:
        """CoinGecko top-holders endpoint (plan-dependent; None if unavailable)."""
        if not (self.config.coingecko_api_key or self.config.via_connector):
            return None, None
        try:
            raw, marker = self._get(
                "Top holders (API)", f"/networks/solana/tokens/{mint}/top_holders"
            )
        except TailCheckError:
            return None, None
        holders = normalize_top_holders(raw)
        return (holders, marker) if holders else (None, None)
