#!/usr/bin/env python3
"""Deploy Durabilis contracts to BNB Smart Chain Testnet only.

Dry-run by default. Broadcasting requires --broadcast and a testnet-only
DEPLOYER_PRIVATE_KEY. The script hard-rejects every chain ID except 97.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
import urllib.request
from pathlib import Path

from eth_abi import decode, encode
from eth_account import Account
from eth_utils import keccak, to_checksum_address

ROOT = Path(__file__).resolve().parents[1]
ARTIFACTS = ROOT / "contracts" / "build" / "contracts.json"
CHAIN_ID = 97
PRESALE_ALLOCATION = 300_000_000 * 10**18


class Rpc:
    def __init__(self, url: str):
        self.url = url
        self.counter = 0

    def call(self, method: str, params=None):
        self.counter += 1
        payload = json.dumps({
            "jsonrpc": "2.0", "id": self.counter,
            "method": method, "params": params or [],
        }).encode()
        request = urllib.request.Request(
            self.url, data=payload,
            headers={"Content-Type": "application/json"},
        )
        with urllib.request.urlopen(request, timeout=30) as response:
            result = json.loads(response.read())
        if result.get("error"):
            raise RuntimeError(f"RPC {method} failed: {result['error']}")
        return result["result"]


def selector(signature: str) -> bytes:
    return keccak(text=signature)[:4]


def load_artifacts():
    if not ARTIFACTS.is_file():
        raise SystemExit("Missing contracts/build/contracts.json. Run npm install and python scripts/compile_contracts.py first.")
    return json.loads(ARTIFACTS.read_text(encoding="utf-8"))


def wait_receipt(rpc: Rpc, tx_hash: str, timeout: int = 180):
    deadline = time.time() + timeout
    while time.time() < deadline:
        receipt = rpc.call("eth_getTransactionReceipt", [tx_hash])
        if receipt:
            if int(receipt["status"], 16) != 1:
                raise RuntimeError(f"Transaction reverted: {tx_hash}")
            return receipt
        time.sleep(3)
    raise TimeoutError(f"Timed out waiting for transaction {tx_hash}")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--broadcast", action="store_true",
                        help="Sign and send transactions. Without this flag, print a dry-run plan only.")
    args = parser.parse_args()

    rpc_url = os.environ.get("BSC_TESTNET_RPC_URL", "").strip()
    if not rpc_url.startswith("https://"):
        raise SystemExit("Set BSC_TESTNET_RPC_URL to an HTTPS BNB Chain Testnet RPC endpoint.")
    rpc = Rpc(rpc_url)
    actual_chain = int(rpc.call("eth_chainId"), 16)
    if actual_chain != CHAIN_ID:
        raise SystemExit(f"Wrong network: RPC chain ID is {actual_chain}; expected testnet 97. Refusing to continue.")

    treasury = to_checksum_address(os.environ.get("TREASURY_ADDRESS", ""))
    treasury_safe = to_checksum_address(os.environ.get("TREASURY_SAFE_ADDRESS", ""))
    admin_safe = to_checksum_address(os.environ.get("ADMIN_SAFE_ADDRESS", ""))
    if int(treasury, 16) == 0 or int(treasury_safe, 16) == 0 or int(admin_safe, 16) == 0:
        raise SystemExit("TREASURY_ADDRESS, TREASURY_SAFE_ADDRESS, and ADMIN_SAFE_ADDRESS must be nonzero addresses.")
    admin_code = rpc.call("eth_getCode", [admin_safe, "latest"])
    if admin_code in ("0x", "0x0"):
        raise SystemExit("ADMIN_SAFE_ADDRESS must be a deployed multisig contract, not an EOA.")

    # Require a Gnosis Safe-compatible multisig with at least two owners
    # and a threshold of at least two. Contract code alone is not sufficient.
    safe_threshold_raw = rpc.call("eth_call", [{
        "to": admin_safe, "data": "0x" + selector("getThreshold()").hex()
    }, "latest"])
    safe_owners_raw = rpc.call("eth_call", [{
        "to": admin_safe, "data": "0x" + selector("getOwners()").hex()
    }, "latest"])
    safe_threshold = decode(["uint256"], bytes.fromhex(safe_threshold_raw[2:]))[0]
    safe_owners = decode(["address[]"], bytes.fromhex(safe_owners_raw[2:]))[0]
    if len(safe_owners) < 2 or safe_threshold < 2 or safe_threshold > len(safe_owners):
        raise SystemExit("ADMIN_SAFE_ADDRESS must be a multisig with at least two owners and a valid threshold of 2 or more.")

    opens_at = int(os.environ.get("PRESALE_OPENS_AT", "0"))
    closes_at = int(os.environ.get("PRESALE_CLOSES_AT", "0"))
    now = int(time.time())
    if opens_at <= now or closes_at <= opens_at:
        raise SystemExit("PRESALE_OPENS_AT must be in the future and PRESALE_CLOSES_AT must be later.")

    artifacts = load_artifacts()
    print("Network: BNB Smart Chain Testnet (chain ID 97)")
    print(f"Treasury: {treasury}")
    print(f"Treasury safe: {treasury_safe}")
    print(f"Admin multisig: {admin_safe} ({safe_threshold}-of-{len(safe_owners)})")
    print(f"Presale window: {opens_at} -> {closes_at}")
    print("Deployment order: DurabilisToken -> QuantumRegistry -> DurabilisPresale")
    print("Presale funding after verification: 300,000,000 DURA")
    if not args.broadcast:
        print("DRY RUN ONLY. No transaction was signed or sent. Add --broadcast to deploy.")
        return 0

    private_key = os.environ.get("DEPLOYER_PRIVATE_KEY", "").strip()
    if not private_key:
        raise SystemExit("DEPLOYER_PRIVATE_KEY is required only when --broadcast is used.")
    account = Account.from_key(private_key)
    print(f"Testnet deployer: {account.address}")
    balance = int(rpc.call("eth_getBalance", [account.address, "latest"]), 16)
    if balance == 0:
        raise SystemExit("Deployer has no testnet BNB. Fund it with testnet BNB first.")

    nonce = int(rpc.call("eth_getTransactionCount", [account.address, "pending"]), 16)
    gas_price = int(rpc.call("eth_gasPrice"), 16)

    def send_tx(tx):
        signed = Account.sign_transaction(tx, account.key)
        tx_hash = rpc.call("eth_sendRawTransaction", ["0x" + signed.raw_transaction.hex()])
        receipt = wait_receipt(rpc, tx_hash)
        return tx_hash, to_checksum_address(receipt["contractAddress"]) if receipt.get("contractAddress") else None

    def deploy(name: str, constructor_types=(), constructor_args=()):
        nonlocal nonce
        artifact = artifacts[name]
        bytecode = artifact["bytecode"]
        if not bytecode:
            raise RuntimeError(f"Empty bytecode for {name}")
        data = bytes.fromhex(bytecode) + (encode(constructor_types, constructor_args) if constructor_types else b"")
        tx = {
            "from": account.address, "data": "0x" + data.hex(),
            "nonce": nonce, "chainId": CHAIN_ID, "gasPrice": gas_price,
        }
        tx["gas"] = int(rpc.call("eth_estimateGas", [{"from": account.address, "data": tx["data"]}]), 16) * 120 // 100
        tx_hash, address = send_tx(tx)
        nonce += 1
        if not address or rpc.call("eth_getCode", [address, "latest"]) == "0x":
            raise RuntimeError(f"{name} deployment not verified on-chain")
        print(f"{name}: {address} (tx {tx_hash})")
        return address

    token = deploy("DurabilisToken")
    registry = deploy("QuantumRegistry", ["address", "address"], [token, admin_safe])
    presale = deploy(
        "DurabilisPresale",
        ["address", "address", "address", "address", "address", "uint64", "uint64"],
        [token, registry, treasury, treasury_safe, admin_safe, opens_at, closes_at],
    )

    # Verify immutable configuration before funding.
    def call_uint(address, signature, types=(), values=()):
        data = selector(signature) + (encode(types, values) if types else b"")
        return int(rpc.call("eth_call", [{"to": address, "data": "0x" + data.hex()}, "latest"]), 16)

    assert call_uint(token, "totalSupply()") == 1_000_000_000 * 10**18
    assert call_uint(presale, "PRESALE_ALLOCATION()") == PRESALE_ALLOCATION
    assert call_uint(presale, "PQ_BONUS_BPS()") == 1200
    assert call_uint(registry, "owner()") == int(admin_safe, 16)
    assert call_uint(presale, "owner()") == int(admin_safe, 16)

    # Fund the exact allocation only after all deployment checks pass.
    transfer_data = selector("transfer(address,uint256)") + encode(
        ["address", "uint256"], [presale, PRESALE_ALLOCATION]
    )
    tx = {
        "from": account.address, "to": token, "data": "0x" + transfer_data.hex(),
        "nonce": nonce, "chainId": CHAIN_ID, "gasPrice": gas_price,
    }
    tx["gas"] = int(rpc.call("eth_estimateGas", [{
        "from": account.address, "to": token, "data": tx["data"]
    }]), 16) * 120 // 100
    tx_hash, _ = send_tx(tx)
    nonce += 1
    funded_balance = call_uint(token, "balanceOf(address)", ["address"], [presale])
    if funded_balance < PRESALE_ALLOCATION or call_uint(presale, "isFunded()") != 1:
        raise RuntimeError("Presale allocation funding could not be verified on-chain")
    print(f"Presale funded with 300,000,000 DURA (tx {tx_hash})")
    print("\nTESTNET DEPLOYMENT COMPLETE. Verify addresses and source on the testnet explorer.")
    print("Do not open a public sale. PQ verification currently depends on the registry owner's trusted off-chain attestation.")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"Deployment failed safely: {exc}", file=sys.stderr)
        raise SystemExit(1)
