# Durabilis — Windows 11 Setup Guide

This guide prepares the current codebase for local development and testing. It does not deploy contracts to mainnet and must not be used with real funds.

## 1. Requirements

- Windows 11
- Python 3.13 and the Python Launcher (`py`)
- Node.js 22 and npm (only required to rebuild Solidity contracts)
- Internet access for the initial dependency installation

## 2. Extract the project and install dependencies

Extract the `Durabilis` folder from the ZIP archive, for example to `C:\\Durabilis`. Open PowerShell and run:

```powershell
cd C:\\Durabilis
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\\setup_windows.ps1
```

After setup, activate the virtual environment in a new PowerShell session:

```powershell
cd C:\\Durabilis
.\\.venv\\Scripts\\Activate.ps1
```

## 3. Run the baseline checks

```powershell
python --version
python wallet\\durabilis_cli.py --help
python -m compileall -q wallet tests scripts
python -m pytest -q
```

The pytest suite checks the currently covered SHRINCS signing and verification paths. A passing test suite is not a complete security audit.

## 4. Run the extended test suites

```powershell
python scripts\\manual_tests\\test_shrincs.py
python scripts\\manual_tests\\test_wallet.py
python scripts\\manual_tests\\test_contracts.py
python scripts\\manual_tests\\test_integration.py
```

The contract and integration tests require the local EVM test dependencies listed in `requirements.txt`.

## 5. Rebuild the Solidity contracts

Install Node.js 22, then run:

```powershell
npm ci
python scripts\\compile_contracts.py
```

Compiled artifacts are written to `contracts\\build`. Do not use them for a mainnet deployment until the source contracts, token economics, and signing flows have been independently reviewed and audited.

## 6. Security requirements

- Never share a real recovery phrase, private key, keystore, or SHRINCS state file in test output, screenshots, chat messages, or GitHub issues.
- Use disposable test wallets and BSC testnet only during development.
- Never reuse a stateful SHRINCS signing index.
- Do not perform mainnet deployment, presale, or liquidity operations as part of these setup steps.

## 7. Downloadable wallet packages

The current wallet is a command-line application (CLI), not a graphical desktop wallet. After the repository is configured, `.github/workflows/wallet-release.yml` builds packages for Windows, Linux, and macOS. Pushing a version tag such as `wallet-v0.1.0` triggers a GitHub Release.

The website page at `website/downloads.html` lists assets from the latest GitHub Release. Configure `website/downloads-config.js` with the public `OWNER/REPOSITORY` value.

Initial packages are not code-signed or notarized and have not received an independent security audit. Use disposable test wallets and BSC testnet only. Verify the published SHA-256 checksum before running a downloaded package.
