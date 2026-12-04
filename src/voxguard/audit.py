import json
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from threading import Lock
from typing import Any


@dataclass(frozen=True)
class AuditRecord:
    event_id: str
    conversation_id: str
    sequence_number: int
    action: str
    user_id: str
    allowed: bool
    executed: bool
    rule_id: str
    reason: str
    timestamp: str
    risk_flags: tuple[str, ...] = ()


class AuditLogger:
    def __init__(self):
        self._records: list[AuditRecord] = []
        self._lock = Lock()

    def record(
        self,
        event: Any,
        result: Any,
        risk_flags: tuple[str, ...] = (),
    ) -> AuditRecord:
        record = AuditRecord(
            event_id=str(event.event_id),
            conversation_id=event.conversation_id,
            sequence_number=event.sequence_number,
            action=event.action.value,
            user_id=event.authorization.user_id,
            allowed=result.allowed,
            executed=result.executed,
            rule_id=result.rule_id,
            reason=result.reason,
            timestamp=datetime.now(timezone.utc).isoformat(),
            risk_flags=risk_flags,
        )

        with self._lock:
            self._records.append(record)

        return record

    def get_records(self) -> list[AuditRecord]:
        with self._lock:
            return list(self._records)

    def export_json(self) -> list[dict[str, Any]]:
        with self._lock:
            return [asdict(record) for record in self._records]

    def save_json(self, file_path: str = "artifacts/audit_log.json") -> str:
        data = self.export_json()
        path = Path(file_path)
        path.parent.mkdir(parents=True, exist_ok=True)

        with path.open("w", encoding="utf-8") as file:
            json.dump(data, file, indent=4)

        return str(path)

    def count(self) -> int:
        with self._lock:
            return len(self._records)