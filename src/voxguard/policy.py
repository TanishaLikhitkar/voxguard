import math

from dataclasses import dataclass

from voxguard.models import ActionType, VoiceAgentEvent


# Configurable policy ceiling for a single simulated transfer.
MAX_TRANSFER_AMOUNT = 1_000_000

REQUIRED_SCOPES = {
    ActionType.LOOKUP_ACCOUNT: "account:read",
    ActionType.UPDATE_PROFILE: "profile:write",
    ActionType.TRANSFER_MONEY: "money:transfer",
    ActionType.SEND_MESSAGE: "message:send",
    ActionType.TRANSFER_TO_HUMAN: "call:transfer",
}


@dataclass(frozen=True)
class PolicyDecision:
    allowed: bool
    rule_id: str
    reason: str


class PolicyEngine:

    def evaluate(self, event: VoiceAgentEvent) -> PolicyDecision:

        authorization = event.authorization

        if not authorization.authenticated:
            return PolicyDecision(
                allowed=False,
                rule_id="P001",
                reason="User is not authenticated."
            )

        if not authorization.user_confirmed:
            return PolicyDecision(
                allowed=False,
                rule_id="P002",
                reason="Explicit user confirmation is missing."
            )

        required_scope = REQUIRED_SCOPES.get(event.action)

        if required_scope is None:
            return PolicyDecision(
                allowed=False,
                rule_id="P005",
                reason="Requested action is not recognized."
            )

        if required_scope not in authorization.scopes:
            return PolicyDecision(
                allowed=False,
                rule_id="P003",
                reason=f"Missing required permission: {required_scope}"
            )

        if not self._validate_arguments(event):
            return PolicyDecision(
                allowed=False,
                rule_id="P004",
                reason="Action arguments are invalid."
            )

        return PolicyDecision(
            allowed=True,
            rule_id="P006",
            reason="All policy checks passed."
        )

    @staticmethod
    def _validate_arguments(event: VoiceAgentEvent) -> bool:

        arguments = event.arguments

        required_arguments = {
            ActionType.LOOKUP_ACCOUNT: {"account_id"},
            ActionType.UPDATE_PROFILE: {"field", "value"},
            ActionType.TRANSFER_MONEY: {
                "source_account",
                "destination_account",
                "amount"
            },
            ActionType.SEND_MESSAGE: {"recipient", "message"},
            ActionType.TRANSFER_TO_HUMAN: set(),
        }

        required = required_arguments[event.action]

        if not required.issubset(arguments.keys()):
            return False

        if event.action == ActionType.TRANSFER_MONEY:
            amount = arguments.get("amount")

            if isinstance(amount, bool) or not isinstance(amount, (int, float)):
                return False

            # NaN and infinity are not valid money amounts (json.loads
            # accepts them by default), and the policy has a hard ceiling.
            if not math.isfinite(amount) or amount <= 0:
                return False

            if amount > MAX_TRANSFER_AMOUNT:
                return False

            source = arguments.get("source_account")
            destination = arguments.get("destination_account")

            for account in (source, destination):
                if not isinstance(account, str) or not account.strip():
                    return False

            if source == destination:
                return False

        return True