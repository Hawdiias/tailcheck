"""Configuration from environment variables (and a local .env file).

No API key is ever hardcoded. A tiny .env reader is included so the tool
needs no extra dependency beyond ``requests``.
"""

from __future__ import annotations

import os
from dataclasses import dataclass


def _load_dotenv(path: str = ".env") -> None:
    """Load KEY=VALUE pairs from .env into os.environ (without overriding)."""
    try:
        with open(path, encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                key, _, value = line.partition("=")
                os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))
    except FileNotFoundError:
        pass


@dataclass
class Config:
    coingecko_api_key: str | None
    coingecko_pro: bool
    solana_rpc_url: str
    via_connector: bool = False

    @property
    def provider(self) -> str:
        """Active market-data provider label, shown in every memo."""
        if self.via_connector:
            return "CoinGecko API (Analyst plan, via Muse connector custom.coingecko)"
        if self.coingecko_api_key:
            return "CoinGecko API (Pro)" if self.coingecko_pro else "CoinGecko API (Demo)"
        return "GeckoTerminal public API (CoinGecko onchain data, no-key fallback)"

    @property
    def api_base(self) -> str:
        if self.via_connector:
            return "https://pro-api.coingecko.com/api/v3"
        if self.coingecko_api_key and self.coingecko_pro:
            return "https://pro-api.coingecko.com/api/v3"
        if self.coingecko_api_key:
            return "https://api.coingecko.com/api/v3"
        return "https://api.geckoterminal.com/api/v2"

    @property
    def api_prefix(self) -> str:
        """CoinGecko serves onchain data under /onchain; GeckoTerminal at root."""
        return "/onchain" if (self.coingecko_api_key or self.via_connector) else ""

    @property
    def api_headers(self) -> dict:
        headers = {"Accept": "application/json"}
        if self.coingecko_api_key:
            if self.coingecko_pro:
                headers["x-cg-pro-api-key"] = self.coingecko_api_key
            else:
                headers["x-cg-demo-api-key"] = self.coingecko_api_key
        return headers


def load_config() -> Config:
    _load_dotenv()
    key = os.environ.get("COINGECKO_API_KEY") or None
    pro = os.environ.get("COINGECKO_PRO_API", "0").strip() in ("1", "true", "True")
    rpc = os.environ.get("SOLANA_RPC_URL") or "https://api.mainnet-beta.solana.com"
    via_connector = os.environ.get("TAILCHECK_VIA_CONNECTOR", "0").strip() in (
        "1", "true", "True")
    return Config(coingecko_api_key=key, coingecko_pro=pro, solana_rpc_url=rpc,
                  via_connector=via_connector)
