# PyInstaller spec for the Durabilis command-line wallet.
from pathlib import Path
from PyInstaller.utils.hooks import collect_all

ROOT = Path(SPECPATH).resolve().parent
wallet_dir = ROOT / "wallet"

datas = [
    (str(wallet_dir / "vendor"), "vendor"),
    (str(ROOT / "contracts" / "build"), "contracts/build"),
]
binaries = []
hiddenimports = []
for package in ("eth_account", "eth_abi", "eth_utils", "cryptography"):
    pkg_datas, pkg_bins, pkg_hidden = collect_all(package)
    datas += pkg_datas
    binaries += pkg_bins
    hiddenimports += pkg_hidden

a = Analysis(
    [str(wallet_dir / "durabilis_cli.py")],
    pathex=[str(wallet_dir), str(wallet_dir / "vendor")],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=["tkinter", "matplotlib", "pytest", "eth_tester"],
    noarchive=False,
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz, a.scripts, a.binaries, a.datas, [],
    name="durabilis-wallet",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=True,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
