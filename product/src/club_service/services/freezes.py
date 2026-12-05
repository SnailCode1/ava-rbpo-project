from datetime import UTC, date, datetime, time, timedelta

from sqlalchemy.orm import Session

from club_service.core.errors import ConflictError
from club_service.infrastructure.models import MembershipFreeze
from club_service.repositories.freezes import has_overlapping_freeze
from club_service.repositories.memberships import get_current_membership, list_future_memberships
from club_service.services.memberships import as_utc, lock_active_client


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
    expiry = as_utc(membership.expires_at)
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
    extension = timedelta(days=days)
    future_memberships = list_future_memberships(session, user_id, now)
    try:
        membership.expires_at = expiry + extension
        for future in future_memberships:
            future.starts_at = as_utc(future.starts_at) + extension
            future.expires_at = as_utc(future.expires_at) + extension
    except OverflowError as error:
        raise ConflictError(
            "The freeze moves a membership beyond the supported date range"
        ) from error
    membership.remaining_freeze_days -= days
    session.add(freeze)
    session.commit()
    return freeze
