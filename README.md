# Durabilis

**Open-source post-quantum identity and authorization research for the BNB ecosystem.**

Durabilis explores an application-layer approach to post-quantum identity using SHRINCS, a hash-based signature scheme associated with BIP 363. The project combines a hybrid wallet, an on-chain public-key registry, a fixed-supply BEP-20 reference token, and reproducible developer tooling.

- **Network:** BNB Smart Chain
- **Token:** Durabilis (DURA), BEP-20, fixed supply of 1,000,000,000
- **Post-quantum scheme:** BIP 363 / SHRINCS reference implementation
- **Core focus:** key binding, nonce-bound challenges, off-chain signature verification, and safe signature-state management

## Project overview
Read the [project presentation](docs/presentation.md) and [technical whitepaper](docs/whitepaper.md).

## What Durabilis does
1. QuantumRegistry records a wallet's 48-byte SHRINCS public key and exposes a nonce-bound authorization challenge.
2. The hybrid wallet uses its standard EVM key for chain transactions and SHRINCS for application-layer authorization.
3. A verifier checks the SHRINCS signature off-chain. A trusted registry attestor can record the result for integrations that need an on-chain verification flag.
4. The DURA token is a fixed-supply BEP-20 reference asset. It is not required to test the post-quantum authorization flow.

Durabilis does **not** change BNB Chain consensus or make ordinary EVM transactions / BEP-20 transfers post-quantum secure.

## Quick start
    cd wallet
    python3 durabilis_cli.py new --file my.keystore.json
    python3 durabilis_cli.py pq-sign --file my.keystore.json "hello quantum"
    python3 durabilis_cli.py pq-verify <pq_pubkey_hex> <sig_hex> "hello quantum"

Dependencies and reproducible setup are defined in requirements.txt and package.json. On Windows 11, see [Windows setup](docs/windows-setup.md).

Compile and test:
    npm install
    python scripts/compile_contracts.py
    python -m pytest -q

For controlled BNB Chain testnet deployment, see [deployment documentation](docs/deployment.md).

## Repository layout
| Path | Contents |
|---|---|
| contracts/ | DurabilisToken.sol and QuantumRegistry.sol |
| wallet/ | Python CLI wallet, keystore, PQ state management and SHRINCS reference implementation |
| website/index.html | Project information and developer documentation links |
| tests/ | Portable Python tests |
| scripts/manual_tests/ | Local-EVM contract and wallet integration scenarios |
| docs/ | Whitepaper, protocol, deployment and security documentation |

## Status and security
Durabilis is experimental reference / educational software. The baseline tests do not constitute a full contract audit, wallet audit, or production-security assessment. The vendored SHRINCS implementation is demo-grade and is not constant-time.

Do not use this software to protect significant funds. Independent cryptographic review, contract review, operational hardening and a clearly defined verifier trust model are required before production use.
