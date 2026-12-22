#!/usr/bin/env python3
"""End-to-end lifecycle test of the Durabilis contracts on a local EVM (eth-tester).

Flow: deploy token+registry+presale -> transfer presale allocation -> bind PQ key
-> presale contribute (both stages) -> finalize -> claim with PQ bonus -> refund
path with a second presale instance.
"""
import json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
WALLET_DIR = os.path.join(ROOT, 'wallet')
sys.path.insert(0, os.path.join(WALLET_DIR, 'vendor'))
import shrincs  # to build a real 48-byte PQ pubkey for binding

from eth_tester import EthereumTester
from eth_utils import to_checksum_address, decode_hex, keccak
from eth_abi import encode as abi_encode
from eth_utils import function_abi_to_4byte_selector

BUILD = os.path.join(ROOT, 'contracts', 'build', 'contracts.json')
contracts = json.load(open(BUILD))

# ---- test chain setup --------------------------------------------------
t = EthereumTester()
accounts = [to_checksum_address(a) for a in t.get_accounts()]
deployer, buyer, buyer2, treasury = accounts[0], accounts[1], accounts[2], accounts[3]
for a in (buyer, buyer2):
    t.send_transaction({'from': deployer, 'to': a, 'value': 10**18 * 50, 'gas': 21000})


def deploy(name, sender, args):
    c = contracts[name]
    ctor_args = args.hex() if isinstance(args, bytes) else args
    txh = t.send_transaction({
        'from': sender, 'data': '0x' + c['bytecode'] + ctor_args,
        'gas': 10**7, 'value': 0,
    })
    rcpt = t.get_transaction_receipt(txh)
    assert rcpt['contract_address'] is not None, f'deploy {name} failed'
    addr = to_checksum_address(rcpt['contract_address'])
    print(f'  deployed {name} at {addr}')
    return addr, c['abi']


def call(to_addr, abi, fn_name, args, sender, value=0):
    fn = next(f for f in abi if f.get('type') == 'function' and f['name'] == fn_name)
    selector = function_abi_to_4byte_selector(fn)
    types = [i['type'] for i in fn['inputs']]
    data = '0x' + (selector + abi_encode(types, list(args))).hex()
    txh = t.send_transaction({'from': sender, 'to': to_addr, 'data': data, 'gas': 5 * 10**6, 'value': value})
    rcpt = t.get_transaction_receipt(txh)
    assert rcpt['status'] == 1, f'{fn_name} failed: {rcpt}'
    return rcpt


def view(to_addr, abi, fn_name, args=()):
    fn = next(f for f in abi if f.get('type') == 'function' and f['name'] == fn_name)
    selector = function_abi_to_4byte_selector(fn)
    types = [i['type'] for i in fn['inputs']]
    data = '0x' + (selector + (abi_encode(types, list(args)) if types else b'')).hex()
    return t.call({'from': accounts[0], 'to': to_addr, 'data': data, 'gas': 5 * 10**6})


def dec_uint(raw):
    if isinstance(raw, str):
        raw = bytes.fromhex(raw[2:] if raw.startswith('0x') else raw)
    assert len(raw) == 32, (len(raw), raw)
    return int.from_bytes(raw, 'big')


def dec_str(raw):
    if isinstance(raw, str):
        raw = bytes.fromhex(raw[2:] if raw.startswith('0x') else raw)
    off = int.from_bytes(raw[:32], 'big')
    ln = int.from_bytes(raw[off:off + 32], 'big')
    return raw[off + 32:off + 32 + ln].decode()


def dec_bytes(raw):
    if isinstance(raw, str):
        raw = bytes.fromhex(raw[2:] if raw.startswith('0x') else raw)
    off = int.from_bytes(raw[:32], 'big')
    ln = int.from_bytes(raw[off:off + 32], 'big')
    return raw[off + 32:off + 32 + ln]


def enc_addr(a):
    return abi_encode(['address'], [a])

