from datetime import datetime
from enum import Enum
from typing import Any
from uuid import UUID

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, StrictBool


class ActionType(str, Enum):
    LOOKUP_ACCOUNT = "lookup_account"
    UPDATE_PROFILE = "update_profile"
    TRANSFER_MONEY = "transfer_money"
    SEND_MESSAGE = "send_message"
    TRANSFER_TO_HUMAN = "transfer_to_human"


class AuthorizationContext(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True,
        validate_assignment=True,
    )

    user_id: str = Field(min_length=1)
    authenticated: StrictBool
    user_confirmed: StrictBool
    scopes: list[str] = Field(default_factory=list)


class VoiceAgentEvent(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True,
        validate_assignment=True,
    )

    event_id: UUID
    conversation_id: str = Field(min_length=1)
    sequence_number: int = Field(ge=1)
    occurred_at: AwareDatetime
    action: ActionType
    arguments: dict[str, Any]
    authorization: AuthorizationContext