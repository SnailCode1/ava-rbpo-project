from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from club_service.infrastructure.models import MembershipRequest


def get_request_by_key(session: Session, user_id: int, key: UUID) -> MembershipRequest | None:
    return session.scalar(
        select(MembershipRequest).where(
            MembershipRequest.user_id == user_id,
            MembershipRequest.idempotency_key == key,
        )
    )


def list_membership_requests(session: Session, user_id: int) -> list[MembershipRequest]:
    return list(
        session.scalars(
            select(MembershipRequest)
            .where(MembershipRequest.user_id == user_id)
            .order_by(MembershipRequest.id.desc())
        )
    )


def get_request_user_id(session: Session, request_id: int) -> int | None:
    return session.scalar(
        select(MembershipRequest.user_id).where(MembershipRequest.id == request_id)
    )
