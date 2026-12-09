from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from club_service.domain.enums import UserRole
from club_service.infrastructure.models import Membership, MembershipPlan, MembershipRequest, User
from tests.conftest import ApiClient


def test_request_confirmation_issues_once_and_renewal_follows_frozen_term(
    api_client: ApiClient,
    session_factory: sessionmaker[Session],
    user_factory: Callable[[str, UserRole], User],
    auth_headers: Callable[[User], dict[str, str]],
) -> None:
    client = user_factory("client@example.com", UserRole.CLIENT)
    other = user_factory("other@example.com", UserRole.CLIENT)
    employee = user_factory("employee@example.com", UserRole.EMPLOYEE)
    admin = user_factory("admin@example.com", UserRole.ADMIN)
    client_headers = auth_headers(client)
    other_headers = auth_headers(other)
    staff_headers = auth_headers(employee)
    with session_factory() as session:
        plan = MembershipPlan(
            name="Standard", duration_days=30, visits_limit=12, freeze_days_limit=5
        )
        session.add(plan)
        session.commit()
        plan_id = plan.id

    requests_path = "/api/v1/membership-requests"
    payload = {"plan_id": plan_id, "idempotency_key": str(uuid4())}
    assert (
        api_client.post(
            requests_path, json={**payload, "user_id": other.id}, headers=client_headers
        ).status_code
        == 422
    )
    created = api_client.post(requests_path, json=payload, headers=client_headers)
    assert created.status_code == 201
    pending = created.json()
    assert pending["user_id"] == client.id
    assert pending["status"] == "pending"
    assert pending["membership_id"] is None
    assert api_client.get("/api/v1/memberships/me", headers=client_headers).status_code == 404
    duplicate = api_client.post(requests_path, json=payload, headers=client_headers)
    assert duplicate.json()["id"] == pending["id"]
    conflict = api_client.post(
        requests_path, json={**payload, "plan_id": plan_id + 1}, headers=client_headers
    )
    assert conflict.status_code == 409
    staff_requests = f"/api/v1/users/{client.id}/membership-requests"
    assert api_client.get(staff_requests, headers=other_headers).status_code == 403
    assert api_client.get(f"{requests_path}/me", headers=other_headers).json() == []
    assert api_client.get(staff_requests, headers=staff_headers).json()[0]["id"] == pending["id"]

    confirm_path = f"{requests_path}/{pending['id']}/confirm"
    assert api_client.post(confirm_path, headers=client_headers).status_code == 403
    edited = api_client.request(
        "PATCH",
        f"/api/v1/membership-plans/{plan_id}",
        json={"visits_limit": 20},
        headers=auth_headers(admin),
    )
    assert edited.status_code == 200

    confirmed = api_client.post(confirm_path, headers=staff_headers)
    assert confirmed.status_code == 200
    payment = confirmed.json()
    assert payment["status"] == "confirmed"
    assert api_client.post(confirm_path, headers=staff_headers).json() == payment

    renewal = api_client.post(
        requests_path,
        json={**payload, "idempotency_key": str(uuid4())},
        headers=client_headers,
    )
    assert renewal.status_code == 201
    renewed = api_client.post(
        f"{requests_path}/{renewal.json()['id']}/confirm", headers=staff_headers
    )
    assert renewed.status_code == 200
    tomorrow = datetime.now(UTC).date() + timedelta(days=1)
    freeze = api_client.post(
        "/api/v1/memberships/me/freezes",
        headers=client_headers,
        json={
            "starts_on": tomorrow.isoformat(),
            "ends_on": (tomorrow + timedelta(days=2)).isoformat(),
        },
    )
    assert freeze.status_code == 201
    active = api_client.get("/api/v1/memberships/me", headers=client_headers)
    assert active.json()["id"] == payment["membership_id"]
    with session_factory() as session:
        current, future = session.scalars(select(Membership).order_by(Membership.starts_at)).all()
        assert current.remaining_visits == 12
        assert current.remaining_freeze_days == 3
        assert current.expires_at == future.starts_at
        assert current.expires_at - current.starts_at == timedelta(days=32)
        assert future.expires_at - future.starts_at == timedelta(days=30)
        assert future.id == renewed.json()["membership_id"]
        assert future.remaining_visits == 20
        assert session.get_one(MembershipRequest, pending["id"]).confirmed_by == employee.id
