import json
from pathlib import Path

from voxguard.gateway import SafetyGateway
from voxguard.models import VoiceAgentEvent


ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = ROOT / "examples" / "valid_event.json"


def main():
    gateway = SafetyGateway()

    data = json.loads(TEMPLATE.read_text(encoding="utf-8"))

    # Successful account lookup.
    event = VoiceAgentEvent.model_validate(data)
    gateway.process(event)

    # Unauthenticated request.
    blocked_data = json.loads(json.dumps(data))
    blocked_data["event_id"] = "650e8400-e29b-41d4-a716-446655440001"
    blocked_data["sequence_number"] = 2
    blocked_data["authorization"]["authenticated"] = False

    blocked_event = VoiceAgentEvent.model_validate(blocked_data)
    gateway.process(blocked_event)

    # Missing user confirmation.
    unconfirmed_data = json.loads(json.dumps(data))
    unconfirmed_data["event_id"] = "750e8400-e29b-41d4-a716-446655440002"
    unconfirmed_data["sequence_number"] = 3
    unconfirmed_data["authorization"]["user_confirmed"] = False

    unconfirmed_event = VoiceAgentEvent.model_validate(unconfirmed_data)
    gateway.process(unconfirmed_event)

    output = ROOT / "artifacts" / "audit_log.json"
    gateway.audit_logger.save_json(str(output))

    print(f"Generated {gateway.audit_logger.count()} demo audit records.")
    print(f"Saved to: {output}")


if __name__ == "__main__":
    main()