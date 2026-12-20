# Durabilis Deployment Guide

Step-by-step deployment of the three contracts to BNB Smart Chain and wiring
the website + wallet to them.

## 0. Prerequisites

- Node with an RPC endpoint for BNB Smart Chain (own node or a provider).
- A deployer account with BNB for gas (contracts are small; ~0.02 BNB is
  plenty at 3 gwei).
- solc 0.8.28 (this repository's `contracts/build/` already contains the
  compiled artifacts, or recompile with `scripts/compile_contracts.py`).
- Python 3.10+ with `eth-account`, `eth-abi`, `cryptography`.

## 1. Deploy order

Deploy in this exact order (the registry takes the token address; the presale
takes all three):

1. **DurabilisToken** — no constructor args.
2. **QuantumRegistry** — constructor `(token, adminSafe)`.
3. **DurabilisPresale** — constructor `(token, pqRegistry, treasury, treasurySafe, adminSafe, opensAt, closesAt)`.

## 2. Deployment (Python)

```python
from eth_account import Account
from durabilis_chain import RPC, Contract, _load_abi

acct = Account.from_key(HEX_PRIVATE_KEY)
rpc = RPC('https://bsc-dataseed.binance.org', 56)

def deploy(name, args):
    with open(f'../contracts/build/{name}.bin') as f:
        bytecode = f.read().strip()
    with open(f'../contracts/build/{name}.abi.json') as f:
        import json; abi = json.load(f)
    ctor = ''  # encode args if any
    tx = {'from': acct.address, 'data': '0x' + bytecode + ctor,
          'gas': 3_000_000, 'gasPrice': 3 * 10**9,
          'nonce': rpc.call('eth_getTransactionCount', [acct.address, 'latest']),
          'chainId': 56}
    from eth_abi import encode as abi_encode
    # ... sign & send; receipt['contract_address'] is the deployed address
```

(A production deployment script is intentionally not included yet. Do not deploy to mainnet until the contracts, token economics, and signing flows have been reviewed and independently audited.)

Record the three addresses.

## 3. Post-deployment setup

1. **Fund the presale.** The token deployer holds all 1B DURA. Transfer the
   presale allocation to the presale contract:
   `token.transfer(presale, 300_000_000e18)`.
2. **Set treasury addresses.** `treasury` (token rescue recipient) and
   `treasurySafe` (BNB sweep recipient) are constructor-immutable; choose
   them before deploying (a multisig is recommended).
3. **Presale schedule.** `opensAt`/`closesAt` are constructor args (unix
   seconds). The presale accepts contributions only inside that window.

## 4. Wire the website

Edit `website/index.html` `CONFIG`:

```js
tokenAddress:     '0x…',   // DurabilisToken
presaleAddress:   '0x…',   // DurabilisPresale
registryAddress: '0x…',   // QuantumRegistry
```

Then host `index.html` anywhere static (any web server, IPFS, or BNB
Chain-domain fronting a bucket). No build step; the page is self-contained.

## 5. Wire the wallet

```bash
cd wallet
python3 durabilis_cli.py bind --registry 0x… --file my.keystore.json   # register PQ key
python3 durabilis_cli.py contribute --presale 0x… --file my.keystore.json 0.5
python3 durabilis_cli.py claim --presale 0x… --file my.keystore.json
```

## 6. Verify the deployment

```bash
python3 -m pytest -q                         # portable baseline tests
python scripts/manual_tests/test_shrincs.py  # extended SHRINCS checks
python scripts/manual_tests/test_wallet.py  # wallet + state checks (requires dependencies)
python scripts/manual_tests/test_contracts.py # local EVM lifecycle (requires eth-tester)
python scripts/manual_tests/test_integration.py # full-stack local EVM (requires eth-tester)
```

On-chain smoke checks: `token.totalSupply() == 1e9 ether`,
`presale.PRESALE_ALLOCATION() == 300_000_000 ether`,
`presale.PQ_BONUS_BPS() == 1200`, and
`presale.stageRates(0) > presale.stageRates(1) > presale.stageRates(2)`.
Before any raise, `presale.quote(1e18) == presale.stageRates(0)`.

## 7. Operational checklist

- [ ] `totalSupply` reads exactly 1,000,000,000 DURA
- [ ] Presale holds ≥ 300M DURA before opening (the allocation ceiling includes potential PQ bonuses)
- [ ] `adminSafe` is a deployed Gnosis Safe-compatible multisig with at least two owners and a threshold of 2 or more you control
- [ ] `treasurySafe` is a multisig you control
- [ ] `opensAt` is in the future at deploy time; `closesAt > opensAt`
- [ ] Website `CONFIG` addresses match the deployed contracts
- [ ] `finalize()` executed after close (or hard cap) with soft cap met; claims open
- [ ] If soft cap missed: `enableRefunds()` and communicate the refund path
