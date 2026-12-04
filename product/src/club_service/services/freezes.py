from datetime import UTC, date, datetime, time, timedelta

from sqlalchemy.orm import Session

from club_service.core.errors import ConflictError
from club_service.infrastructure.models import MembershipFreeze
from club_service.repositories.freezes import has_overlapping_freeze
from club_service.repositories.memberships import get_current_membership
from club_service.services.memberships import lock_active_client


def freeze_membership(
    session: Session, user_id: int, starts_on: date, ends_on: date
) -> MembershipFreeze:
    days = (ends_on - starts_on).days
    if days <= 0:
        raise ConflictError("The end of the freeze must follow its start")

    lock_active_client(session, user_id)
    now = datetime.now(UTC)
    membership = get_current_membership(session, user_id, now, for_update=True)
    if membership is None:
        raise ConflictError("User does not have a valid active membership")

    freeze_start = datetime.combine(starts_on, time.min, tzinfo=UTC)
    expiry = membership.expires_at
    expiry = expiry.replace(tzinfo=expiry.tzinfo or UTC).astimezone(UTC)
    if not now <= freeze_start < expiry:
        raise ConflictError("The freeze must start in the future within the membership term")
    if days > membership.remaining_freeze_days:
        raise ConflictError("The freeze exceeds the remaining day limit")
    if has_overlapping_freeze(session, membership.id, starts_on, ends_on):
        raise ConflictError("The freeze overlaps an existing period")

    freeze = MembershipFreeze(
        membership_id=membership.id,
        starts_on=starts_on,
        ends_on=ends_on,
    )
    membership.remaining_freeze_days -= days
    membership.expires_at = expiry + timedelta(days=days)
    session.add(freeze)
    session.commit()
    return freeze
