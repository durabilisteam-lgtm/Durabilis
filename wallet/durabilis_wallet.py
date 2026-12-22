#!/usr/bin/env python3
"""
Durabilis Wallet — a hybrid post-quantum wallet for BNB Smart Chain.

Implements BIP 363 (SHRINCS) post-quantum authorization in the exact
application-layer scope the BIP defines:
  * 48-byte SHRINCS public keys (pk_seed ‖ sl_root ‖ sf_root)
  * stateful (FXMSS) and stateless (SLH-DSA-based) signatures
  * BIP 363 state management: store-then-sign, durable state file, exhaustion
    records, counter-reuse protection (see docs/protocol.md)

Every wallet is dual-key:
  * EC key (secp256k1, BIP 39/32/44) — signs BNB Chain transactions
  * SHRINCS key — signs authorization challenges (post-quantum)

Layout of this file:
  1. pq.py-like: vendored shrincs import + state manager
  2. keystore: encrypted BIP 39 mnemonic + PQ secret + state
  3. chain: JSON-RPC client + contract bindings (token/registry/presale)
  4. CLI
"""
import argparse
import getpass
import json
import os
import sys
import secrets
import hashlib
import hmac
import time
from contextlib import contextmanager
from dataclasses import dataclass

# -- vendored BIP 363 reference implementation ------------------------------
VENDOR_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'vendor')
sys.path.insert(0, VENDOR_DIR)
import shrincs  # BIP 363 reference implementation (v0.2.0, CC0/MIT)

try:
    from eth_account import Account
    from eth_account.messages import encode_defunct
except ImportError:
    Account = None  # EC account features degrade gracefully offline

BIP39_PATH = os.path.join(VENDOR_DIR, 'bip39-english.txt')
NETWORKS = {
    'mainnet': {'rpc': 'https://bsc-dataseed.binance.org', 'chain_id': 56, 'explorer': 'https://bscscan.com'},
    'testnet': {'rpc': 'https://data.bnbchain.org', 'chain_id': 97, 'explorer': 'https://testnet.bscscan.com'},
    'localnet': {'rpc': 'http://127.0.0.1:8545', 'chain_id': 1337, 'explorer': ''},
}

DEFAULT_DERIVATION = "m/44'/60'/0'/0/0"
PQ_CONTEXT = b'durabilis'  # SHRINCS ctx parameter — fixed by Durabilis protocol
PQ_TREE_SHAPE = shrincs.FXMSS_SHAPE_UNBALANCED
PQ_TREE_DEPTH = 255  # max-leaf-budget unbalanced tree (UXMSS-254 shape)


# ============================================================
# BIP 39 mnemonic (self-contained: no external deps)
# ============================================================
_BIP39_WORDS = None

def _bip39_wordlist():
    global _BIP39_WORDS
    if _BIP39_WORDS is None:
        with open(BIP39_PATH, encoding='utf-8') as f:
            _BIP39_WORDS = [w.strip() for w in f if w.strip()]
        assert len(_BIP39_WORDS) == 2048
    return _BIP39_WORDS

def _pbkdf2(password, salt, iterations):
    return hashlib.pbkdf2_hmac('sha256', password, salt, iterations)