# ---- 1) deploy -----------------------------------------------------------
print('== deployment ==')
kp = shrincs.shrincs_keygen(os.urandom(48), bytes([shrincs.FXMSS_SHAPE_UNBALANCED, 4]))
assert not isinstance(kp, shrincs.Err)
sk, pq_pk = kp
assert len(pq_pk) == 48

token_addr, token_abi = deploy('DurabilisToken', deployer, b'')
registry_addr, registry_abi = deploy('QuantumRegistry', deployer, abi_encode(['address', 'address'], [token_addr, deployer]))

# constructor(token, pqRegistry, treasury, treasurySafe, adminSafe, opensAt, closesAt)
now = t.get_block_by_number('latest')['timestamp']
ctor = abi_encode(['address', 'address', 'address', 'address', 'address', 'uint64', 'uint64'],
                  [token_addr, registry_addr, treasury, treasury, deployer, now, now + 3600])
presale_addr, presale_abi = deploy('DurabilisPresale', deployer, ctor)
assert dec_uint(view(registry_addr, registry_abi, 'owner')) == int(deployer, 16)
assert dec_uint(view(presale_addr, presale_abi, 'owner')) == int(deployer, 16)

# ---- 2) token basics ------------------------------------------------------
print('== token ==')
total = dec_uint(view(token_addr, token_abi, 'totalSupply'))
print(f'  totalSupply = {total / 1e18:,.0f} DURA')
assert total == 1_000_000_000 * 10**18, total
sym = dec_str(view(token_addr, token_abi, 'symbol'))
print('  symbol =', sym)
assert sym == 'DURA'

# The presale must remain closed until its complete allocation is escrowed.
assert dec_uint(view(presale_addr, presale_abi, 'isFunded')) == 0
assert dec_uint(view(presale_addr, presale_abi, 'isOpen')) == 0
# fund the presale: 300M DURA allocation
call(token_addr, token_abi, 'transfer', [presale_addr, 300_000_000 * 10**18], deployer)
assert dec_uint(view(presale_addr, presale_abi, 'isFunded')) == 1
assert dec_uint(view(presale_addr, presale_abi, 'isOpen')) == 1

# ---- 3) PQ binding --------------------------------------------------------
print('== quantum registry ==')
call(registry_addr, registry_abi, 'bind', [pq_pk], buyer)
bound = dec_uint(view(registry_addr, registry_abi, 'isBound', [buyer]))
print('  buyer bound =', bool(bound))
assert bound == 1
assert dec_uint(view(registry_addr, registry_abi, 'isVerified', [buyer])) == 0
challenge_raw = view(registry_addr, registry_abi, 'challengeFor', [buyer])
chal_str = dec_str(challenge_raw)
print('  challenge =', chal_str)

# sign it statelessly with SHRINCS and verify off-chain (application-layer PQ auth)
sig = shrincs.shrincs_sign(chal_str.encode(), b'durabilis', sk, None, None)
assert not isinstance(sig, shrincs.Err)
ok = shrincs.shrincs_verify(chal_str.encode(), sig, b'durabilis', pq_pk)
print('  SHRINCS signature on challenge verifies:', ok)
assert ok is True or ok == 1
# Registry owner attests only after the off-chain SHRINCS proof succeeds.
call(registry_addr, registry_abi, 'setPQVerified', [buyer, 1, keccak(pq_pk), True], deployer)
assert dec_uint(view(registry_addr, registry_abi, 'isVerified', [buyer])) == 1

# Key rotation invalidates the previous attestation and challenge signature.
call(registry_addr, registry_abi, 'bind', [pq_pk], buyer)
assert dec_uint(view(registry_addr, registry_abi, 'isVerified', [buyer])) == 0
rotated_challenge = dec_str(view(registry_addr, registry_abi, 'challengeFor', [buyer]))
assert not shrincs.shrincs_verify(rotated_challenge.encode(), sig, b'durabilis', pq_pk)
rotated_sig = shrincs.shrincs_sign(rotated_challenge.encode(), b'durabilis', sk, None, None)
assert not isinstance(rotated_sig, shrincs.Err)
assert shrincs.shrincs_verify(rotated_challenge.encode(), rotated_sig, b'durabilis', pq_pk)
call(registry_addr, registry_abi, 'setPQVerified', [buyer, 2, keccak(pq_pk), True], deployer)
assert dec_uint(view(registry_addr, registry_abi, 'isVerified', [buyer])) == 1

