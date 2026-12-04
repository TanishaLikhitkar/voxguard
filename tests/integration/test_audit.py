import json
from pathlib import Path
from uuid import uuid4

from voxguard.gateway import SafetyGateway
from voxguard.models import VoiceAgentEvent


def create_event(sequence_number=1):
    path = Path("examples/valid_event.json")
    data = json.loads(path.read_text(encoding="utf-8"))
    data["event_id"] = str(uuid4())
    data["sequence_number"] = sequence_number

    return VoiceAgentEvent.model_validate(data)


def test_successful_action_is_audited():
    gateway = SafetyGateway()
    result = gateway.process(create_event())

    records = gateway.audit_logger.get_records()

    assert result.executed is True
    assert gateway.audit_logger.count() == 1
    assert records[0].allowed is True
    assert records[0].executed is True


def test_blocked_action_is_audited():
    gateway = SafetyGateway()
    event = create_event()
    event.authorization.authenticated = False

    result = gateway.process(event)
    records = gateway.audit_logger.get_records()

    assert result.executed is False
    assert gateway.audit_logger.count() == 1
    assert records[0].allowed is False


def test_duplicate_event_is_blocked_and_audited():
    gateway = SafetyGateway()
    event = create_event()

    first_result = gateway.process(event)
    second_result = gateway.process(event)

    assert first_result.executed is True
    assert second_result.executed is False
    assert second_result.rule_id == "R002"
    assert "DUPLICATE_EVENT_ID" in second_result.risk_flags
    assert gateway.execution_count == 1
    assert gateway.audit_logger.count() == 2


def test_audit_log_can_be_exported(tmp_path):
    gateway = SafetyGateway()
    gateway.process(create_event())

    output_file = tmp_path / "audit_log.json"
    saved_path = gateway.audit_logger.save_json(str(output_file))

    assert output_file.exists()
    assert saved_path == str(output_file)

    data = json.loads(output_file.read_text(encoding="utf-8"))

    assert len(data) == 1
    assert data[0]["action"] == "lookup_account"
    assert data[0]["allowed"] is True