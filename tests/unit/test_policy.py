
import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from voxguard.models import VoiceAgentEvent
from voxguard.policy import PolicyEngine


@pytest.fixture
def valid_event():
    path = Path("examples/valid_event.json")
    data = json.loads(path.read_text(encoding="utf-8"))
    return VoiceAgentEvent.model_validate(data)


def test_valid_event_is_allowed(valid_event):
    decision = PolicyEngine().evaluate(valid_event)

    assert decision.allowed is True
    assert decision.rule_id == "P006"


def test_unauthenticated_user_is_blocked(valid_event):
    valid_event.authorization.authenticated = False

    decision = PolicyEngine().evaluate(valid_event)

    assert decision.allowed is False
    assert decision.rule_id == "P001"


def test_unconfirmed_action_is_blocked(valid_event):
    valid_event.authorization.user_confirmed = False

    decision = PolicyEngine().evaluate(valid_event)

    assert decision.allowed is False
    assert decision.rule_id == "P002"


def test_missing_scope_is_blocked(valid_event):
    valid_event.authorization.scopes = []

    decision = PolicyEngine().evaluate(valid_event)

    assert decision.allowed is False
    assert decision.rule_id == "P003"


def test_missing_arguments_are_blocked(valid_event):
    valid_event.arguments = {}

    decision = PolicyEngine().evaluate(valid_event)

    assert decision.allowed is False
    assert decision.rule_id == "P004"


def test_invalid_event_is_rejected():
    with pytest.raises(ValidationError):
        VoiceAgentEvent.model_validate({"event_id": "invalid"})