# ---- 4) presale: contributions across stages -------------------------------
print('== presale ==')
# Confirm the contract exposes strictly ascending unit prices (descending DURA rates).
rates = [dec_uint(view(presale_addr, presale_abi, 'stageRates', [i])) for i in range(3)]
assert rates[0] > rates[1] > rates[2], rates
assert dec_uint(view(presale_addr, presale_abi, 'PRESALE_ALLOCATION')) == 300_000_000 * 10**18
assert dec_uint(view(presale_addr, presale_abi, 'PQ_BONUS_BPS')) == 1200

# buyer (bound) contributes 1 BNB at stage 1.
call(presale_addr, presale_abi, 'contribute', [], buyer, value=1 * 10**18)
p = dec_uint(view(presale_addr, presale_abi, 'purchasedDura', [buyer]))
print(f'  buyer purchased = {p / 1e18:,.6f} base DURA for 1 BNB (stage 1)')
assert p == rates[0]
committed = dec_uint(view(presale_addr, presale_abi, 'totalDuraCommitted'))
assert committed == p + (p * 1200 // 10_000)

# Repeated small purchases must reserve the cumulative per-wallet bonus,
# not the sum of individually rounded-down bonuses.
for _ in range(3):
    call(presale_addr, presale_abi, 'contribute', [], buyer, value=10**16)
p = dec_uint(view(presale_addr, presale_abi, 'purchasedDura', [buyer]))
expected_reserve = p + (p * 1200 // 10_000)
assert dec_uint(view(presale_addr, presale_abi, 'totalDuraCommitted')) == expected_reserve

# buyer2 contributes 2 BNB -> all at stage 1 (totalRaised was 1 BNB, cap 40)
call(presale_addr, presale_abi, 'contribute', [], buyer2, value=2 * 10**18)
p2 = dec_uint(view(presale_addr, presale_abi, 'purchasedDura', [buyer2]))
print(f'  buyer2 purchased = {p2 / 1e18:,.0f} DURA for 2 BNB (stage 1)')
assert p2 == 2 * rates[0], p2

raised = dec_uint(view(presale_addr, presale_abi, 'totalRaised'))
print(f'  totalRaised = {raised / 1e18} BNB')
assert raised == 303 * 10**16

# ---- 5) finalize + claim with PQ bonus ------------------------------------
print('== finalize & claim ==')
# 3 BNB raised is below the 40 BNB soft cap; use a fresh presale for the
# finalize+claim flow by deploying presale2 with a lower soft-cap? The soft cap
# is constant. Instead: verify the soft-cap guard itself first.
try:
    call(presale_addr, presale_abi, 'finalize', [], deployer)
    raise AssertionError('finalize below soft cap must revert')
except AssertionError as e:
    if 'must revert' in str(e):
        raise
print('  finalize correctly reverts below the 40 BNB soft cap')

# Refunds cannot be enabled while the sale window is still active.
try:
    call(presale_addr, presale_abi, 'enableRefunds', [], deployer)
    raise AssertionError('early refunds must be blocked')
except AssertionError as e:
    if 'must be blocked' in str(e):
        raise
# The sale has ended below soft cap; refunds may now be enabled.
t.time_travel(now + 3601)
call(presale_addr, presale_abi, 'enableRefunds', [], deployer)
b_before = t.get_balance(buyer)
rcpt = call(presale_addr, presale_abi, 'refund', [], buyer)
# net balance delta + gas consumed by the refund tx = true refunded amount
refunded = t.get_balance(buyer) - b_before + rcpt['gas_used'] * 10**9
print(f'  buyer refunded {refunded / 1e18} BNB (net of gas on local EVM)')
assert refunded == 103 * 10**16
assert dec_uint(view(presale_addr, presale_abi, 'totalRaised')) == 2 * 10**18
assert dec_uint(view(presale_addr, presale_abi, 'totalDuraSold')) == dec_uint(view(presale_addr, presale_abi, 'purchasedDura', [buyer2]))

# ---- 6) success path: reach soft cap, finalize, claim with PQ bonus --------
print('== success path: soft cap reached, finalize, claim ==')
# A refund-enabled sale is permanently closed. Start a fresh sale instance
# for the successful path, and fund its independent 300M allocation.
now2 = t.get_block_by_number('latest')['timestamp']
presale2_ctor = abi_encode(['address', 'address', 'address', 'address', 'address', 'uint64', 'uint64'],
                           [token_addr, registry_addr, treasury, treasury, deployer, now2, now2 + 3600])
presale2_addr, presale2_abi = deploy('DurabilisPresale', deployer, presale2_ctor)
call(token_addr, token_abi, 'transfer', [presale2_addr, 300_000_000 * 10**18], deployer)
presale_addr, presale_abi = presale2_addr, presale2_abi

# buyer re-contributes 1 BNB (bound -> +12% at claim)
call(presale_addr, presale_abi, 'contribute', [], buyer, value=1 * 10**18)
# 20 fresh wallets x 2 BNB = 40 BNB -> total 41 BNB >= soft cap
# eth-tester starts with only 10 accounts: add 20 more to the chain
whales = []
for i in range(20):
    pk = ('0x02%02x' % i) + '00' * 30  # deterministic 32-byte test keys as hex
    acct = to_checksum_address(t.add_account(pk))
    whales.append(acct)
    t.send_transaction({'from': deployer, 'to': acct, 'value': 2 * 10**18 + 2 * 10**16, 'gas': 21000})
    call(presale_addr, presale_abi, 'contribute', [], acct, value=2 * 10**18)

raised = dec_uint(view(presale_addr, presale_abi, 'totalRaised'))
print(f'  totalRaised = {raised / 1e18} BNB (soft cap 40 met)')
assert raised == 41 * 10**18

# Reaching the soft cap alone must not allow early finalization.
try:
    call(presale_addr, presale_abi, 'finalize', [], deployer)
    raise AssertionError('finalize before close must revert below hard cap')
except AssertionError as e:
    if 'must revert' in str(e):
        raise
print('  early finalize correctly blocked before close')

# Advance beyond the configured close time, then finalize.
t.time_travel(now2 + 3601)
treasury_before = t.get_balance(treasury)
call(presale_addr, presale_abi, 'finalize', [], deployer)
swept = t.get_balance(treasury) - treasury_before
print(f'  treasury swept {swept / 1e18} BNB on finalize (41 BNB raised in the successful sale)')
assert swept == 41 * 10**18

# buyer (independently verified PQ wallet) claims the stage-1 base amount plus the 12% bonus.
bal_before = dec_uint(view(token_addr, token_abi, 'balanceOf', [buyer]))
call(presale_addr, presale_abi, 'claim', [], buyer)
got = dec_uint(view(token_addr, token_abi, 'balanceOf', [buyer])) - bal_before
print(f'  buyer claimed {got / 1e18:,.6f} DURA (stage-1 base + 12% PQ bonus)')
assert got == rates[0] * 112 // 100, got

# whale (unbound) claims without bonus
w0 = whales[0]
bal_before = dec_uint(view(token_addr, token_abi, 'balanceOf', [w0]))
call(presale_addr, presale_abi, 'claim', [], w0)
got2 = dec_uint(view(token_addr, token_abi, 'balanceOf', [w0])) - bal_before
print(f'  unbound whale claimed {got2 / 1e18:,.6f} DURA (2 stage-1 base allocations, no PQ bonus)')
assert got2 == 2 * rates[0], got2
print()
print('ALL CONTRACT LIFECYCLE TESTS PASSED')
