from collections import defaultdict
from dataclasses import dataclass
from threading import Lock

from voxguard.models import VoiceAgentEvent


@dataclass(frozen=True)
class RiskAssessment:
    risk_level: str
    flags: tuple[str, ...]


class RiskDetector:
    def __init__(self, failure_threshold: int = 3):
        self.failure_threshold = failure_threshold
        self._failed_attempts = defaultdict(int)
        self._event_ids = set()
        self._last_sequence = {}
        self._lock = Lock()

    def assess(self, event: VoiceAgentEvent) -> RiskAssessment:
        with self._lock:
            flags = []

            user_id = event.authorization.user_id
            conversation_id = event.conversation_id
            event_id = str(event.event_id)

            if event_id in self._event_ids:
                flags.append("DUPLICATE_EVENT_ID")
            else:
                self._event_ids.add(event_id)

            previous_sequence = self._last_sequence.get(conversation_id)

            if previous_sequence is not None:
                if event.sequence_number <= previous_sequence:
                    flags.append("INVALID_EVENT_SEQUENCE")

            # Only authenticated events may advance conversation order.
            # Otherwise an unauthenticated (blocked) event carrying a huge
            # sequence number would permanently block the real conversation.
            if event.authorization.authenticated:
                self._last_sequence[conversation_id] = max(
                    event.sequence_number,
                    previous_sequence or 0,
                )

            if not event.authorization.authenticated:
                self._failed_attempts[user_id] += 1
                flags.append("UNAUTHENTICATED_ATTEMPT")

            elif not event.authorization.user_confirmed:
                self._failed_attempts[user_id] += 1
                flags.append("MISSING_USER_CONFIRMATION")

            else:
                # A fully authenticated and confirmed event clears the
                # failure streak, so earlier failures can never lock a
                # legitimate user out permanently.
                self._failed_attempts[user_id] = 0

            if self._failed_attempts[user_id] >= self.failure_threshold:
                flags.append("REPEATED_FAILED_ATTEMPTS")

            if "REPEATED_FAILED_ATTEMPTS" in flags:
                risk_level = "HIGH"
            elif flags:
                risk_level = "MEDIUM"
            else:
                risk_level = "LOW"

            return RiskAssessment(
                risk_level=risk_level,
                flags=tuple(flags),
            )