from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from uuid import uuid4

from sqlalchemy import func, select
from sqlalchemy.orm import Session, sessionmaker

from club_service.domain.enums import UserRole
from club_service.infrastructure.models import Membership, MembershipFreeze, MembershipPlan, User
from tests.conftest import ApiClient


def test_client_freezes_own_membership_within_days_and_overlap_limits(
    api_client: ApiClient,
    session_factory: sessionmaker[Session],
    user_factory: Callable[[str, UserRole], User],
    auth_headers: Callable[[User], dict[str, str]],
) -> None:
    client = user_factory("client@example.com", UserRole.CLIENT)
    employee = user_factory("employee@example.com", UserRole.EMPLOYEE)
    other_client = user_factory("other@example.com", UserRole.CLIENT)
    with session_factory() as session:
        plan = MembershipPlan(name="Freezable", duration_days=30, freeze_days_limit=5)
        session.add(plan)
        session.commit()
        plan_id = plan.id
    staff_headers = auth_headers(employee)
    issued = api_client.post(
        "/api/v1/memberships",
        json={"user_id": client.id, "plan_id": plan_id},
        headers=staff_headers,
    )
    assert issued.status_code == 201
    staff_membership_path = f"/api/v1/users/{client.id}/membership"
    original = api_client.get(staff_membership_path, headers=staff_headers)
    assert original.status_code == 200
    original_expiry = datetime.fromisoformat(original.json()["expires_at"])
    tomorrow = datetime.now(UTC).date() + timedelta(days=1)

    def period(start: int, end: int) -> dict[str, str]:
        return {
            "starts_on": (tomorrow + timedelta(days=start)).isoformat(),
            "ends_on": (tomorrow + timedelta(days=end)).isoformat(),
        }

    client_headers = auth_headers(client)
    own_path = "/api/v1/memberships/me/freezes"
    staff_path = f"{staff_membership_path}/freezes"
    other_headers = auth_headers(other_client)
    response = api_client.post(own_path, json=period(0, 2), headers=client_headers)
    assert response.status_code == 201
    assert response.json()["membership_id"] == issued.json()["id"]
    assert api_client.post(staff_path, json=period(2, 3), headers=other_headers).status_code == 403
    assert api_client.get(staff_membership_path, headers=other_headers).status_code == 403
    assert api_client.post(staff_path, json=period(2, 3), headers=staff_headers).status_code == 201

    for rejected_period in [period(1, 2), period(4, 7), period(4, 4), period(-2, -1)]:
        rejected = api_client.post(own_path, json=rejected_period, headers=client_headers)
        assert rejected.status_code == 409

    current = api_client.get(staff_membership_path, headers=staff_headers)
    assert current.status_code == 200
    assert current.json()["remaining_freeze_days"] == 2
    assert datetime.fromisoformat(current.json()["expires_at"]) == original_expiry + timedelta(
        days=3
    )
    with session_factory() as session:
        assert session.scalar(select(func.count()).select_from(MembershipFreeze)) == 2


def test_visit_during_freeze_leaves_remaining_visits_unchanged(
    api_client: ApiClient,
    session_factory: sessionmaker[Session],
    user_factory: Callable[[str, UserRole], User],
    auth_headers: Callable[[User], dict[str, str]],
) -> None:
    client = user_factory("client@example.com", UserRole.CLIENT)
    employee = user_factory("employee@example.com", UserRole.EMPLOYEE)
    now = datetime.now(UTC)
    with session_factory() as session:
        membership = Membership(
            user_id=client.id,
            plan=MembershipPlan(name="Freezable", duration_days=30, visits_limit=2),
            starts_at=now - timedelta(days=3),
            expires_at=now + timedelta(days=30),
            remaining_visits=2,
        )
        session.add(membership)
        session.flush()
        session.add(
            MembershipFreeze(
                membership_id=membership.id,
                starts_on=now.date(),
                ends_on=now.date() + timedelta(days=1),
            )
        )
        session.commit()

    visit = api_client.post(
        "/api/v1/visits",
        json={"user_id": client.id, "idempotency_key": str(uuid4())},
        headers=auth_headers(employee),
    )
    assert visit.status_code == 409
    assert visit.json()["detail"] == "Membership is frozen"
    assert api_client.get("/api/v1/visits/me", headers=auth_headers(client)).json() == []
    current = api_client.get("/api/v1/memberships/me", headers=auth_headers(client))
    assert current.json()["remaining_visits"] == 2
