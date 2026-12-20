# BNB Smart Chain Testnet Deployment Readiness

## Status

This guide is for a controlled testnet deployment only. It is not authorization to deploy to BNB Smart Chain mainnet or to open a public presale.

- Network: BNB Smart Chain Testnet
- Chain ID: `97`
- Native gas asset: testnet BNB (no real monetary value)
- Explorer: https://testnet.bscscan.com/
- RPC endpoint: configure an HTTPS endpoint from the official BNB Chain documentation or a trusted RPC provider. Do not hard-code a provider URL or API key in source control.

## Important security gate

**A registry binding alone is not proof of post-quantum key ownership.** The
`QuantumRegistry.bind(bytes)` function checks the 48-byte public-key size and
stores the key; it does not verify a SHRINCS signature. The presale does not
award its 12% bonus merely for being bound: `DurabilisPresale.claim()` checks
`QuantumRegistry.isVerified()`.

The registry owner is a trusted attestor. The owner must independently verify
the current v2 domain-separated SHRINCS challenge (including the wallet,
registry address, nonce, and chain ID) before calling `setPQVerified()`.
The contract does not perform SHRINCS verification on-chain. This is a
centralized trust assumption, not trustless post-quantum verification.

Before any public sale or any claim that the PQ bonus is trustlessly secured:
1. Operate the verifier process with strict access controls and auditable logs.
2. Verify the exact current challenge and public-key hash before each
   `setPQVerified` attestation.
3. Add and maintain negative tests for forged keys, replayed challenges,
   wrong chain IDs, wrong registry addresses, and wrong signer addresses.
4. Obtain an independent security review and multisig governance design.

A testnet deployment may exercise ordinary contract lifecycle behavior. Treat
the PQ attestor as a trusted experimental component and do not market the
current flow as trustless or independently verified on-chain.

## Contract deployment order

Deploy the contracts in this order:

1. `DurabilisToken` — no constructor arguments. The deployer receives the fixed 1,000,000,000 DURA supply.
2. `QuantumRegistry` — constructor arguments: the deployed token address and the administrator Safe address.
3. `DurabilisPresale` — constructor arguments, in order:
   - deployed DURA token address
   - deployed QuantumRegistry address
   - treasury address
   - treasury-safe address
   - administrator Safe address
   - `opensAt` as a Unix timestamp
   - `closesAt` as a Unix timestamp

The presale constructor makes the treasury addresses, administrator, and schedule immutable. The Registry administrator is also immutable. Confirm all addresses and timestamps before broadcasting. The currently selected testnet treasury wallet is an ordinary EOA, not a multisig, and must not be used as the administrator. Deploy a Safe multisig on BNB Testnet and supply it as the administrator for both contracts.

## Local preparation

From the repository root:

```bash
npm install
python scripts/compile_contracts.py
python -m pytest -q
```

Run the extended local-EVM checks when their dependencies are installed:

```bash
python scripts/manual_tests/test_contracts.py
python scripts/manual_tests/test_integration.py
python scripts/manual_tests/test_shrincs.py
python scripts/manual_tests/test_wallet.py
```

Confirm that the generated artifacts correspond to the exact source commit being deployed. Do not download or reuse artifacts from an unknown build.

## Environment configuration

Keep deployment settings outside source control. A deployment operator should configure:

- `BSC_TESTNET_RPC_URL`: HTTPS JSON-RPC endpoint for chain ID 97
- For the Python deployment script only, `DEPLOYER_PRIVATE_KEY`: testnet-only deployer key, supplied through a local secret manager or protected environment. The MetaMask browser utility does not request or use a private key.
- `TREASURY_ADDRESS`: testnet treasury address
- `TREASURY_SAFE_ADDRESS`: testnet treasury-safe address
- `ADMIN_SAFE_ADDRESS`: deployed BNB Testnet multisig Safe contract; EOAs are rejected
- `PRESALE_OPENS_AT`: future Unix timestamp
- `PRESALE_CLOSES_AT`: timestamp later than the opening time

Never commit a private key, seed phrase, keystore password, RPC credential, or populated `.env` file. Use a newly generated testnet-only account; do not use a wallet holding mainnet assets.

Before sending any transaction, independently verify:

- `eth_chainId` returns `0x61` (97).
- The deployer address is the intended testnet-only account.
- The account has enough testnet BNB for deployment and follow-up transactions.
- The treasury and treasury-safe addresses are nonzero and correct.
- `ADMIN_SAFE_ADDRESS` has deployed contract code and is the intended multisig Safe.
- `PRESALE_OPENS_AT < PRESALE_CLOSES_AT`, with opening time safely in the future.

## Post-deployment verification

Record the transaction hashes, contract addresses, compiler version, source commit SHA, and constructor arguments in a deployment record. Verify each contract on the testnet explorer when supported.

Read and assert:

- `DurabilisToken.totalSupply() == 1_000_000_000 * 10^18`
- `DurabilisToken.balanceOf(deployer)` initially equals the total supply, before funding the presale.
- `QuantumRegistry.token()` equals the deployed token address.
- `QuantumRegistry.owner()` equals the configured administrator Safe.
- `DurabilisPresale.owner()` equals the configured administrator Safe.
- `DurabilisPresale.token()` equals the deployed token address.
- `DurabilisPresale.pqRegistry()` equals the deployed registry address.
- `PRESALE_ALLOCATION() == 300_000_000 * 10^18`
- `PQ_BONUS_BPS() == 1200`
- `stageRates(0) > stageRates(1) > stageRates(2)`
- `opensAt()` and `closesAt()` match the approved schedule.
- `treasury()` and `treasurySafe()` match the approved addresses.

Only after the deployed bytecode and constructor values have been checked should the operator transfer exactly 300,000,000 DURA to the presale. Verify the presale token balance on-chain.

## Testnet lifecycle exercise

Use separate test accounts and small testnet-BNB contributions:

1. Confirm contributions revert before `opensAt`.
2. Confirm a contribution succeeds during the open window.
3. Confirm the 0.01 BNB minimum and 2 BNB per-wallet cap.
4. Exercise stage transitions at the 40 BNB and 100 BNB cumulative thresholds in a controlled test environment.
5. Confirm allocation accounting never exceeds the 300,000,000 DURA cap, including reserved bonus.
6. Exercise claim after a successful finalization and verify exact token balances.
7. On a separate fresh deployment, exercise the below-soft-cap refund path and verify full refunds.
8. Confirm the presale cannot accept contributions after close, after finalization, or after refunds are enabled.

Do not use real funds. Do not advertise the testnet as a live sale.

## Mainnet release gate

A mainnet release requires, at minimum:

- the registry authentication issue above fixed and independently reviewed;
- an independent audit of all contracts and the deployment tooling;
- reviewed token allocations and treasury controls;
- reproducible build and verified source artifacts;
- rehearsed deployment and recovery procedures;
- a final, explicit production deployment approval.

The repository includes a guarded MetaMask-based BNB Testnet deployment page at `website/testnet-deployer.html`. It is testnet-only and is not a production deployment tool. Do not use it for a live deployment.
