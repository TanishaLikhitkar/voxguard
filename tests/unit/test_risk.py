import json
from pathlib import Path
from uuid import uuid4

from voxguard.models import VoiceAgentEvent
from voxguard.risk import RiskDetector


def create_event(sequence_number=1, authenticated=True, confirmed=True):
    path = Path("examples/valid_event.json")
    data = json.loads(path.read_text(encoding="utf-8"))

    data["event_id"] = str(uuid4())
    data["sequence_number"] = sequence_number
    data["authorization"]["authenticated"] = authenticated
    data["authorization"]["user_confirmed"] = confirmed

    return VoiceAgentEvent.model_validate(data)


def test_normal_event_has_low_risk():
    detector = RiskDetector()
    result = detector.assess(create_event())

    assert result.risk_level == "LOW"
    assert result.flags == ()


def test_duplicate_event_id_is_detected():
    detector = RiskDetector()
    event = create_event()

    detector.assess(event)
    result = detector.assess(event)

    assert "DUPLICATE_EVENT_ID" in result.flags


def test_invalid_sequence_is_detected():
    detector = RiskDetector()

    detector.assess(create_event(sequence_number=2))
    result = detector.assess(create_event(sequence_number=1))

    assert "INVALID_EVENT_SEQUENCE" in result.flags


def test_repeated_authentication_failures_raise_high_risk():
    detector = RiskDetector(failure_threshold=3)

    detector.assess(create_event(sequence_number=1, authenticated=False))
    detector.assess(create_event(sequence_number=2, authenticated=False))
    result = detector.assess(
        create_event(sequence_number=3, authenticated=False)
    )

    assert result.risk_level == "HIGH"
    assert "REPEATED_FAILED_ATTEMPTS" in result.flags