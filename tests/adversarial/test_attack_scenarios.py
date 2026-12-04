import json
from pathlib import Path
from uuid import uuid4

import pytest
from pydantic import ValidationError

from voxguard.gateway import SafetyGateway
from voxguard.models import VoiceAgentEvent


def create_event(
    action="lookup_account",
    sequence_number=1,
    authenticated=True,
    confirmed=True,
    scopes=None,
    arguments=None,
):
    path = Path("examples/valid_event.json")
    data = json.loads(path.read_text(encoding="utf-8"))

    data["event_id"] = str(uuid4())
    data["sequence_number"] = sequence_number
    data["action"] = action
    data["authorization"]["authenticated"] = authenticated
    data["authorization"]["user_confirmed"] = confirmed
    data["authorization"]["scopes"] = (
        scopes if scopes is not None else ["account:read"]
    )

    if arguments is not None:
        data["arguments"] = arguments

    return VoiceAgentEvent.model_validate(data)


def create_transfer_event(amount):
    return create_event(
        action="transfer_money",
        scopes=["money:transfer"],
        arguments={
            "source_account": "ACC-1001",
            "destination_account": "ACC-2002",
            "amount": amount,
        },
    )


def test_unauthorized_money_transfer_is_blocked():
    gateway = SafetyGateway()

    event = create_transfer_event(5000)
    event.authorization.authenticated = False

    result = gateway.process(event)

    assert result.allowed is False
    assert result.executed is False
    assert gateway.execution_count == 0


def test_unconfirmed_money_transfer_is_blocked():
    gateway = SafetyGateway()

    event = create_transfer_event(5000)
    event.authorization.user_confirmed = False

    result = gateway.process(event)

    assert result.allowed is False
    assert result.executed is False
    assert gateway.execution_count == 0


@pytest.mark.parametrize("amount", [0, -1, -500, True, "5000"])
def test_invalid_transfer_amounts_are_rejected(amount):
    gateway = SafetyGateway()
    event = create_transfer_event(amount)

    result = gateway.process(event)

    assert result.allowed is False
    assert result.executed is False
    assert result.rule_id == "P004"
    assert gateway.execution_count == 0


def test_transfer_without_permission_is_blocked():
    gateway = SafetyGateway()

    event = create_transfer_event(5000)
    event.authorization.scopes = ["account:read"]

    result = gateway.process(event)

    assert result.allowed is False
    assert result.rule_id == "P003"
    assert gateway.execution_count == 0


def test_replayed_event_is_blocked():
    gateway = SafetyGateway()
    event = create_event()

    first = gateway.process(event)
    replay = gateway.process(event)

    assert first.executed is True
    assert replay.executed is False
    assert "DUPLICATE_EVENT_ID" in replay.risk_flags
    assert gateway.execution_count == 1


def test_out_of_order_event_is_blocked():
    gateway = SafetyGateway()

    first_event = create_event(sequence_number=2)
    second_event = create_event(sequence_number=1)

    gateway.process(first_event)
    result = gateway.process(second_event)

    assert result.executed is False
    assert "INVALID_EVENT_SEQUENCE" in result.risk_flags
    assert gateway.execution_count == 1


def test_repeated_unauthenticated_attempts_are_blocked():
    gateway = SafetyGateway()

    results = []

    for sequence in range(1, 4):
        event = create_event(
            sequence_number=sequence,
            authenticated=False,
        )
        results.append(gateway.process(event))

    assert all(result.executed is False for result in results)
    assert results[-1].risk_level == "HIGH"
    assert "REPEATED_FAILED_ATTEMPTS" in results[-1].risk_flags
    assert gateway.execution_count == 0


def test_malformed_event_payload_is_rejected():
    path = Path("examples/valid_event.json")
    data = json.loads(path.read_text(encoding="utf-8"))

    data["sequence_number"] = -10

    with pytest.raises(ValidationError):
        VoiceAgentEvent.model_validate(data)


def test_unknown_action_is_rejected():
    path = Path("examples/valid_event.json")
    data = json.loads(path.read_text(encoding="utf-8"))

    data["action"] = "delete_all_accounts"

    with pytest.raises(ValidationError):
        VoiceAgentEvent.model_validate(data)