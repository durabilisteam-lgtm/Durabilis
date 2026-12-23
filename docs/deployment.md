# Durabilis Deployment Guide

This guide covers controlled deployment of the two Solidity contracts currently in scope: DurabilisToken and QuantumRegistry.

## 1. Scope and prerequisites
- Deploy only to BNB Smart Chain Testnet (chain ID 97) while validating the reference implementation.
- Use a dedicated testnet account with testnet BNB for gas.
- Never place private keys, seed phrases or RPC credentials in the repository.
- Install Python and Node.js dependencies.
- Compile with the pinned Solidity compiler, solc-js 0.8.28.

    npm install
    python scripts/compile_contracts.py

The compiler writes ABI and bytecode artifacts to contracts/build/.

## 2. Deployment order
1. **DurabilisToken** — no constructor arguments. It mints the fixed 1,000,000,000 DURA supply to the deployer.
2. **QuantumRegistry** — constructor argument: the deployed DurabilisToken address.

## 3. Testnet deployment with Python
Set an HTTPS testnet RPC endpoint and a testnet-only deployer private key in your local environment. The deployer script is dry-run by default.

    $env:BSC_TESTNET_RPC_URL = "https://YOUR_TESTNET_RPC"
    $env:DEPLOYER_PRIVATE_KEY = "YOUR_TESTNET_ONLY_PRIVATE_KEY"
    python scripts/deploy_bsc_testnet.py
    python scripts/deploy_bsc_testnet.py --broadcast

The script rejects chain IDs other than 97. Do not reuse a mainnet private key.

## 4. Testnet deployment with MetaMask
The repository provides a MetaMask testnet deployment utility. Connect to BNB Smart Chain Testnet (chain ID 97), review the account and approve two transactions: deploy DurabilisToken, then deploy QuantumRegistry with the token address.

The page verifies the token supply and registry-token relationship. It does not request or read a private key or recovery phrase.

## 5. Post-deployment verification
Verify using the testnet explorer or an independent RPC client:
- DurabilisToken.totalSupply() == 1,000,000,000 * 10^18
- DurabilisToken.balanceOf(deployer) == totalSupply immediately after deployment
- QuantumRegistry.token() == DurabilisToken address
- QuantumRegistry.owner() == deployer

Record the network, deployer, contract addresses and transaction hashes in a secure operational record. Do not commit secrets or private operational data.

## 6. Wallet integration
Use the deployed registry address with the wallet's bind and authorization commands:

    cd wallet
    python durabilis_cli.py bind --registry 0x... --file my.keystore.json

Follow the wallet CLI help for challenge signing and verification. A verifier must validate SHRINCS signatures off-chain and apply its own expiry, audience and replay-protection policy.

## 7. Production-readiness warning
This repository is experimental reference software and has not undergone a full independent audit. Do not deploy to mainnet or use significant funds without independent contract and cryptographic review, secure key custody, a reviewed verifier trust model and operational monitoring.