def generate_mnemonic(strength_bits=128):
    entropy = secrets.token_bytes(strength_bits // 8)
    return entropy_to_mnemonic(entropy)

def entropy_to_mnemonic(entropy):
    wl = _bip39_wordlist()
    bits = bin(int.from_bytes(entropy, 'big'))[2:].zfill(len(entropy) * 8)
    checksum_bits = len(entropy) * 8 // 32
    digest = hashlib.sha256(entropy).digest()
    bits += bin(int.from_bytes(digest, 'big'))[2:].zfill(256)[:checksum_bits]
    words = []
    for i in range(len(bits) // 11):
        idx = int(bits[i * 11:(i + 1) * 11], 2)
        words.append(wl[idx])
    return ' '.join(words)

def mnemonic_to_entropy(mnemonic):
    wl = _bip39_wordlist()
    wmap = {w: i for i, w in enumerate(wl)}
    words = mnemonic.split()
    if len(words) not in (12, 15, 18, 21, 24):
        raise ValueError('invalid mnemonic length')
    idxs = []
    for w in words:
        if w not in wmap:
            raise ValueError(f'unknown word: {w}')
        idxs.append(wmap[w])
    bits = ''.join(bin(i)[2:].zfill(11) for i in idxs)
    cs = len(bits) // 33  # total bits / 33 = checksum bits
    entropy_len = len(bits) - cs
    entropy = int(bits[:entropy_len], 2).to_bytes(entropy_len // 8, 'big')
    checksum = bits[entropy_len:]
    digest = hashlib.sha256(entropy).digest()
    want = bin(int.from_bytes(digest, 'big'))[2:].zfill(256)[:cs]
    if checksum != want:
        raise ValueError('mnemonic checksum invalid')
    return entropy

def mnemonic_to_seed(mnemonic, passphrase=''):
    # BIP 39: PBKDF2-HMAC-SHA512, 2048 iterations, 64-byte seed
    return hashlib.pbkdf2_hmac('sha512', mnemonic.encode('utf-8'),
                               ('mnemonic' + passphrase).encode('utf-8'), 2048)

def validate_mnemonic(mnemonic):
    mnemonic_to_entropy(mnemonic)  # raises on any problem
    return True


# ============================================================
# PQ state manager (BIP 363 state-management guide)
# ============================================================
@dataclass
class PQState:
    """Durable SHRINCS signing state for one wallet.

    Rules from the BIP 363 state guide:
      * store-then-sign: increment + fsync BEFORE signing
      * exhaustion records: 'exhausted' beats every counter
      * tamper protection: HMAC over the whole record
    """
    version: int = 1
    state_ctr: int = 0          # stateful signatures issued so far
    exhausted: bool = False     # authenticated record of exhaustion
    last_signature_at: float = 0.0
    last_state_write: float = 0.0

    def to_json(self) -> str:
        return json.dumps({
            'version': self.version,
            'state_ctr': self.state_ctr,
            'exhausted': self.exhausted,
            'last_signature_at': self.last_signature_at,
            'last_state_write': self.last_state_write,
        }, sort_keys=True)

    @classmethod
    def from_json(cls, s):
        d = json.loads(s)
        return cls(**{k: d[k] for k in
                      ('version', 'state_ctr', 'exhausted',
                       'last_signature_at', 'last_state_write')})


class StateStore:
    """Durable file-backed store with HMAC tamper-evidence (store-then-sign)."""

    def __init__(self, path, mac_key):
        self.path = path
        self.mac_key = mac_key

    def _mac(self, payload: bytes) -> str:
        return hmac.new(self.mac_key, payload, hashlib.sha256).hexdigest()

    @contextmanager
    def locked(self):
        """Serialize stateful signing across threads and processes."""
        lock_path = self.path + '.lock'
        lock_dir = os.path.dirname(os.path.abspath(lock_path))
        os.makedirs(lock_dir, exist_ok=True)
        if os.name == 'nt':
            # Windows byte-range locks can fail when concurrent processes open
            # the same lock file. A named kernel mutex provides reliable
            # thread- and process-wide exclusion without sharing a file handle.
            import ctypes
            lock_name = 'Local\\DurabilisState-' + hashlib.sha256(
                os.path.abspath(lock_path).casefold().encode('utf-8')
            ).hexdigest()
            kernel32 = ctypes.WinDLL('kernel32', use_last_error=True)
            kernel32.CreateMutexW.argtypes = (
                ctypes.c_void_p, ctypes.c_bool, ctypes.c_wchar_p
            )
            kernel32.CreateMutexW.restype = ctypes.c_void_p
            kernel32.WaitForSingleObject.argtypes = (ctypes.c_void_p, ctypes.c_uint)
            kernel32.WaitForSingleObject.restype = ctypes.c_uint
            kernel32.ReleaseMutex.argtypes = (ctypes.c_void_p,)
            kernel32.ReleaseMutex.restype = ctypes.c_bool
            kernel32.CloseHandle.argtypes = (ctypes.c_void_p,)
            kernel32.CloseHandle.restype = ctypes.c_bool

            handle = kernel32.CreateMutexW(None, False, lock_name)
            if not handle:
                raise ctypes.WinError(ctypes.get_last_error())
            try:
                wait_result = kernel32.WaitForSingleObject(handle, 0xFFFFFFFF)
                if wait_result not in (0x00000000, 0x00000080):
                    raise ctypes.WinError(ctypes.get_last_error())
                try:
                    yield
                finally:
                    if not kernel32.ReleaseMutex(handle):
                        raise ctypes.WinError(ctypes.get_last_error())
            finally:
                kernel32.CloseHandle(handle)
        else:
            import fcntl
            with open(lock_path, 'a+b') as lock_file:
                fcntl.flock(lock_file.fileno(), fcntl.LOCK_EX)
                try:
                    yield
                finally:
                    fcntl.flock(lock_file.fileno(), fcntl.LOCK_UN)

    def save(self, st: PQState):
        # Include the write timestamp in the authenticated payload before it
        # is written, so the in-memory state and persisted state stay aligned.
        st.last_state_write = time.time()
        state_json = st.to_json()
        payload = state_json.encode()
        blob = json.dumps({'state': state_json, 'mac': self._mac(payload)})
        tmp = self.path + '.tmp'
        with open(tmp, 'w') as f:
            f.write(blob)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, self.path)  # atomic

    def load(self):
        with open(self.path) as f:
            blob = json.load(f)
        payload = blob['state'].encode() if isinstance(blob['state'], str) else json.dumps(blob['state'], sort_keys=True).encode()
        payload = blob['state'] if isinstance(blob['state'], str) else payload
        # recompute mac over canonical json string
        canon = blob['state'] if isinstance(blob['state'], str) else json.dumps(blob['state'], sort_keys=True)
        if not hmac.compare_digest(self._mac(canon.encode()), blob['mac']):
            raise TamperedStateError(self.path)
        return PQState.from_json(canon)

    def load_or_default(self):
        if os.path.exists(self.path):
            return self.load()
        return PQState()

class TamperedStateError(Exception):
    pass


# ============================================================
# Keystore (encrypted wallet file)
# ============================================================
KEK_ROUNDS = 100_000

def _derive_kek(password, salt):
    return hashlib.pbkdf2_hmac('sha256', password.encode(), salt, KEK_ROUNDS)

def _aes_encrypt(key, plaintext):
    # AES-256-GCM via cryptography lib (fallback: ChaCha20 unavailable -> error)
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    nonce = secrets.token_bytes(12)
    ct = AESGCM(key).encrypt(nonce, plaintext, None)
    return nonce + ct

def _aes_decrypt(key, blob):
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    nonce, ct = blob[:12], blob[12:]
    return AESGCM(key).decrypt(nonce, ct, None)

def new_keystore(mnemonic=None, password=None, derivation=DEFAULT_DERIVATION,
                 pq_tree_depth=PQ_TREE_DEPTH) -> dict:
    """Create a fresh dual-key wallet keystore dict (not yet written to disk)."""
    if mnemonic is None:
        mnemonic = generate_mnemonic(128)
    validate_mnemonic(mnemonic)
    password = password if password is not None else getpass.getpass('Password: ')
    seed = mnemonic_to_seed(mnemonic)

    # EC key: BIP 32/44 path via eth-account
    Account.enable_unaudited_hdwallet_features()
    acct = Account.from_mnemonic(mnemonic, account_path=derivation)
    ec_priv = acct.key
    ec_addr = acct.address

    # PQ key: derive the 48-byte SHRINCS seed from the SAME BIP 39 seed (deterministic)
    pq_seed = hmac.new(b'durabilis-pq/v1', seed, hashlib.sha512).digest()[:48]
    kp = shrincs.shrincs_keygen(pq_seed, bytes([PQ_TREE_SHAPE, pq_tree_depth]))
    if isinstance(kp, shrincs.Err):
        raise RuntimeError(f'SHRINCS keygen failed: {kp}')
    sk, pk = kp

    # PQ state MAC key derived from the PQ seed
    state_mac_key = hmac.new(b'durabilis-state-mac/v1', pq_seed, hashlib.sha256).digest()

    salt = secrets.token_bytes(16)
    kek = _derive_kek(password, salt)
    secret = json.dumps({
        'mnemonic': mnemonic,
        'ec_priv': ec_priv.hex(),
        'pq_seed': pq_seed.hex(),
        'pq_seckey': sk.hex(),
        'pq_pubkey': pk.hex(),
        'state_mac_key': state_mac_key.hex(),
    }).encode()
    enc = _aes_encrypt(kek, secret)

    return {
        'format': 'durabilis-keystore/v1',
        'derivation': derivation,
        'ec_address': ec_addr,
        'pq_pubkey': pk.hex(),
        'pq_tree': {'shape': PQ_TREE_SHAPE, 'depth': pq_tree_depth},
        'kdf': {'algo': 'pbkdf2-sha256', 'rounds': KEK_ROUNDS, 'salt': salt.hex()},
        'ciphertext': enc.hex(),
    }


def unlock_keystore(ks, password):
    salt = bytes.fromhex(ks['kdf']['salt'])
    kek = _derive_kek(password, salt)
    try:
        pt = _aes_decrypt(kek, bytes.fromhex(ks['ciphertext']))
    except Exception:
        raise WrongPasswordError()
    return json.loads(pt.decode())


class WrongPasswordError(Exception):
    pass
