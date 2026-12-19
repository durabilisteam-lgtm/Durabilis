#!/usr/bin/env python3
"""Round-trip test of the SHRINCS reference implementation (stateful + stateless).

Uses the vendored BIP 363 reference implementation from wallet/vendor/.
"""
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
WALLET_DIR = os.path.join(ROOT, 'wallet')
sys.path.insert(0, os.path.join(WALLET_DIR, 'vendor'))
import shrincs

msg = b'This is a test message'
ctx = b'durabilis-test'

# 1) Stateless path (SLH-DSA based) — state_ctr=None
print('=== Stateless (SLH-DSA-based) path ===')
t0 = time.time()
kp = shrincs.shrincs_keygen(os.urandom(48), bytes([shrincs.FXMSS_SHAPE_UNBALANCED, 4]))
assert not isinstance(kp, shrincs.Err), kp
sk, pk = kp
print(f'keygen: pk={pk.hex()[:24]}… ({time.time()-t0:.2f}s)')
assert len(pk) == 48

t0 = time.time()
res = shrincs.shrincs_sign(msg, ctx, sk, None, None)
assert not isinstance(res, shrincs.Err), res
sig = res
print(f'sign: len={len(sig)}B ({time.time()-t0:.2f}s)')
assert len(sig) == shrincs.SHRINCS_SL_SIGNATURE_SIZE  # 5777

t0 = time.time()
ok = shrincs.shrincs_verify(msg, sig, ctx, pk)
print(f'verify: {ok} ({time.time()-t0:.2f}s)')
assert ok in (True, 1)

# 2) Stateful path (FXMSS) — state_ctr=0
print()
print('=== Stateful (FXMSS) path ===')
t0 = time.time()
res2 = shrincs.shrincs_sign(msg, ctx, sk, 0, None)
assert not isinstance(res2, shrincs.Err), res2
sig2 = res2
print(f'sign: len={len(sig2)}B ({time.time()-t0:.2f}s)')
assert shrincs.SHRINCS_SF_SIGNATURE_SIZE_MIN <= len(sig2) <= shrincs.SHRINCS_SF_SIGNATURE_SIZE_MAX

t0 = time.time()
ok2 = shrincs.shrincs_verify(msg, sig2, ctx, pk)
print(f'verify: {ok2} ({time.time()-t0:.2f}s)')
assert ok2 in (True, 1)

# 3) Determinism: stateful signing is deterministic
res2b = shrincs.shrincs_sign(msg, ctx, sk, 0, None)
assert not isinstance(res2b, shrincs.Err)
print(f'determinism check (stateful): {res2b == sig2}')
assert res2b == sig2

# 4) Negative tests: tamper / wrong message / wrong context must fail
bad = bytearray(sig); bad[10] ^= 0x01
assert shrincs.shrincs_verify(msg, bytes(bad), ctx, pk) in (False, 0)
bad2 = bytearray(sig2); bad2[10] ^= 0x01
assert shrincs.shrincs_verify(msg, bytes(bad2), ctx, pk) in (False, 0)
assert shrincs.shrincs_verify(b'different message', sig, ctx, pk) in (False, 0)
assert shrincs.shrincs_verify(msg, sig, b'other-ctx', pk) in (False, 0)
print('tamper / wrong-message / wrong-context all rejected')

print()
print('ALL SHRINCS TESTS PASSED')
