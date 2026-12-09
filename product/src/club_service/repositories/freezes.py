from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from club_service.infrastructure.models import MembershipFreeze


def has_overlapping_freeze(
    session: Session, membership_id: int, starts_on: date, ends_on: date
) -> bool:
    overlap = select(MembershipFreeze.id).where(
        MembershipFreeze.membership_id == membership_id,
        MembershipFreeze.starts_on < ends_on,
        MembershipFreeze.ends_on > starts_on,
    )
    return bool(session.scalar(select(overlap.exists())))


def is_membership_frozen(session: Session, membership_id: int, day: date) -> bool:
    active_freeze = select(MembershipFreeze.id).where(
        MembershipFreeze.membership_id == membership_id,
        MembershipFreeze.starts_on <= day,
        MembershipFreeze.ends_on > day,
    )
    return bool(session.scalar(select(active_freeze.exists())))
