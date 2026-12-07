from sqlalchemy import select
from sqlalchemy.orm import Session

from club_service.infrastructure.models import MembershipPlan


def get_plan_by_id(
    session: Session, plan_id: int, *, for_update: bool = False
) -> MembershipPlan | None:
    return session.get(MembershipPlan, plan_id, with_for_update=for_update)


def list_plans(session: Session, *, active_only: bool = True) -> list[MembershipPlan]:
    statement = select(MembershipPlan).order_by(MembershipPlan.id)
    if active_only:
        statement = statement.where(MembershipPlan.is_active.is_(True))
    return list(session.scalars(statement))
