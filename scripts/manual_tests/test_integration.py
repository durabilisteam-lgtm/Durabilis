#!/usr/bin/env python3
"""Full-stack integration test: wallet (hybrid PQ keys) + contracts on local EVM.

Journey: create wallet -> bind PQ key via registry (using wallet's EC key)
-> challenge from registry -> SHRINCS sign/verify (PQ auth)
-> contribute to presale -> reach soft cap -> finalize -> claim with +12% PQ bonus.
"""
import json, os, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
WALLET_DIR = os.path.join(ROOT, 'wallet')
sys.path.insert(0, WALLET_DIR)
sys.path.insert(0, os.path.join(WALLET_DIR, 'vendor'))
import durabilis_wallet as dw
import durabilis_chain as dc
import shrincs

from eth_tester import EthereumTester
from eth_utils import to_checksum_address, keccak
from eth_abi import encode as abi_encode
from eth_utils import function_abi_to_4byte_selector
from eth_account import Account

BUILD = os.path.join(ROOT, 'contracts', 'build', 'contracts.json')
contracts = json.load(open(BUILD))

t = EthereumTester()
accounts = [to_checksum_address(a) for a in t.get_accounts()]
deployer, treasury = accounts[0], accounts[1]

def deploy(name, sender, ctor_args):
    c = contracts[name]
    ctor_hex = ctor_args.hex() if isinstance(ctor_args, bytes) else ctor_args
    txh = t.send_transaction({'from': sender, 'data': '0x' + c['bytecode'] + ctor_hex,
                              'gas': 10**7})
    rcpt = t.get_transaction_receipt(txh)
    assert rcpt['contract_address']
    return to_checksum_address(rcpt['contract_address']), c['abi']

def call(to_addr, abi, fn_name, args, sender, value=0, key=None):
    fn = next(f for f in abi if f.get('type') == 'function' and f['name'] == fn_name)
    types = [i['type'] for i in fn['inputs']]
    data = '0x' + (function_abi_to_4byte_selector(fn) + abi_encode(types, list(args))).hex()
    # The wallet's EC keypair was added to the chain (add_account); send the
    # typed transaction from the wallet address (signature = EC key control).
    txh = t.send_transaction({'from': sender, 'to': to_addr, 'data': data,
                              'gas': 5*10**6, 'value': value})
    rcpt = t.get_transaction_receipt(txh)
    assert rcpt['status'] == 1, f'{fn_name} failed'
    return rcpt

def view(to_addr, abi, fn_name, args=()):
    fn = next(f for f in abi if f.get('type') == 'function' and f['name'] == fn_name)
    types = [i['type'] for i in fn['inputs']]
    data = '0x' + (function_abi_to_4byte_selector(fn) + (abi_encode(types, list(args)) if types else b'')).hex()
    return t.call({'from': accounts[0], 'to': to_addr, 'data': data, 'gas': 5*10**6})

def hex2int(h):
    if isinstance(h, str):
        return int(h, 16) if h.startswith('0x') else int(h)
    return int.from_bytes(h, 'big')

def dec_str(raw):
    if isinstance(raw, str):
        raw = bytes.fromhex(raw[2:])
    off = int.from_bytes(raw[:32], 'big'); ln = int.from_bytes(raw[off:off+32], 'big')
    return raw[off+32:off+32+ln].decode()

# ---- wallet under test -------------------------------------------------------
# Generate a fresh disposable test mnemonic for every integration-test run.
# Never hard-code a wallet recovery phrase in repository source.
ks = dw.new_keystore(password='int-test', pq_tree_depth=4)
wallet_addr = ks['ec_address']
secret = dw.unlock_keystore(ks, 'int-test')
ec_priv = secret['ec_priv']
pq_sk = bytes.fromhex(secret['pq_seckey'])
pq_pk = bytes.fromhex(secret['pq_pubkey'])
print(f'wallet EC address : {wallet_addr}')
print(f'wallet PQ pubkey  : {pq_pk.hex()[:32]}… ({len(pq_pk)} bytes)')

t.add_account('0x' + ec_priv)
t.send_transaction({'from': deployer, 'to': wallet_addr, 'value': 3 * 10**18 + 10**16, 'gas': 21000})

