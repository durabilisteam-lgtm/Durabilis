# Durabilis Deployment Guide

## Deployment status

Durabilis currently supports controlled deployment to **BNB Smart Chain Testnet only** (chain ID `97`). This guide is not authorization to deploy to mainnet or open a public presale. Do not use real funds.

The recommended deployment path is the MetaMask browser utility:

- Page: `website/testnet-deployer.html`
- Detailed procedure: [MetaMask BNB Testnet Deployment](metamask-testnet-deployment.md)
- Readiness and security gates: [Testnet Deployment Readiness](testnet-deployment-readiness.md)

## Testnet configuration

- Network: BNB Smart Chain Testnet
- Chain ID: `97`
- Testnet deployer: `0x1e1229edeD3A3520Cb424e4Df8D526b6B0c39e15`
- Testnet treasury and treasury-safe destination: `0x62c577297813a383A2DDE4D0d4BCF1428E2ACD38`
- Administrator: a separately deployed Gnosis Safe-compatible BNB Testnet contract with at least two owners and a threshold of at least 2
- Presale window: `2027-02-01 00:00:00 UTC` through `2027-05-02 00:00:00 UTC` (90 days)

The selected treasury destination is an ordinary wallet and is for testnet exercises only. It is not approved for mainnet proceeds and must not be used as the Registry or Presale administrator.

## Prepare and validate

From the repository root:

```bash
npm ci
python scripts/compile_contracts.py
python -m pytest -q
python scripts/manual_tests/test_wallet.py
python scripts/manual_tests/test_contracts.py
python scripts/manual_tests/test_integration.py
```

The GitHub Actions workflows also compile Solidity 0.8.28, check deployment and website JavaScript syntax, and run the Python, wallet, local-EVM, and integration suites.

## Deploy with MetaMask

1. Start a local static server from the repository root:

   ```bash
   python -m http.server 8080 --directory website
   ```

2. Open `http://localhost:8080/testnet-deployer.html` in a browser with MetaMask.
3. Connect the configured testnet deployer account and confirm chain ID `97`.
4. Enter the separately deployed BNB Testnet administrator Safe address. The page checks contract code, owner count, and threshold; an ordinary EOA is rejected.
5. Confirm the immutable schedule and treasury destinations.
6. Approve the separate deployment transactions in MetaMask:
   - `DurabilisToken`
   - `QuantumRegistry`
   - `DurabilisPresale`
7. Run the on-chain verification. The funding action remains disabled unless the token supply, contract links, administrator, treasury values, and schedule all match.
8. Only after verification, approve the separate transfer of exactly `300,000,000 DURA` to the presale escrow.
9. Save the deployment record and verify every transaction and contract address on [BNB Testnet Explorer](https://testnet.bscscan.com/).

The browser utility does not request or handle a private key or recovery phrase. Never enter a wallet seed phrase or private key into the website.

## Python deployment alternative

`scripts/deploy_bsc_testnet.py` is a testnet-only utility. It checks the RPC chain ID and the administrator Safe, and it defaults to dry-run mode. Broadcasting requires the explicit `--broadcast` flag and a testnet-only deployer key supplied through a protected local environment or secret manager. Never place credentials in source files, command history, GitHub commits, or chat messages.

Prefer the MetaMask utility unless there is a specific operational reason to use the Python script.

## Contract deployment order and constructor settings

1. `DurabilisToken` — no constructor arguments; fixed supply of 1,000,000,000 DURA.
2. `QuantumRegistry` — token address and administrator Safe address.
3. `DurabilisPresale` — token address, registry address, treasury, treasury-safe, administrator Safe, opening timestamp, and closing timestamp.

The presale accepts contributions only after the complete 300,000,000 DURA allocation is escrowed. The allocation includes all potential 12% PQ bonuses. Stage DURA-per-BNB rates decrease in a 3:2:1 ratio, so the unit price rises at each stage.

## Mainnet and public-sale blockers

Do not deploy to mainnet or enable a public sale until all of the following are independently completed:

- Independent smart-contract and cryptographic security audits with findings resolved.
- Production treasury multisig with documented owners, threshold, recovery, and operating procedures.
- Independent review of the off-chain SHRINCS verifier, attestation authorization, monitoring, and incident response.
- Reconciliation and approval of token allocation, sale terms, legal requirements, and public disclosures.
- Reproducible release artifacts, deployment records, and verified source for every deployed contract.

The QuantumRegistry does not verify SHRINCS signatures on-chain. Its `isVerified` status relies on a trusted off-chain verifier and administrator attestation. This is not trustless PQ verification and must be described accurately.

Automated tests are regression checks, not an independent audit or production-readiness certification.
