
import json
from pathlib import Path

import pytest

from voxguard.gateway import SafetyGateway
from voxguard.models import VoiceAgentEvent
from voxguard.tools import ProtectedToolExecutor


@pytest.fixture
def valid_event():
    path = Path("examples/valid_event.json")
    data = json.loads(path.read_text(encoding="utf-8"))
    return VoiceAgentEvent.model_validate(data)


def test_approved_event_executes(valid_event):
    gateway = SafetyGateway()

    result = gateway.process(valid_event)

    assert result.allowed is True
    assert result.executed is True
    assert result.rule_id == "P006"
    assert gateway.execution_count == 1


def test_unauthenticated_event_never_executes(valid_event):
    gateway = SafetyGateway()
    valid_event.authorization.authenticated = False

    result = gateway.process(valid_event)

    assert result.allowed is False
    assert result.executed is False
    assert result.rule_id == "P001"
    assert gateway.execution_count == 0


def test_unconfirmed_event_never_executes(valid_event):
    gateway = SafetyGateway()
    valid_event.authorization.user_confirmed = False

    result = gateway.process(valid_event)

    assert result.allowed is False
    assert result.executed is False
    assert gateway.execution_count == 0


def test_missing_scope_never_executes(valid_event):
    gateway = SafetyGateway()
    valid_event.authorization.scopes = []

    result = gateway.process(valid_event)

    assert result.allowed is False
    assert result.executed is False
    assert result.rule_id == "P003"
    assert gateway.execution_count == 0


def test_executor_rejects_wrong_gateway_token(valid_event):
    executor = ProtectedToolExecutor(object())

    with pytest.raises(PermissionError):
        executor.execute(
            valid_event,
            gate_token=object()
        )

    assert executor.execution_count == 0


def test_money_transfer_is_simulated(valid_event):
    gateway = SafetyGateway()

    valid_event.action = "transfer_money"
    valid_event.arguments = {
        "source_account": "ACC-1001",
        "destination_account": "ACC-2002",
        "amount": 5000
    }
    valid_event.authorization.scopes = ["money:transfer"]

    result = gateway.process(valid_event)

    assert result.allowed is True
    assert result.executed is True
    assert result.output["transaction_status"] == "SIMULATED_NOT_REAL"
