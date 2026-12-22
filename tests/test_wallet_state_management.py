"""Persistence, integrity, and signing-order tests for SHRINCS wallet state."""

from __future__ import annotations

import json
import multiprocessing
import time
from concurrent.futures import ThreadPoolExecutor

import pytest

import durabilis_chain
from durabilis_wallet import PQState, StateStore, TamperedStateError


@pytest.fixture
def state_store(tmp_path):
    return StateStore(str(tmp_path / "wallet.state"), b"test-only-mac-key")


def test_state_store_round_trip_preserves_counter_and_exhaustion(state_store):
    original = PQState(
        version=1,
        state_ctr=17,
        exhausted=True,
        last_signature_at=1234.5,
        last_state_write=1235.5,
    )

    state_store.save(original)
    saved_last_state_write = original.last_state_write
    restored = state_store.load()

    assert restored.version == original.version
    assert restored.state_ctr == original.state_ctr
    assert restored.exhausted is original.exhausted
    assert restored.last_signature_at == original.last_signature_at
    assert restored.last_state_write == saved_last_state_write


def test_load_or_default_returns_fresh_state_when_file_is_missing(state_store):
    restored = state_store.load_or_default()

    assert restored.state_ctr == 0
    assert restored.exhausted is False


def test_state_store_rejects_modified_payload(state_store):
    state_store.save(PQState(state_ctr=3))

    with open(state_store.path, encoding="utf-8") as handle:
        blob = json.load(handle)
    state_data = json.loads(blob["state"])
    state_data["state_ctr"] = 4
    blob["state"] = json.dumps(state_data, sort_keys=True)
    with open(state_store.path, "w", encoding="utf-8") as handle:
        json.dump(blob, handle)

    with pytest.raises(TamperedStateError):
        state_store.load()


def test_state_store_rejects_modified_mac(state_store):
    state_store.save(PQState(state_ctr=3))

    with open(state_store.path, encoding="utf-8") as handle:
        blob = json.load(handle)
    blob["mac"] = "00" * 32
    with open(state_store.path, "w", encoding="utf-8") as handle:
        json.dump(blob, handle)

    with pytest.raises(TamperedStateError):
        state_store.load()


def test_state_store_rejects_malformed_json(state_store):
    with open(state_store.path, "w", encoding="utf-8") as handle:
        handle.write("{not-json")

    with pytest.raises(json.JSONDecodeError):
        state_store.load()


def test_stateful_signing_persists_counter_before_calling_signer(
    state_store, monkeypatch
):
    observed = {}

    def fake_sign(message, context, secret_key, state_ctr, state):
        persisted = state_store.load()
        observed["counter_at_sign_time"] = persisted.state_ctr
        observed["exhausted_at_sign_time"] = persisted.exhausted
        observed["selected_counter"] = state_ctr
        return b"stateful-test-signature"

    monkeypatch.setattr(durabilis_chain.shrincs, "shrincs_sign", fake_sign)

    signature, updated = durabilis_chain.pq_authorize(
        b"test-secret-key",
        b"authorization challenge",
        state_store=state_store,
        stateless=False,
    )

    assert signature == b"stateful-test-signature"
    assert observed == {
        "counter_at_sign_time": 1,
        "exhausted_at_sign_time": False,
        "selected_counter": 0,
    }
    assert updated.state_ctr == 1
    assert state_store.load().state_ctr == 1


def test_stateful_signing_uses_next_counter_after_restart(state_store, monkeypatch):
    state_store.save(PQState(state_ctr=9))
    selected = []

    def fake_sign(message, context, secret_key, state_ctr, state):
        selected.append(state_ctr)
        return b"stateful-test-signature"

    monkeypatch.setattr(durabilis_chain.shrincs, "shrincs_sign", fake_sign)

    signature, updated = durabilis_chain.pq_authorize(
        b"test-secret-key",
        b"next challenge",
        state_store=state_store,
        stateless=False,
    )

    assert signature == b"stateful-test-signature"
    assert selected == [9]
    assert updated.state_ctr == 10
    assert state_store.load().state_ctr == 10


