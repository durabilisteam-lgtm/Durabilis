"""Negative and size checks for the stateless SHRINCS signature path."""
from __future__ import annotations

import secrets
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VENDOR = ROOT / "wallet" / "vendor"
sys.path.insert(0, str(VENDOR))

import shrincs  # noqa: E402


def test_stateless_signature_size_and_rejection_cases():
    generated = shrincs.shrincs_keygen(
        secrets.token_bytes(48),
        bytes([shrincs.FXMSS_SHAPE_UNBALANCED, 4]),
    )
    assert not isinstance(generated, shrincs.Err), generated
    secret_key, public_key = generated

    message = b"Durabilis stateless verification test"
    context = b"durabilis-test"
    result = shrincs.shrincs_sign(message, context, secret_key, None, None)
    assert not isinstance(result, shrincs.Err), result
    signature = result

    assert len(signature) == 5777
    assert len(signature) == shrincs.SHRINCS_SL_SIGNATURE_SIZE
    assert shrincs.shrincs_verify(message, signature, context, public_key) in (True, 1)

    tampered = bytearray(signature)
    tampered[10] ^= 1
    assert shrincs.shrincs_verify(message, bytes(tampered), context, public_key) in (False, 0)
    assert shrincs.shrincs_verify(b"changed message", signature, context, public_key) in (False, 0)
    assert shrincs.shrincs_verify(message, signature, b"changed-context", public_key) in (False, 0)

    other = shrincs.shrincs_keygen(
        secrets.token_bytes(48),
        bytes([shrincs.FXMSS_SHAPE_UNBALANCED, 4]),
    )
    assert not isinstance(other, shrincs.Err), other
    _, other_public_key = other
    assert shrincs.shrincs_verify(message, signature, context, other_public_key) in (False, 0)
