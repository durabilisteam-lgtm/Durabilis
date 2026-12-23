#!/usr/bin/env python3
"""Local-EVM lifecycle test for DurabilisToken and QuantumRegistry."""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "wallet", "vendor"))
import shrincs
from eth_tester import EthereumTester
from eth_utils import to_checksum_address, keccak, function_abi_to_4byte_selector
from eth_abi import encode as abi_encode

with open(os.path.join(ROOT, "contracts", "build", "contracts.json"), encoding="utf-8") as f:
    contracts = json.load(f)

t = EthereumTester()
accounts = [to_checksum_address(a) for a in t.get_accounts()]
deployer, user = accounts[0], accounts[1]


def deploy(name, sender, args=b""):
    artifact = contracts[name]
    ctor = args.hex() if isinstance(args, bytes) else args
    txh = t.send_transaction({"from": sender, "data": "0x" + artifact["bytecode"] + ctor, "gas": 10**7})
    receipt = t.get_transaction_receipt(txh)
    assert receipt["contract_address"], f"deploy {name} failed"
    address = to_checksum_address(receipt["contract_address"])
    print(f"  deployed {name}: {address}")
    return address, artifact["abi"]


def call(address, abi, function, args, sender):
    item = next(x for x in abi if x.get("type") == "function" and x["name"] == function)
    data = function_abi_to_4byte_selector(item) + abi_encode([i["type"] for i in item["inputs"]], list(args))
    txh = t.send_transaction({"from": sender, "to": address, "data": "0x" + data.hex(), "gas": 5 * 10**6})
    receipt = t.get_transaction_receipt(txh)
    assert receipt["status"] == 1, f"{function} failed"
    return receipt


def view(address, abi, function, args=()):
    item = next(x for x in abi if x.get("type") == "function" and x["name"] == function)
    data = function_abi_to_4byte_selector(item)
    if item["inputs"]:
        data += abi_encode([i["type"] for i in item["inputs"]], list(args))
    raw = t.call({"from": deployer, "to": address, "data": "0x" + data.hex()})
    raw = bytes.fromhex(raw[2:]) if isinstance(raw, str) else raw
    return int.from_bytes(raw[:32], "big")


print("== deploy token and registry ==")
kp = shrincs.shrincs_keygen(os.urandom(48), bytes([shrincs.FXMSS_SHAPE_UNBALANCED, 4]))
assert not isinstance(kp, shrincs.Err)
sk, pq_pubkey = kp
assert len(pq_pubkey) == 48

token, token_abi = deploy("DurabilisToken", deployer)
registry, registry_abi = deploy("QuantumRegistry", deployer, abi_encode(["address"], [token]))

supply = view(token, token_abi, "totalSupply")
assert supply == 1_000_000_000 * 10**18
assert view(token, token_abi, "balanceOf", [deployer]) == supply
assert view(registry, registry_abi, "token") == int(token, 16)
assert view(registry, registry_abi, "owner") == int(deployer, 16)
print("  fixed supply and registry configuration verified")

print("== bind SHRINCS key and verify challenge ==")
call(registry, registry_abi, "bind", [pq_pubkey], user)
assert view(registry, registry_abi, "isBound", [user]) == 1
assert view(registry, registry_abi, "isVerified", [user]) == 0

challenge_item = next(x for x in registry_abi if x.get("type") == "function" and x["name"] == "challengeFor")
challenge_data = function_abi_to_4byte_selector(challenge_item) + abi_encode(["address"], [user])
raw = t.call({"from": deployer, "to": registry, "data": "0x" + challenge_data.hex()})
raw = bytes.fromhex(raw[2:]) if isinstance(raw, str) else raw
offset = int.from_bytes(raw[:32], "big")
length = int.from_bytes(raw[offset:offset+32], "big")
challenge = raw[offset+32:offset+32+length].decode()

signature = shrincs.shrincs_sign(challenge.encode(), b"durabilis", sk, None, None)
assert not isinstance(signature, shrincs.Err)
assert shrincs.shrincs_verify(challenge.encode(), signature, b"durabilis", pq_pubkey) in (True, 1)
call(registry, registry_abi, "setPQVerified", [user, 1, keccak(pq_pubkey), True], deployer)
assert view(registry, registry_abi, "isVerified", [user]) == 1

print("== key rotation invalidates prior attestation ==")
call(registry, registry_abi, "bind", [pq_pubkey], user)
assert view(registry, registry_abi, "isVerified", [user]) == 0
assert view(registry, registry_abi, "bindingInfo", [user]) != 0
print("ALL TOKEN AND REGISTRY TESTS PASSED")
