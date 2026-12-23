#!/usr/bin/env python3
"""Deploy DurabilisToken and QuantumRegistry to BNB Smart Chain Testnet only."""
from __future__ import annotations
import argparse
import json
import os
import sys
import time
import urllib.request
from pathlib import Path
from eth_abi import encode
from eth_account import Account
from eth_utils import to_checksum_address, keccak

ROOT = Path(__file__).resolve().parents[1]
ARTIFACTS = ROOT / "contracts" / "build" / "contracts.json"
CHAIN_ID = 97
TOTAL_SUPPLY = 1_000_000_000 * 10**18


class Rpc:
    def __init__(self, url):
        self.url = url
        self.counter = 0

    def call(self, method, params=None):
        self.counter += 1
        payload = json.dumps({"jsonrpc":"2.0","id":self.counter,"method":method,"params":params or []}).encode()
        request = urllib.request.Request(self.url, data=payload, headers={"Content-Type":"application/json"})
        with urllib.request.urlopen(request, timeout=30) as response:
            result = json.loads(response.read())
        if result.get("error"):
            raise RuntimeError(f"RPC {method} failed: {result['error']}")
        return result["result"]


def load_artifacts():
    if not ARTIFACTS.is_file():
        raise SystemExit("Missing contracts/build/contracts.json. Run npm install and python scripts/compile_contracts.py first.")
    return json.loads(ARTIFACTS.read_text(encoding="utf-8"))


def wait_receipt(rpc, tx_hash, timeout=180):
    deadline = time.time() + timeout
    while time.time() < deadline:
        receipt = rpc.call("eth_getTransactionReceipt", [tx_hash])
        if receipt:
            if int(receipt["status"], 16) != 1:
                raise RuntimeError(f"Transaction reverted: {tx_hash}")
            return receipt
        time.sleep(3)
    raise TimeoutError(f"Timed out waiting for transaction {tx_hash}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--broadcast", action="store_true", help="Broadcast deployment transactions; otherwise dry-run.")
    args = parser.parse_args()
    rpc_url = os.environ.get("BSC_TESTNET_RPC_URL", "").strip()
    if not rpc_url.startswith("https://"):
        raise SystemExit("Set BSC_TESTNET_RPC_URL to an HTTPS BNB Chain Testnet RPC endpoint.")
    rpc = Rpc(rpc_url)
    chain = int(rpc.call("eth_chainId"), 16)
    if chain != CHAIN_ID:
        raise SystemExit(f"Wrong network: chain ID {chain}; expected testnet 97.")
    artifacts = load_artifacts()
    expected = {"DurabilisToken", "QuantumRegistry"}
    if set(artifacts) != expected:
        raise SystemExit(f"Expected artifacts {sorted(expected)}; found {sorted(artifacts)}.")
    print("Network: BNB Smart Chain Testnet (97)")
    print("Deployment order: DurabilisToken -> QuantumRegistry")
    if not args.broadcast:
        print("DRY RUN ONLY. No transaction was signed or sent. Add --broadcast to deploy.")
        return 0
    key = os.environ.get("DEPLOYER_PRIVATE_KEY", "").strip()
    if not key:
        raise SystemExit("DEPLOYER_PRIVATE_KEY is required only with --broadcast.")
    account = Account.from_key(key)
    if int(rpc.call("eth_getBalance", [account.address, "latest"]), 16) == 0:
        raise SystemExit("Deployer has no testnet BNB.")
    nonce = int(rpc.call("eth_getTransactionCount", [account.address, "pending"]), 16)
    gas_price = int(rpc.call("eth_gasPrice"), 16)

    def deploy(name, types=(), values=()):
        nonlocal nonce
        bytecode = artifacts[name]["bytecode"]
        data = bytes.fromhex(bytecode) + (encode(types, values) if types else b"")
        tx = {"from":account.address,"data":"0x"+data.hex(),"nonce":nonce,"chainId":CHAIN_ID,"gasPrice":gas_price}
        tx["gas"] = int(rpc.call("eth_estimateGas", [{"from":account.address,"data":tx["data"]}]),16) * 120 // 100
        signed = Account.sign_transaction(tx, account.key)
        tx_hash = rpc.call("eth_sendRawTransaction", ["0x"+signed.raw_transaction.hex()])
        receipt = wait_receipt(rpc, tx_hash)
        nonce += 1
        address = to_checksum_address(receipt["contractAddress"])
        if rpc.call("eth_getCode", [address,"latest"]) == "0x":
            raise RuntimeError(f"{name} deployment has no bytecode at {address}")
        print(f"{name}: {address} (tx {tx_hash})")
        return address

    token = deploy("DurabilisToken")
    registry = deploy("QuantumRegistry", ["address"], [token])

    def read_uint(address, signature):
        selector = keccak(text=signature)[:4]
        return int(rpc.call("eth_call", [{"to":address,"data":"0x"+selector.hex()},"latest"]),16)

    if read_uint(token,"totalSupply()") != TOTAL_SUPPLY:
        raise RuntimeError("Token total supply verification failed.")
    if read_uint(registry,"token()") != int(token,16):
        raise RuntimeError("Registry token-address verification failed.")
    if read_uint(registry,"owner()") != int(account.address,16):
        raise RuntimeError("Registry owner verification failed.")
    print("TESTNET DEPLOYMENT COMPLETE. Verify both addresses and source on the testnet explorer.")
    print("SHRINCS signatures are verified off-chain; the registry records trusted attestations.")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"Deployment failed safely: {exc}", file=sys.stderr)
        raise SystemExit(1)
