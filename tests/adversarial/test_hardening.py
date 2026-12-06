import json
import math
from pathlib import Path

import pytest
from pydantic import ValidationError

from voxguard.gateway import SafetyGateway
from voxguard.models import VoiceAgentEvent


def make(**overrides):
    data = json.loads(Path("examples/valid_event.json").read_text(encoding="utf-8"))
    auth = data["authorization"]
    for key in ("authenticated", "user_confirmed", "scopes", "user_id"):
        if key in overrides:
            auth[key] = overrides.pop(key)
    data.update(overrides)
    import uuid
    data["event_id"] = overrides.get("event_id", str(uuid.uuid4()))
    return VoiceAgentEvent.model_validate(data)


def transfer(amount, seq=1, source="ACC-1", destination="ACC-2"):
    return make(
        action="transfer_money", sequence_number=seq,
        arguments={"source_account": source, "destination_account": destination, "amount": amount},
        scopes=["money:transfer"],
    )


@pytest.mark.parametrize("amount", [float("nan"), float("inf"), 10**12, None])
def test_non_finite_or_excessive_amounts_are_blocked(amount):
    gateway = SafetyGateway()
    result = gateway.process(transfer(amount))
    assert result.executed is False
    assert gateway.execution_count == 0


def test_transfer_to_same_account_is_blocked():
    gateway = SafetyGateway()
    result = gateway.process(transfer(10, source="ACC-1", destination="ACC-1"))
    assert result.executed is False


def test_unauthenticated_event_cannot_poison_conversation_sequence():
    gateway = SafetyGateway()
    gateway.process(make(authenticated=False, sequence_number=10**9))
    result = gateway.process(make(sequence_number=2))
    assert result.executed is True


def test_failure_streak_does_not_lock_out_a_valid_event():
    gateway = SafetyGateway()
    for seq in range(1, 4):
        gateway.process(make(user_confirmed=False, sequence_number=seq))
    result = gateway.process(make(sequence_number=4))
    assert result.executed is True


def test_tool_exception_is_audited_and_fails_closed(monkeypatch):
    gateway = SafetyGateway()
    executor = gateway._SafetyGateway__tool_executor
    monkeypatch.setattr(executor, "execute", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("down")))
    result = gateway.process(make())
    assert result.executed is False
    assert result.rule_id == "E001"
    assert gateway.audit_logger.count() == 1
    assert gateway.audit_logger.get_records()[0].executed is False


@pytest.mark.parametrize("value", ["yes", "true", 1, "on"])
def test_loosely_typed_booleans_are_rejected(value):
    data = json.loads(Path("examples/valid_event.json").read_text(encoding="utf-8"))
    data["authorization"]["user_confirmed"] = value
    with pytest.raises(ValidationError):
        VoiceAgentEvent.model_validate(data)