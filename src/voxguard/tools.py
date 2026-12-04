from threading import Lock
from typing import Any

from voxguard.models import ActionType, VoiceAgentEvent


class ProtectedToolExecutor:
    """
    Executes simulated tools only when called with the
    capability token held by the Safety Gateway.
    """

    def __init__(self, gateway_token: object):
        self.__gateway_token = gateway_token
        self._execution_count = 0
        self._lock = Lock()

    def execute(
        self,
        event: VoiceAgentEvent,
        *,
        gate_token: object,
    ) -> dict[str, Any]:

        if gate_token is not self.__gateway_token:
            raise PermissionError(
                "Tool execution must be authorized by the Safety Gateway."
            )

        with self._lock:
            self._execution_count += 1

        if event.action == ActionType.LOOKUP_ACCOUNT:
            return {
                "status": "simulated",
                "action": event.action.value,
                "message": "Account lookup simulated successfully.",
            }

        if event.action == ActionType.UPDATE_PROFILE:
            return {
                "status": "simulated",
                "action": event.action.value,
                "message": "Profile update simulated successfully.",
            }

        if event.action == ActionType.TRANSFER_MONEY:
            return {
                "status": "simulated",
                "action": event.action.value,
                "transaction_status": "SIMULATED_NOT_REAL",
                "message": "No real money was transferred.",
            }

        if event.action == ActionType.SEND_MESSAGE:
            return {
                "status": "simulated",
                "action": event.action.value,
                "message": "Message sending simulated successfully.",
            }

        if event.action == ActionType.TRANSFER_TO_HUMAN:
            return {
                "status": "simulated",
                "action": event.action.value,
                "message": "Human handoff simulated successfully.",
            }

        raise ValueError("Unsupported tool action.")

    @property
    def execution_count(self) -> int:
        with self._lock:
            return self._execution_count