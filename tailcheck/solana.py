"""Direct Solana JSON-RPC reads — TailCheck's on-chain integration.

Two reads matter for due diligence and neither needs an API key:

* ``getAccountInfo`` on the mint account, parsed byte-by-byte per the
  SPL Token mint layout, reveals whether a **mint authority** (someone can
  print more supply) or a **freeze authority** (someone can freeze holder
  accounts) is still set.
* ``getTokenLargestAccounts`` returns the 20 largest token accounts, from
  which holder concentration is computed against the mint's total supply.
"""

from __future__ import annotations

import base64
import time

import requests

from .sources import SourceLog

_B58_ALPHABET = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"


def b58encode(data: bytes) -> str:
    """Minimal base58 encoder (no extra dependency)."""
    if not data:
        return ""
    zeros = len(data) - len(data.lstrip(b"\x00"))
    num = int.from_bytes(data, "big")
    chars = []
    while num > 0:
        num, rem = divmod(num, 58)
        chars.append(_B58_ALPHABET[rem])
    return "1" * zeros + "".join(reversed(chars))


def parse_mint_account(data: bytes) -> dict:
    """Parse an SPL Token mint account (82 bytes, Tokenkeg layout).

    Layout: mint_authority COption<Pubkey> (4 + 32), supply u64 (8),
    decimals u8 (1), is_initialized bool (1), freeze_authority
    COption<Pubkey> (4 + 32).
    """
    if len(data) < 82:
        raise ValueError(f"mint account data too short: {len(data)} bytes")
    mint_auth_option = int.from_bytes(data[0:4], "little")
    mint_authority = b58encode(data[4:36]) if mint_auth_option == 1 else None
    supply_raw = int.from_bytes(data[36:44], "little")
    decimals = data[44]
    freeze_option = int.from_bytes(data[46:50], "little")
    freeze_authority = b58encode(data[50:82]) if freeze_option == 1 else None
    return {
        "mint_authority": mint_authority,
        "freeze_authority": freeze_authority,
        "supply_raw": supply_raw,
        "decimals": decimals,
        "supply": supply_raw / (10 ** decimals) if decimals is not None else float(supply_raw),
    }


def normalize_largest_accounts(raw: dict, decimals: int) -> list[dict]:
    """Normalize a getTokenLargestAccounts result into holder rows."""
    value = ((raw.get("result") or {}).get("value")) or []
    holders = []
    for entry in value:
        ui = entry.get("uiAmount")
        if ui is None:
            try:
                ui = int(entry.get("amount", 0)) / (10 ** decimals)
            except (TypeError, ValueError):
                ui = None
        holders.append({"address": entry.get("address"), "amount": ui})
    return holders


class SolanaRPC:
    def __init__(self, rpc_url: str, sources: SourceLog):
        self.rpc_url = rpc_url
        self.sources = sources
        self._id = 0

    # JSON-RPC error codes that mean "slow down", not "bad request".
    _RETRYABLE_RPC_CODES = {429, -32029, -32429}

    def _call(self, method: str, params: list, patient: bool = False) -> dict:
        delays = [3, 6, 12, 24, 30] if patient else [1, 2, 4]
        last_error: str = "no response"
        for attempt in range(len(delays) + 1):
            self._id += 1
            payload = {"jsonrpc": "2.0", "id": self._id, "method": method, "params": params}
            try:
                resp = requests.post(self.rpc_url, json=payload, timeout=30)
            except requests.RequestException as exc:
                last_error = str(exc)
                if attempt < len(delays):
                    time.sleep(delays[attempt])
                continue
            if resp.status_code == 429 or resp.status_code >= 500:
                last_error = f"HTTP {resp.status_code}"
                if attempt < len(delays):
                    time.sleep(delays[attempt])
                continue
            resp.raise_for_status()
            body = resp.json()
            if "error" in body:
                err = body["error"]
                code = err.get("code") if isinstance(err, dict) else None
                if code in self._RETRYABLE_RPC_CODES and attempt < len(delays):
                    # The public cluster API rate-limits heavy methods such as
                    # getTokenLargestAccounts per-IP; back off and retry.
                    last_error = f"RPC error {code}: {err.get('message')}"
                    time.sleep(delays[attempt])
                    continue
                raise ValueError(f"Solana RPC {method} error: {err}")
            return body
        raise ValueError(
            f"Solana RPC {method} failed after retries ({last_error}). "
            "The public cluster API rate-limits this method — set "
            "SOLANA_RPC_URL to an endpoint with a higher limit."
        )

    def fetch_mint_account(self, mint: str) -> tuple[dict, str]:
        raw = self._call("getAccountInfo", [mint, {"encoding": "base64"}])
        marker = self.sources.add("Solana mint account", f"RPC getAccountInfo({mint})")
        value = (raw.get("result") or {}).get("value")
        if not value or not value.get("data"):
            raise ValueError(f"mint account not found on Solana: {mint}")
        data = base64.b64decode(value["data"][0])
        parsed = parse_mint_account(data)
        parsed["owner_program"] = value.get("owner")
        return parsed, marker

    def fetch_largest_accounts(self, mint: str, decimals: int) -> tuple[list[dict], str]:
        raw = self._call("getTokenLargestAccounts", [mint], patient=True)
        marker = self.sources.add(
            "Largest token accounts", f"RPC getTokenLargestAccounts({mint})"
        )
        return normalize_largest_accounts(raw, decimals), marker
