
from dataclasses import dataclass
from typing import Any

from voxguard.models import VoiceAgentEvent
from voxguard.policy import PolicyEngine
from voxguard.tools import ProtectedToolExecutor


@dataclass(frozen=True)
class GatewayResult:
    allowed: bool
    executed: bool
    rule_id: str
    reason: str
    output: dict[str, Any] | None = None


class SafetyGateway:

    def __init__(self):
        self.__execution_token = object()

        self.__policy_engine = PolicyEngine()

        self.__tool_executor = ProtectedToolExecutor(
            self.__execution_token
        )

    def process(self, event: VoiceAgentEvent) -> GatewayResult:

        decision = self.__policy_engine.evaluate(event)

        if not decision.allowed:
            return GatewayResult(
                allowed=False,
                executed=False,
                rule_id=decision.rule_id,
                reason=decision.reason,
                output=None
            )

        output = self.__tool_executor.execute(
            event,
            gate_token=self.__execution_token
        )

        return GatewayResult(
            allowed=True,
            executed=True,
            rule_id=decision.rule_id,
            reason=decision.reason,
            output=output
        )

    @property
    def execution_count(self) -> int:
        return self.__tool_executor.execution_count
