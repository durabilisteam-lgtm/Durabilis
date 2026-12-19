"""Shared test bootstrap; paths are always resolved from this repository."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
WALLET = ROOT / "wallet"
VENDOR = WALLET / "vendor"
for path in (str(WALLET), str(VENDOR)):
    if path not in sys.path:
        sys.path.insert(0, path)
