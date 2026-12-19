#!/usr/bin/env python3
"""Durabilis Wallet — part 3: command-line interface."""
import argparse
import getpass
import json
import os
import sys

WALLET_DIR = os.path.dirname(os.path.abspath(__file__))

sys.path.insert(0, WALLET_DIR)
from durabilis_wallet import (
    NETWORKS, WrongPasswordError, TamperedStateError,
    new_keystore, unlock_keystore, generate_mnemonic, validate_mnemonic,
    mnemonic_to_seed, StateStore, PQState,
)
from durabilis_chain import (
    RPC, Contract, pq_authorize, pq_verify, MAX_STATEFUL, _load_abi,
)


def _password(confirm=False):
    p = getpass.getpass('Password: ')
    if confirm:
        p2 = getpass.getpass('Confirm password: ')
        if p != p2:
            sys.exit('passwords do not match')
    return p


def _save(path, ks):
    with open(path, 'w') as f:
        json.dump(ks, f, indent=2)
    os.chmod(path, 0o600)


def _unlock(path):
    with open(path) as f:
        ks = json.load(f)
    pw = getpass.getpass('Password: ')
    try:
        secret = unlock_keystore(ks, pw)
    except WrongPasswordError:
        sys.exit('wrong password (or corrupted keystore)')
    return ks, secret


def _state_store(secret, wallet_path):
    """Durable PQ state store next to the keystore file."""
    mac_key = bytes.fromhex(secret['state_mac_key'])
    st_dir = os.path.join(os.path.dirname(os.path.abspath(wallet_path)), 'state')
    os.makedirs(st_dir, exist_ok=True)
    st_path = os.path.join(st_dir, os.path.basename(wallet_path) + '.state')
    return StateStore(st_path, mac_key)


def cmd_new(args):
    path = os.path.expanduser(args.file)
    if os.path.exists(path):
        sys.exit(f'{path} exists; refusing to overwrite')
    mnemonic = args.mnemonic or None
    pw = _password(confirm=True)
    ks = new_keystore(mnemonic=mnemonic, password=pw)
    _save(path, ks)
    print(f'Durabilis wallet created: {path}')
    print(f'  EC address   : {ks["ec_address"]}')
    print(f'  PQ public key : {ks["pq_pubkey"]}')
    if not args.mnemonic:
        secret = unlock_keystore(ks, pw)
        print(f'  BIP 39 mnemonic (WRITE DOWN, never share):')
        print(f'    {secret["mnemonic"]}')


def cmd_show(args):
    ks, secret = _unlock(os.path.expanduser(args.file))
    print(f'keystore format : {ks["format"]}')
    print(f'EC address      : {ks["ec_address"]}')
    print(f'PQ pubkey       : {ks["pq_pubkey"]}')
    print(f'PQ tree         : shape={ks["pq_tree"]["shape"]} depth={ks["pq_tree"]["depth"]}')
    st = _state_store(secret, args.file)
    s = st.load_or_default()
    print(f'stateful sigs issued : {s.state_ctr}  (exhausted: {s.exhausted})')
    print(f'stateless budget     : 2^40 signatures')


def cmd_pq_sign(args):
    ks, secret = _unlock(os.path.expanduser(args.file))
    message = args.message.encode()
    st = _state_store(secret, args.file)
    sig, used_state = pq_authorize(bytes.fromhex(secret['pq_seckey']), message,
                                   state_store=st, stateless=args.stateless)
    kind = 'stateless' if sig[0] == 255 else 'stateful'
    print(f'SHRINCS signature ({kind}, {len(sig)} bytes):')
    print(sig.hex())
    if used_state:
        print(f'state counter now {used_state.state_ctr} (durable store-then-sign)')


def cmd_pq_verify(args):
    pk = bytes.fromhex(args.pubkey)
    sig = bytes.fromhex(args.signature)
    ok = pq_verify(pk, args.message.encode(), sig)
    print('VALID' if ok else 'INVALID')
    sys.exit(0 if ok else 1)


def cmd_balance(args):
    ks, secret = _unlock(os.path.expanduser(args.file))
    net = NETWORKS[args.network]
    rpc = RPC(net['rpc'], net['chain_id'])
    wei = int(rpc.call('eth_getBalance', [ks['ec_address'], 'latest']), 16)
    print(f'{ks["ec_address"]} @ {args.network}: {wei / 1e18:.9f} BNB')
    if args.token:
        tok = Contract(rpc, args.token, _load_abi('DurabilisToken'))
        raw = tok.view('balanceOf', [ks['ec_address']])
        bal = int(raw, 16) if isinstance(raw, str) else int.from_bytes(raw, 'big')
        print(f'DURA balance: {bal / 1e18:,.2f}')


def cmd_transfer(args):
    ks, secret = _unlock(os.path.expanduser(args.file))
    from eth_account import Account
    acct = Account.from_key(secret['ec_priv'])
    net = NETWORKS[args.network]
    rpc = RPC(net['rpc'], net['chain_id'])
    tok = Contract(rpc, args.token, _load_abi('DurabilisToken'))
    raw = tok.send('transfer', [args.to, int(args.amount * 10**18)], acct)
    print(f'transfer tx: {raw}')


