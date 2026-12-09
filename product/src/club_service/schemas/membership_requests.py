from datetime import UTC, datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


class MembershipRequestCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    plan_id: int = Field(gt=0)
    idempotency_key: UUID


class MembershipRequestResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    plan_id: int
    status: Literal["pending", "confirmed"]
    duration_days: int
    visits_limit: int | None
    freeze_days_limit: int
    membership_id: int | None
    confirmed_at: datetime | None
    created_at: datetime

    @field_validator("created_at", "confirmed_at")
    @classmethod
    def normalize_timestamp(cls, value: datetime | None) -> datetime | None:
        if value is None:
            return None
        return value.replace(tzinfo=value.tzinfo or UTC).astimezone(UTC)
