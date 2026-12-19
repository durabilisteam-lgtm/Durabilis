#!/usr/bin/env python3
"""Package the PyInstaller wallet binary for a GitHub Release."""
from __future__ import annotations
import argparse, hashlib, os, stat, zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--platform', required=True, choices=['windows-x86_64','linux-x86_64','macos-x86_64','macos-arm64'])
    ap.add_argument('--version', default=os.environ.get('GITHUB_REF_NAME', 'development'))
    args = ap.parse_args()
    binary = ROOT / 'dist' / ('durabilis-wallet.exe' if args.platform.startswith('windows') else 'durabilis-wallet')
    if not binary.is_file():
        raise SystemExit(f'Build binary not found: {binary}')
    out = ROOT / 'release-assets'
    out.mkdir(exist_ok=True)
    archive = out / f'durabilis-wallet-{args.platform}-{args.version}.zip'
    readme = ROOT / 'packaging' / 'DOWNLOAD-README.txt'
    with zipfile.ZipFile(archive, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        zf.write(binary, binary.name)
        zf.write(readme, 'README.txt')
        # Preserve executable permission in Unix ZIP archives.
        info = zf.getinfo(binary.name)
        info.external_attr = (stat.S_IFREG | (0o755 if not args.platform.startswith('windows') else 0o644)) << 16
    digest = hashlib.sha256(archive.read_bytes()).hexdigest()
    checksum = out / (archive.name + '.sha256')
    checksum.write_text(f'{digest}  {archive.name}\n', encoding='ascii')
    print(archive)
    print(checksum)

if __name__ == '__main__':
    main()
