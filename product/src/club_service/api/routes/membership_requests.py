from typing import Annotated

from fastapi import APIRouter, Depends, status

from club_service.api.dependencies import SessionDependency
from club_service.api.dependencies.auth import require_client, require_employee
from club_service.infrastructure.models import User
from club_service.repositories.membership_requests import list_membership_requests
from club_service.schemas.membership_requests import (
    MembershipRequestCreate,
    MembershipRequestResponse,
)
from club_service.services.membership_requests import (
    confirm_membership_request,
    create_membership_request,
)

router = APIRouter(tags=["membership requests"])


@router.post(
    "/membership-requests",
    response_model=MembershipRequestResponse,
    status_code=status.HTTP_201_CREATED,
)
def submit_request(
    data: MembershipRequestCreate,
    session: SessionDependency,
    client: Annotated[User, Depends(require_client)],
) -> MembershipRequestResponse:
    return MembershipRequestResponse.model_validate(
        create_membership_request(session, client.id, data.plan_id, data.idempotency_key)
    )


@router.get("/membership-requests/me", response_model=list[MembershipRequestResponse])
def list_own_requests(
    session: SessionDependency, client: Annotated[User, Depends(require_client)]
) -> list[MembershipRequestResponse]:
    return [
        MembershipRequestResponse.model_validate(request)
        for request in list_membership_requests(session, client.id)
    ]


@router.get("/users/{user_id}/membership-requests", response_model=list[MembershipRequestResponse])
def list_client_requests(
    user_id: int,
    session: SessionDependency,
    _: Annotated[User, Depends(require_employee)],
) -> list[MembershipRequestResponse]:
    return [
        MembershipRequestResponse.model_validate(request)
        for request in list_membership_requests(session, user_id)
    ]


@router.post("/membership-requests/{request_id}/confirm", response_model=MembershipRequestResponse)
def confirm_payment(
    request_id: int,
    session: SessionDependency,
    employee: Annotated[User, Depends(require_employee)],
) -> MembershipRequestResponse:
    return MembershipRequestResponse.model_validate(
        confirm_membership_request(session, request_id, employee.id)
    )
