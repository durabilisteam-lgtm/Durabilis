"""Portable baseline tests for the Durabilis Python runtime."""
from __future__ import annotations

import os
import secrets
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WALLET = ROOT / "wallet"
VENDOR = WALLET / "vendor"
sys.path.insert(0, str(WALLET))
sys.path.insert(0, str(VENDOR))

import shrincs  # noqa: E402


def test_vendored_shrincs_stateful_roundtrip_and_tamper_rejection():
    keypair = shrincs.shrincs_keygen(
        secrets.token_bytes(48), bytes([shrincs.FXMSS_SHAPE_UNBALANCED, 4])
    )
    assert not isinstance(keypair, shrincs.Err), keypair
    secret_key, public_key = keypair
    message = b"Durabilis portable test"
    context = b"durabilis-test"

    signed = shrincs.shrincs_sign(message, context, secret_key, 0, None)
    assert not isinstance(signed, shrincs.Err), signed
    assert shrincs.shrincs_verify(message, signed, context, public_key) in (True, 1)

    tampered = bytearray(signed)
    tampered[-1] ^= 1
    assert shrincs.shrincs_verify(message, bytes(tampered), context, public_key) in (False, 0)


def test_vendored_shrincs_stateless_roundtrip():
    keypair = shrincs.shrincs_keygen(
        secrets.token_bytes(48), bytes([shrincs.FXMSS_SHAPE_UNBALANCED, 4])
    )
    assert not isinstance(keypair, shrincs.Err), keypair
    secret_key, public_key = keypair
    message = b"Durabilis stateless test"
    context = b"durabilis-test"

    signature = shrincs.shrincs_sign(message, context, secret_key, None, None)
    assert not isinstance(signature, shrincs.Err), signature
    assert len(signature) == shrincs.SHRINCS_SL_SIGNATURE_SIZE
    assert shrincs.shrincs_verify(message, signature, context, public_key) in (True, 1)