# ---- deploy contracts ---------------------------------------------------------
token_addr, token_abi = deploy('DurabilisToken', deployer, '')
registry_addr, registry_abi = deploy('QuantumRegistry', deployer, abi_encode(['address', 'address'], [token_addr, deployer]))
now = t.get_block_by_number('latest')['timestamp']
ctor = abi_encode(['address','address','address','address','address','uint64','uint64'],
                  [token_addr, registry_addr, treasury, treasury, deployer, now, now + 3600])
presale_addr, presale_abi = deploy('DurabilisPresale', deployer, ctor)
assert hex2int(view(registry_addr, registry_abi, 'owner')) == int(deployer, 16)
assert hex2int(view(presale_addr, presale_abi, 'owner')) == int(deployer, 16)

# fund presale with 300M DURA
call(token_addr, token_abi, 'transfer', [presale_addr, 300_000_000 * 10**18], deployer)
print('contracts deployed; presale funded with 300M DURA')

# ---- bind PQ key from the WALLET's key material -------------------------------
call(registry_addr, registry_abi, 'bind', [pq_pk], wallet_addr)
bound = hex2int(view(registry_addr, registry_abi, 'isBound', [wallet_addr]))
print(f'PQ key bound on-chain from wallet: {bound == 1}')
assert bound == 1

# ---- PQ challenge auth roundtrip ----------------------------------------------
challenge = dec_str(view(registry_addr, registry_abi, 'challengeFor', [wallet_addr]))
print(f'challenge: {challenge[:60]}…')
sig = shrincs.shrincs_sign(challenge.encode(), b'durabilis', pq_sk, None, None)
assert not isinstance(sig, shrincs.Err)
ok = shrincs.shrincs_verify(challenge.encode(), sig, b'durabilis', pq_pk)
print(f'SHRINCS PQ auth over registry challenge verifies: {ok in (True, 1)}')
assert ok in (True, 1)

# The local verifier has validated the current domain-separated challenge.
# Attest the exact active binding (nonce + public-key hash) before the bonus claim.
call(registry_addr, registry_abi, 'setPQVerified',
     [wallet_addr, 1, keccak(pq_pk), True], deployer)
assert hex2int(view(registry_addr, registry_abi, 'isVerified', [wallet_addr])) == 1
print('registry PQ verification attested: True')

# ---- presale contribution from wallet -------------------------------------------
call(presale_addr, presale_abi, 'contribute', [], wallet_addr, value=1 * 10**18)
p = hex2int(view(presale_addr, presale_abi, 'purchasedDura', [wallet_addr]))
stage1_rate = hex2int(view(presale_addr, presale_abi, 'stageRates', [0]))
assert stage1_rate > hex2int(view(presale_addr, presale_abi, 'stageRates', [1]))
assert hex2int(view(presale_addr, presale_abi, 'PRESALE_ALLOCATION')) == 300_000_000 * 10**18
print(f'wallet purchased: {p/1e18:,.6f} base DURA for 1 BNB (stage 1)')
assert p == stage1_rate

# 20 whales fill to soft cap
for i in range(20):
    pk = ('0x03%02x' % i) + '00' * 30
    acct = to_checksum_address(t.add_account(pk))
    t.send_transaction({'from': deployer, 'to': acct, 'value': 2*10**18 + 2*10**16, 'gas': 21000})
    call(presale_addr, presale_abi, 'contribute', [], acct, value=2 * 10**18)

raised = hex2int(view(presale_addr, presale_abi, 'totalRaised'))
print(f'totalRaised: {raised/1e18} BNB')
assert raised == 41 * 10**18

# ---- finalize & claim with PQ bonus ----------------------------------------------
# Soft cap alone is insufficient: wait for the configured close time.
try:
    call(presale_addr, presale_abi, 'finalize', [], deployer)
    raise AssertionError('finalize before close must revert below hard cap')
except AssertionError as exc:
    if 'must revert' in str(exc):
        raise
t.time_travel(now + 3601)
call(presale_addr, presale_abi, 'finalize', [], deployer)
bal0 = hex2int(view(token_addr, token_abi, 'balanceOf', [wallet_addr]))
call(presale_addr, presale_abi, 'claim', [], wallet_addr)
bal1 = hex2int(view(token_addr, token_abi, 'balanceOf', [wallet_addr]))
got = bal1 - bal0
print(f'wallet claimed: {got/1e18:,.6f} DURA (stage-1 base + 12% PQ bonus)')
assert got == stage1_rate * 112 // 100, got

print()
print('FULL-STACK INTEGRATION TEST PASSED')
