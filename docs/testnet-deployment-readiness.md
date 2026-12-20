# BNB Smart Chain Testnet Deployment Readiness

## Status

This guide is for a controlled testnet deployment only. It is not authorization to deploy to BNB Smart Chain mainnet or to open a public presale.

- Network: BNB Smart Chain Testnet
- Chain ID: `97`
- Native gas asset: testnet BNB (no real monetary value)
- Explorer: https://testnet.bscscan.com/
- RPC endpoint: configure an HTTPS endpoint from the official BNB Chain documentation or a trusted RPC provider. Do not hard-code a provider URL or API key in source control.

## Important security gate

**Do not treat the current QuantumRegistry binding as proof of post-quantum key ownership.** The current `QuantumRegistry.bind(bytes)` implementation checks only that the supplied public-key byte string is 48 bytes long. It does not verify a SHRINCS signature or an authenticated challenge. Consequently, any address can register arbitrary 48-byte data and become `isBound`. Since the presale awards its 12% bonus based on `isBound`, the bonus eligibility mechanism is currently trivially forgeable.

Before any public sale or any claim that registry binding proves PQ ownership:
1. Design and implement an authenticated binding flow with a fresh, domain-separated challenge containing the owner address, registry address, chain ID, and nonce.
2. Verify the SHRINCS proof in a trusted verifier or a carefully reviewed on-chain/off-chain authorization flow. Do not assume that storing a public key proves control of its private key.
3. Add negative tests for forged keys, replayed challenges, wrong chain IDs, wrong registry addresses, and wrong signer addresses.
4. Obtain an independent security review.

A testnet deployment may be used to exercise ordinary contract lifecycle behavior, but the current registry must be clearly labelled experimental and the PQ bonus must not be represented as secure.

## Contract deployment order

Deploy the contracts in this order:

1. `DurabilisToken` — no constructor arguments. The deployer receives the fixed 1,000,000,000 DURA supply.
2. `QuantumRegistry` — constructor argument: the deployed token address.
3. `DurabilisPresale` — constructor arguments, in order:
   - deployed DURA token address
   - deployed QuantumRegistry address
   - treasury address
   - treasury-safe address
   - `opensAt` as a Unix timestamp
   - `closesAt` as a Unix timestamp

The presale constructor makes the treasury addresses and schedule immutable. Confirm all addresses and timestamps before broadcasting the deployment transaction. Use a multisig for the treasury-safe in any production design.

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
- `DEPLOYER_PRIVATE_KEY`: testnet-only deployer key, supplied through a local secret manager or protected environment
- `TREASURY_ADDRESS`: testnet treasury address
- `TREASURY_SAFE_ADDRESS`: testnet treasury-safe address
- `PRESALE_OPENS_AT`: future Unix timestamp
- `PRESALE_CLOSES_AT`: timestamp later than the opening time

Never commit a private key, seed phrase, keystore password, RPC credential, or populated `.env` file. Use a newly generated testnet-only account; do not use a wallet holding mainnet assets.

Before sending any transaction, independently verify:

- `eth_chainId` returns `0x61` (97).
- The deployer address is the intended testnet-only account.
- The account has enough testnet BNB for deployment and follow-up transactions.
- The treasury and treasury-safe addresses are nonzero and correct.
- `PRESALE_OPENS_AT < PRESALE_CLOSES_AT`, with opening time safely in the future.

## Post-deployment verification

Record the transaction hashes, contract addresses, compiler version, source commit SHA, and constructor arguments in a deployment record. Verify each contract on the testnet explorer when supported.

Read and assert:

- `DurabilisToken.totalSupply() == 1_000_000_000 * 10^18`
- `DurabilisToken.balanceOf(deployer)` initially equals the total supply, before funding the presale.
- `QuantumRegistry.token()` equals the deployed token address.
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

This repository currently documents a deployment order but does not yet provide a production-grade deployment script. Do not improvise constructor encoding or transaction signing for a live deployment.
