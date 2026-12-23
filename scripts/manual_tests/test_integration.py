#!/usr/bin/env python3
"""Wallet + local-EVM integration test for SHRINCS registry authorization."""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
WALLET_DIR = os.path.join(ROOT, "wallet")
sys.path.insert(0, WALLET_DIR)
sys.path.insert(0, os.path.join(WALLET_DIR, "vendor"))

import durabilis_wallet as dw
import shrincs
from eth_tester import EthereumTester
from eth_utils import to_checksum_address, keccak, function_abi_to_4byte_selector
from eth_abi import encode as abi_encode

with open(os.path.join(ROOT, "contracts", "build", "contracts.json"), encoding="utf-8") as f:
    contracts = json.load(f)

t = EthereumTester()
accounts = [to_checksum_address(a) for a in t.get_accounts()]
deployer = accounts[0]


def deploy(name, sender, ctor_args=b""):
    artifact = contracts[name]
    ctor = ctor_args.hex() if isinstance(ctor_args, bytes) else ctor_args
    txh = t.send_transaction({"from": sender, "data": "0x" + artifact["bytecode"] + ctor, "gas": 10**7})
    receipt = t.get_transaction_receipt(txh)
    assert receipt["contract_address"]
    return to_checksum_address(receipt["contract_address"]), artifact["abi"]


def transact(address, abi, name, args, sender):
    item = next(x for x in abi if x.get("type") == "function" and x["name"] == name)
    data = function_abi_to_4byte_selector(item) + abi_encode([i["type"] for i in item["inputs"]], list(args))
    txh = t.send_transaction({"from": sender, "to": address, "data": "0x" + data.hex(), "gas": 5 * 10**6})
    receipt = t.get_transaction_receipt(txh)
    assert receipt["status"] == 1, f"{name} failed"
    return receipt


def read(address, abi, name, args=()):
    item = next(x for x in abi if x.get("type") == "function" and x["name"] == name)
    data = function_abi_to_4byte_selector(item)
    if item["inputs"]:
        data += abi_encode([i["type"] for i in item["inputs"]], list(args))
    raw = t.call({"from": deployer, "to": address, "data": "0x" + data.hex()})
    return bytes.fromhex(raw[2:]) if isinstance(raw, str) else raw


def decode_uint(raw):
    return int.from_bytes(raw[:32], "big")


def decode_string(raw):
    offset = int.from_bytes(raw[:32], "big")
    size = int.from_bytes(raw[offset:offset+32], "big")
    return raw[offset+32:offset+32+size].decode()


mnemonic = "core table resource ankle antique broom river bullet all thunder rude spell"
keystore = dw.new_keystore(mnemonic=mnemonic, password="int-test", pq_tree_depth=4)
wallet_address = keystore["ec_address"]
secret = dw.unlock_keystore(keystore, "int-test")
pq_secret = bytes.fromhex(secret["pq_seckey"])
pq_public = bytes.fromhex(secret["pq_pubkey"])
assert len(pq_public) == 48

t.add_account("0x" + secret["ec_priv"])
t.send_transaction({"from": deployer, "to": wallet_address, "value": 10**18, "gas": 21000})

token, token_abi = deploy("DurabilisToken", deployer)
registry, registry_abi = deploy("QuantumRegistry", deployer, abi_encode(["address"], [token]))
assert decode_uint(read(token, token_abi, "totalSupply")) == 1_000_000_000 * 10**18

transact(registry, registry_abi, "bind", [pq_public], wallet_address)
assert decode_uint(read(registry, registry_abi, "isBound", [wallet_address])) == 1

challenge = decode_string(read(registry, registry_abi, "challengeFor", [wallet_address]))
signature = shrincs.shrincs_sign(challenge.encode(), b"durabilis", pq_secret, None, None)
assert not isinstance(signature, shrincs.Err)
assert shrincs.shrincs_verify(challenge.encode(), signature, b"durabilis", pq_public) in (True, 1)

transact(registry, registry_abi, "setPQVerified",
         [wallet_address, 1, keccak(pq_public), True], deployer)
assert decode_uint(read(registry, registry_abi, "isVerified", [wallet_address])) == 1

print("WALLET + SHRINCS REGISTRY INTEGRATION TEST PASSED")
