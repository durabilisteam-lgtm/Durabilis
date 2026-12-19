DURABILIS WALLET — COMMUNITY TEST BUILD

This is the first packaged command-line wallet build, not a graphical desktop app.
It is experimental, unaudited software for community testing only. Do not use it
with real funds or a valuable seed phrase. Use a newly generated test wallet only.

Windows: open PowerShell in this folder and run .\durabilis-wallet.exe --help
Linux/macOS: open Terminal in this folder and run ./durabilis-wallet --help

Create a test wallet:
  durabilis-wallet new --file community-test.keystore.json

The CLI default network for on-chain commands is BSC testnet. Mainnet must be
selected explicitly with --network mainnet. Do not do this during community tests.

The recovery phrase is displayed only during wallet creation. Write it down offline
for a disposable test wallet. Never send it to project maintainers or testers.
Never upload keystore or state files to GitHub Issues, Discord, or chat.

Verify the SHA-256 checksum using the value in the matching .sha256 file.
The initial builds are not yet code-signed/notarized; operating systems may show
a warning. Do not bypass a warning unless you have independently verified the
release source and checksum.

Commands:
  durabilis-wallet --help
  durabilis-wallet new --help
  durabilis-wallet pq-sign --help
  durabilis-wallet pq-verify --help

Project status: experimental reference software; no independent security audit.
