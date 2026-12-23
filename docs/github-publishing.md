# Publishing Durabilis to GitHub from Windows

This guide explains how to publish the local project folder to the official repository:

`https://github.com/durabilisteam-lgtm/Durabilis`

## 1. Prepare the project folder

1. Extract the project ZIP archive into a local folder.
2. Open the `Durabilis` folder. It should contain `README.md` and `wallet/durabilis_cli.py`.
3. Install Git for Windows if it is not already installed: https://git-scm.com/download/win

## 2. Run the publishing script

Right-click `publish_to_github.ps1` and run it with PowerShell. Alternatively, open PowerShell in the project root and run:

```powershell
Set-ExecutionPolicy -Scope Process Bypass
.\\publish_to_github.ps1
```

The script is intended to push only to `https://github.com/durabilisteam-lgtm/Durabilis.git`. It stops if it detects a different `origin` remote and does not force-push.

You may be asked to authenticate during the first push. Sign in using GitHub CLI or Git Credential Manager.

After publishing, open the repository's Actions tab and confirm that the automated test workflows complete successfully. GitHub Actions is used for continuous integration only; wallet binaries and versioned software releases are not published from this repository.

## 3. Security notice

The command-line wallet is experimental reference software, not a graphical application, and has not received an independent security audit. Use newly generated disposable test wallets and BSC testnet only.

Never upload a seed phrase, private key, keystore, or SHRINCS state file to GitHub, issues, or chat. Do not use real funds.
