#!/usr/bin/env python3
"""Compile Durabilis Solidity contracts using the pinned solc-js compiler.

Run from any working directory:
    python scripts/compile_contracts.py
Requires Node.js and npm dependencies installed in the repository root.
"""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONTRACTS = ROOT / "contracts"
BUILD = CONTRACTS / "build"
SOURCES = ("DurabilisToken.sol", "QuantumRegistry.sol", "DurabilisPresale.sol")


def main() -> int:
    solc = ROOT / "node_modules" / "solc" / "solc.js"
    if not solc.is_file():
        print("Missing solc-js. Run: npm install", file=sys.stderr)
        return 2

    source_map = {
        f"contracts/{name}": {"content": (CONTRACTS / name).read_text(encoding="utf-8")}
        for name in SOURCES
    }
    request = {
        "language": "Solidity",
        "sources": source_map,
        "settings": {
            "optimizer": {"enabled": True, "runs": 200},
            "evmVersion": "paris",
            "outputSelection": {"*": {"*": ["abi", "evm.bytecode.object"], "": ["ast"]}},
        },
    }
    # solc-js can truncate large standard-JSON output when stdout is a pipe.
    # Redirect stdout to a temporary file so the complete compiler result is
    # drained before it is parsed (the combined contract artifact exceeds 64 KB).
    with tempfile.TemporaryFile(mode="w+t", encoding="utf-8") as compiler_stdout:
        proc = subprocess.run(
            ["node", str(solc), "--standard-json"],
            input=json.dumps(request), text=True, stdout=compiler_stdout,
            stderr=subprocess.PIPE, cwd=ROOT,
        )
        compiler_stdout.seek(0)
        stdout_text = compiler_stdout.read()

    if proc.returncode:
        print(proc.stderr or stdout_text, file=sys.stderr)
        return proc.returncode

    # solc-js may emit an informational line before its JSON document.
    output_start = stdout_text.find("{")
    if output_start < 0:
        print("solc-js returned no JSON output", file=sys.stderr)
        print(proc.stderr, file=sys.stderr)
        return 3
    result = json.loads(stdout_text[output_start:])
    errors = result.get("errors", [])
    for item in errors:
        severity = item.get("severity", "info").upper()
        print(f"[{severity}] {item.get('formattedMessage', item.get('message', ''))}")
    if any(item.get("severity") == "error" for item in errors):
        return 1

    BUILD.mkdir(parents=True, exist_ok=True)
    combined: dict[str, dict] = {}
    for source_name in SOURCES:
        source_key = f"contracts/{source_name}"
        contracts = result.get("contracts", {}).get(source_key, {})
        for contract_name, artifact in contracts.items():
            bytecode = artifact.get("evm", {}).get("bytecode", {}).get("object", "")
            if not bytecode:
                continue
            (BUILD / f"{contract_name}.abi.json").write_text(
                json.dumps(artifact["abi"], indent=2) + "\n", encoding="utf-8"
            )
            (BUILD / f"{contract_name}.bin").write_text(bytecode + "\n", encoding="utf-8")
            combined[contract_name] = {"abi": artifact["abi"], "bytecode": bytecode}
            print(f"Compiled {contract_name}: {len(bytecode) // 2} byte bytecode")
    (BUILD / "contracts.json").write_text(
        json.dumps(combined, indent=2) + "\n", encoding="utf-8"
    )
    print(f"Artifacts written to {BUILD}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