def cmd_bind(args):
    ks, secret = _unlock(os.path.expanduser(args.file))
    from eth_account import Account
    acct = Account.from_key(secret['ec_priv'])
    net = NETWORKS[args.network]
    rpc = RPC(net['rpc'], net['chain_id'])
    reg = Contract(rpc, args.registry, _load_abi('QuantumRegistry'))
    pq_pk = bytes.fromhex(ks['pq_pubkey'])
    raw = reg.send('bind', [pq_pk], acct)
    print(f'PQ bind tx: {raw}')


def cmd_contribute(args):
    ks, secret = _unlock(os.path.expanduser(args.file))
    from eth_account import Account
    acct = Account.from_key(secret['ec_priv'])
    net = NETWORKS[args.network]
    rpc = RPC(net['rpc'], net['chain_id'])
    presale = Contract(rpc, args.presale, _load_abi('DurabilisPresale'))
    raw = presale.send('contribute', [], acct, value=int(args.bnb * 10**18))
    print(f'presale contribution tx: {raw}')


def cmd_claim(args):
    ks, secret = _unlock(os.path.expanduser(args.file))
    from eth_account import Account
    acct = Account.from_key(secret['ec_priv'])
    net = NETWORKS[args.network]
    rpc = RPC(net['rpc'], net['chain_id'])
    presale = Contract(rpc, args.presale, _load_abi('DurabilisPresale'))
    raw = presale.send('claim', [], acct)
    print(f'claim tx: {raw}')


def main():
    ap = argparse.ArgumentParser(prog='durabilis-wallet',
                                 description='Durabilis hybrid PQ wallet (BIP 363 / SHRINCS)')
    sub = ap.add_subparsers(dest='cmd', required=True)

    p = sub.add_parser('new', help='create a new wallet')
    p.add_argument('--file', default='durabilis.keystore.json')
    p.add_argument('--mnemonic', help='restore from an existing BIP 39 mnemonic')
    p.set_defaults(func=cmd_new)

    p = sub.add_parser('show', help='show wallet info')
    p.add_argument('--file', default='durabilis.keystore.json')
    p.set_defaults(func=cmd_show)

    p = sub.add_parser('pq-sign', help='sign a message with SHRINCS (BIP 363)')
    p.add_argument('--file', default='durabilis.keystore.json')
    p.add_argument('message')
    p.add_argument('--stateless', action='store_true',
                   help='skip the stateful path, use the 5777B stateless signature')
    p.set_defaults(func=cmd_pq_sign)

    p = sub.add_parser('pq-verify', help='verify a SHRINCS signature')
    p.add_argument('pubkey')   # 48-byte hex
    p.add_argument('signature')  # hex
    p.add_argument('message')
    p.set_defaults(func=cmd_pq_verify)

    p = sub.add_parser('balance', help='BNB + DURA balance')
    p.add_argument('--file', default='durabilis.keystore.json')
    p.add_argument('--network', default='testnet', choices=list(NETWORKS),
                   help='network (default: testnet; mainnet requires explicit selection)')
    p.add_argument('--token', help='DURA token address')
    p.set_defaults(func=cmd_balance)

    p = sub.add_parser('transfer', help='send DURA')
    p.add_argument('--file', default='durabilis.keystore.json')
    p.add_argument('--network', default='testnet', choices=list(NETWORKS),
                   help='network (default: testnet; mainnet requires explicit selection)')
    p.add_argument('--token', required=True)
    p.add_argument('to')
    p.add_argument('amount', type=float)
    p.set_defaults(func=cmd_transfer)

    p = sub.add_parser('bind', help='bind the PQ pubkey in the QuantumRegistry')
    p.add_argument('--file', default='durabilis.keystore.json')
    p.add_argument('--network', default='testnet', choices=list(NETWORKS),
                   help='network (default: testnet; mainnet requires explicit selection)')
    p.add_argument('--registry', required=True)
    p.set_defaults(func=cmd_bind)

    p = sub.add_parser('contribute', help='contribute BNB to the presale')
    p.add_argument('--file', default='durabilis.keystore.json')
    p.add_argument('--network', default='testnet', choices=list(NETWORKS),
                   help='network (default: testnet; mainnet requires explicit selection)')
    p.add_argument('--presale', required=True)
    p.add_argument('bnb', type=float)
    p.set_defaults(func=cmd_contribute)

    p = sub.add_parser('claim', help='claim purchased DURA')
    p.add_argument('--file', default='durabilis.keystore.json')
    p.add_argument('--network', default='testnet', choices=list(NETWORKS),
                   help='network (default: testnet; mainnet requires explicit selection)')
    p.add_argument('--presale', required=True)
    p.set_defaults(func=cmd_claim)

    args = ap.parse_args()
    global path_used
    path_used = args.file
    args.func(args)


if __name__ == '__main__':
    main()
