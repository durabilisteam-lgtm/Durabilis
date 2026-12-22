# Durabilis

**Post-quantum authorization wallet and fixed-supply token for BNB Smart Chain.**

- **Name:** Durabilis · **Symbol:** DURA · **Standard:** BEP-20 (Binance Network)
- **Total supply:** exactly **1,000,000,000 DURA** (fixed at deployment, no mint function)
- **Post-quantum scheme:** BIP 363 — **SHRINCS** (hash-based, semi-stateful, SHA-256 only)
- **Repository layout:** contracts (Solidity 0.8.28), wallet (Python CLI), website (presale dApp), tests, docs

## What "BIP 363 accordance" means here

BIP 363 (assigned Dec 15, 2026; draft v0.2.0) specifies SHRINCS as an
**application-layer** post-quantum signature scheme — key generation, signing
and verification. It deliberately does **not** (yet) define Bitcoin Script
integration, output types, or consensus changes; those are future BIPs.
Durabilis keeps exactly that scope and ports it to BNB Smart Chain:

1. `QuantumRegistry` stores each address's 48-byte SHRINCS public key on-chain
   (hash on-chain, raw key in events).
2. The wallet produces SHRINCS signatures over the domain-separated v2 registry
   challenge, which binds the wallet address, registry contract, current nonce,
   and chain ID. A trusted off-chain verifier checks the signature; the
   registry's multisig administrator attests the result on-chain. This is an
   explicit trusted-attestor model, not trustless on-chain verification.
3. Full state management follows the BIP 363 state guide: store-then-sign,
   durable counters, exhaustion records, stateless fallback.

## Downloadable wallet builds

The wallet is currently a **command-line application**, not a graphical desktop wallet. The GitHub Actions workflow in `.github/workflows/wallet-release.yml` builds standalone Windows, Linux, and macOS packages when a `wallet-v*` tag is pushed. The website download page reads the latest GitHub Release; configure `website/downloads-config.js` with the public `OWNER/REPOSITORY` first. Initial packages are unsigned and unaudited. Community testing must use disposable wallets and BSC testnet only.

## Quick start

```bash
cd wallet
python3 durabilis_cli.py new --file my.keystore.json
python3 durabilis_cli.py pq-sign --file my.keystore.json "hello quantum"
python3 durabilis_cli.py pq-verify <pq_pubkey_hex> <sig_hex> "hello quantum"
```

Dependencies and reproducible setup are defined in `requirements.txt` and
`package.json`. On Windows 11, see `docs/windows-setup.md`. Compile contracts with
`npm install` followed by `python scripts/compile_contracts.py` (solc-js 0.8.28).
Run the portable baseline suite with `python -m pytest -q`.

## Repository layout

| Path | Contents |
|---|---|
| `contracts/` | `DurabilisToken.sol`, `QuantumRegistry.sol`, `DurabilisPresale.sol` + `build/` artifacts |
| `wallet/` | `durabilis_wallet.py` (keystore, BIP 39, PQ state), `durabilis_chain.py` (RPC + PQ auth), `durabilis_cli.py`, `vendor/shrincs.py` (BIP 363 reference impl) |
| `website/index.html` | Responsive single-file dApp with presale (wallet connect, quote, buy) |
| `tests/` | Portable pytest baseline tests; full EVM and wallet scenario scripts are under `scripts/manual_tests/` |
| `docs/` | whitepaper, protocol, deployment, security |

## Status

The current baseline is **reference/educational software**. The automated pytest suite currently validates the vendored SHRINCS signing and verification paths; it does not yet constitute a full contract, wallet, or production-security audit.

Everything here is **reference/educational software**. The BIP 363 vendored
implementation is the official executable spec (demo-grade, non-constant-time).
No part of this repository is audited production code; do not use with
significant funds.
