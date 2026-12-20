"""Malformed-input and boundary tests for the vendored SHRINCS verifier."""

from __future__ import annotations

import secrets

import pytest
import shrincs


@pytest.fixture(scope="module")
def stateless_vector():
    generated = shrincs.shrincs_keygen(
        secrets.token_bytes(48),
        bytes([shrincs.FXMSS_SHAPE_UNBALANCED, 4]),
    )
    assert not isinstance(generated, shrincs.Err), generated
    secret_key, public_key = generated
    message = b"Durabilis malformed-input test vector"
    context = b"durabilis-test"
    signed = shrincs.shrincs_sign(message, context, secret_key, None, None)
    assert not isinstance(signed, shrincs.Err), signed
    return message, context, secret_key, public_key, signed


def test_verifier_rejects_empty_and_wrong_length_public_keys(stateless_vector):
    message, context, _, public_key, signature = stateless_vector

    assert shrincs.shrincs_verify(message, b"", context, public_key) is False
    assert shrincs.shrincs_verify(message, signature, context, public_key[:-1]) is False
    assert shrincs.shrincs_verify(message, signature, context, public_key + b"\\x00") is False


def test_verifier_rejects_overlong_context(stateless_vector):
    message, _, _, public_key, signature = stateless_vector

    assert shrincs.shrincs_verify(message, signature, b"C" * 256, public_key) is False


def test_verifier_rejects_truncated_and_extended_stateless_signatures(stateless_vector):
    message, context, _, public_key, signature = stateless_vector

    assert len(signature) == shrincs.SHRINCS_SL_SIGNATURE_SIZE
    assert shrincs.shrincs_verify(message, signature[:-1], context, public_key) is False
    assert shrincs.shrincs_verify(message, signature + b"\\x00", context, public_key) is False


@pytest.mark.parametrize("indicator", [0, 1, 127, 254])
def test_verifier_rejects_short_stateful_signatures(stateless_vector, indicator):
    message, context, _, public_key, _ = stateless_vector

    assert shrincs.shrincs_verify(
        message, bytes([indicator]), context, public_key
    ) is False


def test_signer_rejects_context_longer_than_255_bytes(stateless_vector):
    message, _, secret_key, _, _ = stateless_vector

    result = shrincs.shrincs_sign(message, b"C" * 256, secret_key, None, None)

    assert isinstance(result, shrincs.Err)
    assert isinstance(result.error, shrincs.ContextTooLong)


@pytest.mark.parametrize(
    "structure",
    [
        bytes([2, 4]),
        bytes([shrincs.FXMSS_SHAPE_UNBALANCED, 0]),
        bytes([shrincs.FXMSS_SHAPE_BALANCED, shrincs.BXMSS_MAX_DEPTH + 1]),
    ],
)
def test_key_generation_rejects_invalid_tree_structures(structure):
    result = shrincs.shrincs_keygen(secrets.token_bytes(48), structure)

    assert isinstance(result, shrincs.Err)
    assert isinstance(result.error, shrincs.InvalidFxmssStructure)
