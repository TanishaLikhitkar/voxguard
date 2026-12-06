from dataclasses import dataclass
from typing import Any

from voxguard.audit import AuditLogger
from voxguard.models import VoiceAgentEvent
from voxguard.policy import PolicyEngine
from voxguard.risk import RiskDetector
from voxguard.tools import ProtectedToolExecutor


@dataclass(frozen=True)
class GatewayResult:
    allowed: bool
    executed: bool
    rule_id: str
    reason: str
    output: dict[str, Any] | None = None
    risk_level: str = "LOW"
    risk_flags: tuple[str, ...] = ()


class SafetyGateway:
    def __init__(self):
        self.__execution_token = object()
        self.__policy_engine = PolicyEngine()
        self.__tool_executor = ProtectedToolExecutor(self.__execution_token)

        self.audit_logger = AuditLogger()
        self.risk_detector = RiskDetector()

    def process(self, event: VoiceAgentEvent) -> GatewayResult:
        risk = self.risk_detector.assess(event)
        decision = self.__policy_engine.evaluate(event)

        integrity_flags = {
            "DUPLICATE_EVENT_ID",
            "INVALID_EVENT_SEQUENCE",
        }

        integrity_violation = any(
            flag in integrity_flags for flag in risk.flags
        )

        if risk.risk_level == "HIGH":
            allowed = False
            executed = False
            rule_id = "R001"
            reason = "High-risk activity detected. Action blocked."
            output = None

        elif integrity_violation:
            allowed = False
            executed = False
            rule_id = "R002"
            reason = "Event integrity violation detected. Action blocked."
            output = None

        elif not decision.allowed:
            allowed = False
            executed = False
            rule_id = decision.rule_id
            reason = decision.reason
            output = None

        else:
            allowed = True
            executed = True
            rule_id = decision.rule_id
            reason = decision.reason

            try:
                output = self.__tool_executor.execute(
                    event,
                    gate_token=self.__execution_token,
                )
            except Exception:
                # Fail closed AND stay auditable: a tool failure must still
                # produce an audit record that says nothing was completed.
                executed = False
                rule_id = "E001"
                reason = "Tool execution failed. No action was completed."
                output = None

        result = GatewayResult(
            allowed=allowed,
            executed=executed,
            rule_id=rule_id,
            reason=reason,
            output=output,
            risk_level=risk.risk_level,
            risk_flags=risk.flags,
        )

        self.audit_logger.record(
            event,
            result,
            risk_flags=risk.flags,
        )

        return result

    @property
    def execution_count(self) -> int:
        return self.__tool_executor.execution_count