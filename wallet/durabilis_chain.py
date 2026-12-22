#!/usr/bin/env python3
"""
Durabilis Wallet — part 2: chain client, PQ authorization, CLI.

Chain interactions use JSON-RPC over HTTPS to BNB Smart Chain public nodes
(eth_account signing, gas estimation). Contracts: DurabilisToken (BEP-20),
QuantumRegistry (BIP 363 pubkey directory), DurabilisPresale.
"""
import json as _json
import os
import time
import urllib.request

from durabilis_wallet import (
    NETWORKS, PQ_CONTEXT, StateStore, PQState, TamperedStateError,
    WrongPasswordError, unlock_keystore, new_keystore,
    generate_mnemonic, validate_mnemonic,
    PQ_TREE_SHAPE, PQ_TREE_DEPTH,
)
import shrincs

# --- low-level JSON-RPC -----------------------------------------------------
class RPC:
    def __init__(self, endpoint, chain_id):
        self.endpoint = endpoint
        self.chain_id = chain_id
        self._id = 0

    def call(self, method, params=None):
        self._id += 1
        req = {'jsonrpc': '2.0', 'id': self._id, 'method': method}
        if params is not None:
            req['params'] = params
        data = _json.dumps(req).encode()
        r = urllib.request.Request(self.endpoint, data=data,
                                   headers={'Content-Type': 'application/json'})
        with urllib.request.urlopen(r, timeout=30) as resp:
            out = _json.loads(resp.read())
        if 'error' in out:
            raise RPCError(out['error'])
        return out['result']

class RPCError(Exception):
    pass


# --- contract bindings -------------------------------------------------------
# PyInstaller one-file builds extract bundled resources under sys._MEIPASS.
# Keep source-tree execution and frozen execution on the same resource layout.
if getattr(__import__('sys'), 'frozen', False):
    BUILD_DIR = os.path.join(__import__('sys')._MEIPASS, 'contracts', 'build')
else:
    BUILD_DIR = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'contracts', 'build'))

def _load_abi(name):
    with open(os.path.join(BUILD_DIR, f'{name}.abi.json')) as f:
        return _json.load(f)

class Contract:
    def __init__(self, rpc, address, abi):
        self.rpc = rpc
        self.address = address
        self.abi = abi

    def encode_call(self, fn_name, args):
        fn = next(f for f in self.abi if f.get('type') == 'function' and f['name'] == fn_name)
        from eth_abi import encode as abi_encode
        from eth_utils import function_abi_to_4byte_selector
        types = [i['type'] for i in fn['inputs']]
        return '0x' + (function_abi_to_4byte_selector(fn) + abi_encode(types, list(args))).hex()

    def view(self, fn_name, args=()):
        data = self.encode_call(fn_name, args)
        return self.rpc.call('eth_call', [{'to': self.address, 'data': data}, 'latest'])

    def send(self, fn_name, args, account, value=0):
        from eth_account import Account as A
        data = self.encode_call(fn_name, args)
        gas = int(self.rpc.call('eth_estimateGas', [{'from': account.address, 'to': self.address, 'data': data, 'value': hex(value)}], 'latest'), 16)
        nonce = int(self.rpc.call('eth_getTransactionCount', [account.address, 'latest']), 16)
        tx = {'to': self.address, 'data': data, 'value': value,
              'gas': gas, 'gasPrice': 10 ** 9 * 3,
              'nonce': nonce, 'chainId': self.rpc.chain_id}
        signed = A.sign_transaction(tx, account.key)
        self.rpc.call('eth_sendRawTransaction', [signed.raw_transaction.hex()])
        return '0x' + signed.hash.hex()


# --- PQ authorization -------------------------------------------------------
def pq_authorize(seckey, message: bytes, state_store=None, stateless=False):
    """Produce a SHRINCS signature with BIP 363 state management.

    Stateful operations hold an inter-process lock from state loading through
    signing, preventing concurrent callers from selecting the same leaf.
    The counter is durably committed before the signer is invoked.
    """
    if stateless or state_store is None:
        sig = shrincs.shrincs_sign(message, PQ_CONTEXT, seckey, None, None)
        if isinstance(sig, shrincs.Err):
            raise RuntimeError(f'SHRINCS sign failed: {sig}')
        return sig, None

    with state_store.locked():
        st = state_store.load_or_default()
        if st.exhausted:
            sig = shrincs.shrincs_sign(message, PQ_CONTEXT, seckey, None, None)
            if isinstance(sig, shrincs.Err):
                raise RuntimeError(f'SHRINCS sign failed: {sig}')
            return sig, st

        # Commit the selected leaf as consumed before invoking the signer.
        ctr = st.state_ctr
        st.state_ctr += 1
        st.last_signature_at = time.time()
        if st.state_ctr > MAX_STATEFUL:
            st.exhausted = True
        state_store.save(st)
        sig = shrincs.shrincs_sign(message, PQ_CONTEXT, seckey, ctr, None)
        if isinstance(sig, shrincs.Err):
            st.exhausted = True
            state_store.save(st)
            sig = shrincs.shrincs_sign(message, PQ_CONTEXT, seckey, None, None)
        if isinstance(sig, shrincs.Err):
            raise RuntimeError(f'SHRINCS sign failed: {sig}')
        return sig, st

MAX_STATEFUL = 255  # unbalanced tree depth 255 = 255 usable leaves

def pq_verify(pubkey, message, signature) -> bool:
    return shrincs.shrincs_verify(message, signature, PQ_CONTEXT, pubkey)
