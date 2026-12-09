from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field

from club_service.domain.enums import MembershipStatus


class MembershipCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    user_id: int = Field(gt=0)
    plan_id: int = Field(gt=0)


class MembershipResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    plan_id: int
    plan_name: str
    starts_at: datetime
    expires_at: datetime
    remaining_visits: int | None
    remaining_freeze_days: int
    status: MembershipStatus


class MembershipFreezeCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    starts_on: date = Field(description="First frozen day in UTC")
    ends_on: date = Field(description="First day after the freeze in UTC")


class MembershipFreezeResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    membership_id: int
    starts_on: date
    ends_on: date
