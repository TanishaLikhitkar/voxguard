import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from uuid import uuid4

from voxguard.gateway import SafetyGateway
from voxguard.models import VoiceAgentEvent


def create_event():
    path = Path("examples/valid_event.json")
    data = json.loads(path.read_text(encoding="utf-8"))

    data["event_id"] = str(uuid4())
    data["conversation_id"] = f"conversation-{uuid4()}"

    return VoiceAgentEvent.model_validate(data)


def test_concurrent_unique_events_are_processed_safely():
    gateway = SafetyGateway()
    events = [create_event() for _ in range(200)]

    with ThreadPoolExecutor(max_workers=8) as executor:
        results = list(executor.map(gateway.process, events))

    assert len(results) == 200
    assert all(result.executed for result in results)
    assert gateway.execution_count == 200
    assert gateway.audit_logger.count() == 200


def test_concurrent_replay_executes_only_once():
    gateway = SafetyGateway()
    event = create_event()

    with ThreadPoolExecutor(max_workers=8) as executor:
        results = list(executor.map(gateway.process, [event] * 30))

    executed_count = sum(result.executed for result in results)
    blocked_count = sum(not result.executed for result in results)

    assert executed_count == 1
    assert blocked_count == 29
    assert gateway.execution_count == 1
    assert gateway.audit_logger.count() == 30