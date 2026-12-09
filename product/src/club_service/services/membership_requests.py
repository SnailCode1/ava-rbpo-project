from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy.orm import Session

from club_service.core.errors import ConflictError, NotFoundError
from club_service.infrastructure.models import MembershipRequest
from club_service.repositories.membership_requests import get_request_by_key, get_request_user_id
from club_service.repositories.memberships import get_latest_paid_membership
from club_service.services.memberships import as_utc, lock_active_client, new_membership
from club_service.services.plans import get_active_plan


def create_membership_request(
    session: Session, user_id: int, plan_id: int, idempotency_key: UUID
) -> MembershipRequest:
    lock_active_client(session, user_id)
    existing = get_request_by_key(session, user_id, idempotency_key)
    if existing is not None:
        if existing.plan_id != plan_id:
            raise ConflictError("Idempotency key was already used for a different plan")
        return existing

    plan = get_active_plan(session, plan_id)
    request = MembershipRequest(
        user_id=user_id,
        plan_id=plan.id,
        idempotency_key=idempotency_key,
        duration_days=plan.duration_days,
        visits_limit=plan.visits_limit,
        freeze_days_limit=plan.freeze_days_limit,
    )
    session.add(request)
    session.commit()
    return request


def confirm_membership_request(
    session: Session, request_id: int, confirmed_by: int
) -> MembershipRequest:
    user_id = get_request_user_id(session, request_id)
    if user_id is None:
        raise NotFoundError("Membership request not found")
    user = lock_active_client(session, user_id)
    request = session.get(MembershipRequest, request_id)
    if request is None:
        raise NotFoundError("Membership request not found")
    if request.membership_id is not None:
        return request

    now = datetime.now(UTC)
    latest = get_latest_paid_membership(session, user_id, now)
    membership = new_membership(
        user=user,
        plan_id=request.plan_id,
        starts_at=as_utc(latest.expires_at) if latest is not None else now,
        duration_days=request.duration_days,
        visits_limit=request.visits_limit,
        freeze_days_limit=request.freeze_days_limit,
    )
    session.add(membership)
    session.flush()
    request.membership_id = membership.id
    request.confirmed_by = confirmed_by
    request.confirmed_at = now
    session.commit()
    return request