def test_exhausted_state_never_uses_stateful_counter(state_store, monkeypatch):
    state_store.save(PQState(state_ctr=255, exhausted=True))
    selected = []

    def fake_sign(message, context, secret_key, state_ctr, state):
        selected.append(state_ctr)
        return b"stateless-test-signature"

    monkeypatch.setattr(durabilis_chain.shrincs, "shrincs_sign", fake_sign)

    signature, updated = durabilis_chain.pq_authorize(
        b"test-secret-key",
        b"challenge after exhaustion",
        state_store=state_store,
        stateless=False,
    )

    assert signature == b"stateless-test-signature"
    assert selected == [None]
    assert updated.exhausted is True
    assert state_store.load().state_ctr == 255


def test_explicit_stateless_signing_does_not_create_or_advance_state(
    state_store, monkeypatch
):
    selected = []

    def fake_sign(message, context, secret_key, state_ctr, state):
        selected.append(state_ctr)
        return b"stateless-test-signature"

    monkeypatch.setattr(durabilis_chain.shrincs, "shrincs_sign", fake_sign)

    signature, updated = durabilis_chain.pq_authorize(
        b"test-secret-key",
        b"stateless challenge",
        state_store=state_store,
        stateless=True,
    )

    assert signature == b"stateless-test-signature"
    assert selected == [None]
    assert updated is None
    assert state_store.load_or_default().state_ctr == 0




def _reserve_state_counter_in_process(path, mac_key, start_event, results):
    store = StateStore(path, mac_key)
    if not start_event.wait(timeout=15):
        raise RuntimeError("Timed out waiting for concurrent test start")
    with store.locked():
        state = store.load_or_default()
        selected = state.state_ctr
        time.sleep(0.02)
        state.state_ctr += 1
        store.save(state)
    results.put(selected)


def test_concurrent_stateful_signing_uses_unique_counters(state_store, monkeypatch):
    selected = []

    def fake_sign(message, context, secret_key, state_ctr, state):
        selected.append(state_ctr)
        return b"stateful-test-signature"

    monkeypatch.setattr(durabilis_chain.shrincs, "shrincs_sign", fake_sign)

    def sign(index):
        return durabilis_chain.pq_authorize(
            b"test-secret-key",
            f"challenge-{index}".encode(),
            state_store=state_store,
            stateless=False,
        )

    call_count = 24
    with ThreadPoolExecutor(max_workers=8) as executor:
        results = list(executor.map(sign, range(call_count)))

    assert all(signature == b"stateful-test-signature" for signature, _ in results)
    assert sorted(selected) == list(range(call_count))
    assert state_store.load().state_ctr == call_count


def test_tampered_state_prevents_signing(state_store, monkeypatch):
    state_store.save(PQState(state_ctr=7))

    with open(state_store.path, encoding="utf-8") as handle:
        blob = json.load(handle)
    state_data = json.loads(blob["state"])
    state_data["state_ctr"] = 8
    blob["state"] = json.dumps(state_data, sort_keys=True)
    with open(state_store.path, "w", encoding="utf-8") as handle:
        json.dump(blob, handle)

    signer_called = False

    def fake_sign(message, context, secret_key, state_ctr, state):
        nonlocal signer_called
        signer_called = True
        return b"must-not-be-produced"

    monkeypatch.setattr(durabilis_chain.shrincs, "shrincs_sign", fake_sign)

    with pytest.raises(TamperedStateError):
        durabilis_chain.pq_authorize(
            b"test-secret-key",
            b"challenge with tampered state",
            state_store=state_store,
            stateless=False,
        )

    assert signer_called is False


def test_state_store_lock_serializes_multiple_processes(state_store):
    context = multiprocessing.get_context("spawn")
    start_event = context.Event()
    results = context.Queue()
    process_count = 6
    processes = [
        context.Process(
            target=_reserve_state_counter_in_process,
            args=(state_store.path, state_store.mac_key, start_event, results),
        )
        for _ in range(process_count)
    ]

    for process in processes:
        process.start()
    start_event.set()

    selected_counters = [results.get(timeout=30) for _ in processes]
    for process in processes:
        process.join(timeout=30)
        assert process.exitcode == 0

    assert sorted(selected_counters) == list(range(process_count))
    assert StateStore(state_store.path, state_store.mac_key).load().state_ctr == process_count
