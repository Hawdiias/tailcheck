"""Connector transport tests (stubbed helper subprocess, no network).

When TAILCHECK_VIA_CONNECTOR=1, TailCheck fetches CoinGecko endpoints by
invoking the Muse custom.coingecko connector helper as a subprocess.
The helper holds the API key — these tests assert that only the URL is
ever passed to it, and that its JSON stdout / error stderr are handled.
"""

import json

import pytest
from conftest import load_fixture

from tailcheck import client as client_module
from tailcheck.client import MarketDataClient, TailCheckError, connector_get_json
from tailcheck.config import Config, load_config
from tailcheck.sources import SourceLog

BONK = "DezXAZ8z7PnrnRJjz3wXBoRgixCa6xjnB7YaB1pPB263"


class _FakeProc:
    def __init__(self, returncode=0, stdout="", stderr=""):
        self.returncode = returncode
        self.stdout = stdout
        self.stderr = stderr


def _connector_config() -> Config:
    return Config(coingecko_api_key=None, coingecko_pro=False,
                  solana_rpc_url="https://api.mainnet-beta.solana.com",
                  via_connector=True)


def test_config_via_connector(monkeypatch):
    monkeypatch.delenv("COINGECKO_API_KEY", raising=False)
    monkeypatch.setenv("TAILCHECK_VIA_CONNECTOR", "1")
    config = load_config()
    assert config.via_connector is True
    assert config.api_base == "https://pro-api.coingecko.com/api/v3"
    assert config.api_prefix == "/onchain"
    assert "Analyst" in config.provider and "connector" in config.provider


def test_connector_fetch_token_passes_only_the_url(monkeypatch):
    calls = []

    def fake_run(argv, **kwargs):
        calls.append(argv)
        return _FakeProc(stdout=json.dumps(load_fixture("token.json")))

    monkeypatch.setattr(client_module.subprocess, "run", fake_run)
    client = MarketDataClient(_connector_config(), SourceLog())
    token, marker = client.fetch_token(BONK)

    assert token["name"] == "Bonk"
    assert marker == "S1"
    assert len(calls) == 1
    argv = calls[0]
    assert argv[1].endswith("custom.coingecko/bin/coingecko.py")
    assert argv[2] == "GET"
    assert argv[3] == (
        "https://pro-api.coingecko.com/api/v3/onchain"
        f"/networks/solana/tokens/{BONK}")
    assert not any("key" in part.lower() for part in argv)


def test_connector_top_holders(monkeypatch):
    raw = {"data": {"attributes": {"holders": [
        {"address": "A1", "amount": "100.0", "percentage": "10.5"},
        {"address": "A2", "amount": "50.0", "percentage": "5.25"},
    ]}}}

    def fake_run(argv, **kwargs):
        assert argv[3].endswith("/top_holders")
        return _FakeProc(stdout=json.dumps(raw))

    monkeypatch.setattr(client_module.subprocess, "run", fake_run)
    client = MarketDataClient(_connector_config(), SourceLog())
    holders, marker = client.fetch_top_holders(BONK)
    assert holders is not None and len(holders) == 2
    assert holders[0]["percentage"] == 10.5
    assert marker == "S1"


def test_connector_http_error_raises(monkeypatch):
    def fake_run(argv, **kwargs):
        return _FakeProc(returncode=1, stderr="HTTP 401 from https://x: bad key")

    monkeypatch.setattr(client_module.subprocess, "run", fake_run)
    with pytest.raises(TailCheckError, match="401"):
        connector_get_json("https://pro-api.coingecko.com/api/v3/ping")
