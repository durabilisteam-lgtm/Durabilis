# MetaMask BNB Testnet Deployment

## Scope

This procedure deploys Durabilis contracts to BNB Smart Chain Testnet only
(chain ID 97). It is not a mainnet deployment procedure and must not be used
to open a public sale.

The browser utility is `website/testnet-deployer.html`. It uses MetaMask for
transaction signing and does not request a private key or recovery phrase.

## Preconditions

- Use the configured testnet deployer account:
  `0x1e1229edeD3A3520Cb424e4Df8D526b6B0c39e15`.
- Ensure that account has testnet BNB for three contract deployments and one
  token funding transaction.
- Confirm that the repository's `contracts/build/contracts.json` artifact
  matches the reviewed source commit.
- Approved presale schedule (constructor-immutable): opens at `2027-02-01 00:00:00 UTC` and closes at `2027-05-02 00:00:00 UTC` (exactly 90 days).
- For a computer set to Türkiye time (UTC+3), enter `2027-02-01 03:00` and `2027-05-02 03:00` in the local-time inputs. Confirm the computer timezone before deployment.
- The selected testnet treasury and treasury-safe parameters are both set to
  `0x62c577297813a383A2DDE4D0d4BCF1428E2ACD38`. This is one ordinary wallet,
  not a multisig. It must not be used as the Registry or Presale administrator.
- A separately deployed BNB Testnet multisig Safe contract is required. Enter
  its address in the Administrator Safe field; the page rejects EOAs.

## Run locally

From the repository root, after checking out the feature branch:

```powershell
git pull
python -m http.server 8080 --directory website
```

Open `http://localhost:8080/testnet-deployer.html` in a browser with MetaMask.
The page loads the committed contract artifacts from the repository's public
raw-content URL and loads ethers.js from jsDelivr. A network connection is
required.

## Deployment sequence

1. Connect MetaMask and confirm BNB Smart Chain Testnet (chain ID 97).
2. Confirm the connected account matches the configured testnet deployer.
3. Confirm the approved schedule is prefilled: `2027-02-01 00:00 UTC` to
   `2027-05-02 00:00 UTC` (90 days). On a Türkiye-time computer, the inputs
   should display `2027-02-01 03:00` and `2027-05-02 03:00`. Verify the local
   timezone and the UTC values in the confirmation dialog before approving.
4. Review the immutable treasury destinations and schedule in the confirmation
   dialog.
5. Approve each of the three deployment transactions in MetaMask:
   - `DurabilisToken`
   - `QuantumRegistry`, constructed with the token and Administrator Safe
   - `DurabilisPresale`, constructed with the token, registry, treasury,
     treasury-safe, Administrator Safe, and schedule values
6. Run the on-chain verification. Funding remains disabled unless every
   displayed check passes.
7. Review the presale recipient address and approve the separate transfer of
   exactly 300,000,000 DURA in MetaMask.
8. Save the deployment record, transaction hashes, and contract addresses.
   Verify the transactions and contract addresses on
   https://testnet.bscscan.com/.

## Safety properties

- The page checks chain ID 97 and refuses other networks.
- The configured deployer account is checked before enabling deployment.
- The treasury values are fixed in the page and displayed before deployment.
- The Registry and Presale administrator must be a deployed contract address; the page rejects an EOA.
- The presale opening must be at least one hour in the future; closing must be
  later than opening.
- Contract addresses and immutable settings are read back from chain before
  the funding button is enabled.
- Presale funding is a separate, explicitly confirmed transaction.
- The page never requests or handles a wallet private key or seed phrase.

## Limitations

- The page is a controlled testnet utility, not an audited production tool.
- Deployment addresses are held in the current browser session. Keep the
  deployment record before refreshing or closing the page.
- If the browser session is interrupted after one or more deployments, do not
  blindly redeploy. Recover the confirmed transaction receipts and addresses
  from the explorer first.
- The registry's PQ verification still relies on a trusted off-chain attestor.
  The contracts do not verify SHRINCS signatures on-chain.
- Do not use real funds or announce a live sale from a testnet deployment.
