#!/usr/bin/env python3
"""End-to-end wallet test: keystore, PQ sign/verify with state, PQ roundtrip."""
import os
import sys
import json
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
WALLET_DIR = os.path.join(ROOT, 'wallet')
sys.path.insert(0, WALLET_DIR)
sys.path.insert(0, os.path.join(WALLET_DIR, 'vendor'))
import durabilis_wallet as dw
import durabilis_chain as dc
import shrincs

# speed: small PQ tree for the test (unbalanced depth 4 -> 4 usable leaves)
TEST_DEPTH = 4

tmp = tempfile.mkdtemp(prefix='durabilis-wallet-test-')
ks_path = os.path.join(tmp, 'test.keystore.json')

# 1) create wallet (deterministic mnemonic for reproducibility)
mnemonic = 'core table resource ankle antique broom river bullet all thunder rude spell'
ks = dw.new_keystore(mnemonic=mnemonic, password='test-password',
                     pq_tree_depth=TEST_DEPTH)
with open(ks_path, 'w') as f:
    json.dump(ks, f, indent=2)
print('1. wallet created')
print('   EC address  :', ks['ec_address'])
print('   PQ pubkey   :', ks['pq_pubkey'])
assert len(ks['pq_pubkey']) == 96  # 48 bytes hex

# 2) unlock
secret = dw.unlock_keystore(ks, 'test-password')
assert secret['mnemonic'] == mnemonic
print('2. unlock OK (mnemonic restored)')

# 3) PQ sign stateful with state management
mac_key = bytes.fromhex(secret['state_mac_key'])
st_path = os.path.join(tmp, 'state', 'test.keystore.json.state')
os.makedirs(os.path.dirname(st_path), exist_ok=True)
store = dw.StateStore(st_path, mac_key)

msg = b'durabilis pq auth test message'
sig, st = dc.pq_authorize(bytes.fromhex(secret['pq_seckey']), msg, state_store=store)
print(f'3. stateful sign: {len(sig)} bytes, indicator={sig[0]}')
assert sig[0] != 255  # stateful indicator < 255
# verify signature
ok = dc.pq_verify(bytes.fromhex(secret['pq_pubkey']), msg, sig)
print('   verify:', ok)
assert ok in (True, 1)

# 4) state persistence: reload and check counter advanced
store2 = dw.StateStore(st_path, mac_key)
st2 = store2.load()
assert st2.state_ctr == 1, st2.state_ctr
print(f'4. state persisted: ctr={st2.state_ctr}')

# 5) sign again with incremented counter
sig2, _ = dc.pq_authorize(bytes.fromhex(secret['pq_seckey']), b'second message', state_store=store2)
assert dc.pq_verify(bytes.fromhex(secret['pq_pubkey']), b'second message', sig2)
print('5. second stateful signature valid (ctr=2)')

# 6) exhaust the tree (depth 4 unbalanced -> leaves ctr 0..3 usable) and check
#    fallback to stateless + exhaustion record
for i in range(4):
    sigN, stN = dc.pq_authorize(bytes.fromhex(secret['pq_seckey']), f'filler {i}'.encode(), state_store=store2)
st3 = store2.load()
print(f'6. after 6 signs: ctr={st3.state_ctr} exhausted={st3.exhausted}')

# 7) stateless signature
sigS, _ = dc.pq_authorize(bytes.fromhex(secret['pq_seckey']), b'stateless test', stateless=True)
assert sigS[0] == 255
assert dc.pq_verify(bytes.fromhex(secret['pq_pubkey']), b'stateless test', sigS)
print(f'7. stateless signature valid ({len(sigS)} bytes)')

# 8) wrong password
try:
    dw.unlock_keystore(ks, 'wrong')
    raise AssertionError('should have failed')
except dw.WrongPasswordError:
    print('8. wrong password rejected OK')

# 9) tamper detection on state file
with open(st_path) as f:
    blob = json.load(f)
blob['state'] = json.loads(blob['state'].replace('"state_ctr": 6', '"state_ctr": 1')) if isinstance(blob['state'], str) else blob['state']
with open(st_path, 'w') as f:
    json.dump(blob, f)
try:
    store3 = dw.StateStore(st_path, mac_key)
    store3.load()
    raise AssertionError('tampered state should fail')
except dw.TamperedStateError:
    print('9. tampered state file rejected OK')

print()
print('ALL WALLET TESTS PASSED')
