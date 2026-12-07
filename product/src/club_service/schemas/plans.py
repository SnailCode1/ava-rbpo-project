from datetime import datetime
from typing import Annotated, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

PlanName = Annotated[str, Field(min_length=1, max_length=120)]
PositiveLimit = Annotated[int, Field(gt=0, le=2_147_483_647)]
FreezeLimit = Annotated[int, Field(ge=0, le=2_147_483_647)]


class MembershipPlanCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: PlanName
    duration_days: PositiveLimit
    visits_limit: PositiveLimit | None = None
    freeze_days_limit: FreezeLimit = 0


class MembershipPlanUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: PlanName | None = None
    duration_days: PositiveLimit | None = None
    visits_limit: PositiveLimit | None = None
    freeze_days_limit: FreezeLimit | None = None
    is_active: bool | None = None

    @model_validator(mode="after")
    def reject_null_values(self) -> Self:
        if any(getattr(self, name) is None for name in self.model_fields_set - {"visits_limit"}):
            raise ValueError("Only visits_limit can be null")
        return self


class MembershipPlanResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    duration_days: int
    visits_limit: int | None
    freeze_days_limit: int
    is_active: bool
    created_at: datetime
