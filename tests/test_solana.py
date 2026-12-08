"""Solana mint-account parsing and holder-concentration math (no network)."""

import base64
import struct

from conftest import load_fixture

from tailcheck.risk import holder_concentration
from tailcheck.solana import (b58encode, normalize_largest_accounts,
                              parse_mint_account)

BONK_SUPPLY = 87_994_262_192_036.7


def _mint_bytes(mint_auth: bytes | None, freeze_auth: bytes | None,
                supply: int, decimals: int) -> bytes:
    data = bytearray(82)
    if mint_auth:
        struct.pack_into("<I", data, 0, 1)
        data[4:36] = mint_auth
    struct.pack_into("<Q", data, 36, supply)
    data[44] = decimals
    data[45] = 1
    if freeze_auth:
        struct.pack_into("<I", data, 46, 1)
        data[50:82] = freeze_auth
    return bytes(data)


def test_b58encode_known_vectors():
    assert b58encode(b"") == ""
    assert b58encode(b"\x00\x00\x01") == "112"
    assert b58encode(bytes(32)) == "11111111111111111111111111111111"


def test_parse_bonk_mint_from_recorded_account():
    raw = load_fixture("mint_account.json")
    data = base64.b64decode(raw["result"]["value"]["data"][0])
    parsed = parse_mint_account(data)
    assert parsed["mint_authority"] is None
    assert parsed["freeze_authority"] is None
    assert parsed["decimals"] == 5
    assert abs(parsed["supply"] - BONK_SUPPLY) / BONK_SUPPLY < 0.001


def test_parse_mint_with_active_authorities():
    auth = bytes(range(32))
    parsed = parse_mint_account(_mint_bytes(auth, auth, 1_000_000, 6))
    assert parsed["mint_authority"] == b58encode(auth)
    assert parsed["freeze_authority"] == b58encode(auth)
    assert parsed["supply"] == 1.0
    assert parsed["decimals"] == 6


def test_parse_mint_too_short_raises():
    try:
        parse_mint_account(b"\x00" * 10)
    except ValueError:
        return
    raise AssertionError("expected ValueError for short mint data")


def test_largest_accounts_and_concentration():
    holders = normalize_largest_accounts(load_fixture("largest_accounts.json"), 5)
    assert len(holders) == 20
    conc = holder_concentration(holders, BONK_SUPPLY)
    assert conc is not None
    assert conc["accounts_sampled"] == 20
    assert abs(conc["top10_pct"] - 2.949) < 0.01
    assert conc["top20_pct"] > conc["top10_pct"] > conc["top1_pct"] > 0


def test_concentration_handles_missing_data():
    assert holder_concentration([], 1000.0) is None
    assert holder_concentration([{"address": "x", "amount": 5.0}], None) is None
