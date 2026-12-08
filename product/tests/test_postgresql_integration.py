import os
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from pathlib import Path
from threading import Barrier
from uuid import UUID, uuid4

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, event, func, select, text
from sqlalchemy.engine import Engine
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker

from club_service.core.errors import ConflictError
from club_service.core.security import create_access_token, hash_password
from club_service.domain.enums import MembershipStatus, UserRole
from club_service.infrastructure.database import get_session
from club_service.infrastructure.models import Membership, MembershipPlan, User, Visit
from club_service.main import app
from club_service.services.freezes import freeze_membership
from club_service.services.membership_requests import (
    confirm_membership_request,
    create_membership_request,
)
from club_service.services.visits import register_visit
from tests.conftest import ApiClient

pytestmark = pytest.mark.postgresql


@pytest.fixture
def postgres_engine() -> Iterator[Engine]:
    database_url = os.getenv("TEST_DATABASE_URL")
    if not database_url:
        pytest.skip("TEST_DATABASE_URL is not configured")

    schema = f"club_test_{uuid4().hex}"
    admin_engine = create_engine(database_url)
    with admin_engine.begin() as connection:
        connection.execute(text(f'CREATE SCHEMA "{schema}"'))
    engine = create_engine(
        database_url,
        connect_args={"options": f"-csearch_path={schema} -cstatement_timeout=8000"},
    )
    try:
        yield engine
    finally:
        engine.dispose()
        with admin_engine.begin() as connection:
            connection.execute(text(f'DROP SCHEMA "{schema}" CASCADE'))
        admin_engine.dispose()


def _upgrade(engine: Engine, revision: str) -> None:
    config = Config()
    config.set_main_option(
        "script_location", str(Path(__file__).resolve().parents[1] / "migrations")
    )
    with engine.connect() as connection:
        config.attributes["connection"] = connection
        command.upgrade(config, revision)


@pytest.fixture
def postgres_factory(postgres_engine: Engine) -> sessionmaker[Session]:
    _upgrade(postgres_engine, "head")
    return sessionmaker(bind=postgres_engine, expire_on_commit=False)


def _seed_membership(
    factory: sessionmaker[Session], *, remaining_visits: int = 2
) -> tuple[int, int, int]:
    now = datetime.now(UTC)
    with factory() as session:
        employee = User(
            email="employee-integration@example.com",
            password_hash=hash_password("secure-password"),
            role=UserRole.EMPLOYEE,
        )
        client = User(
            email="client-integration@example.com",
            password_hash=hash_password("secure-password"),
            role=UserRole.CLIENT,
        )
        plan = MembershipPlan(
            name="Integration plan",
            duration_days=30,
            visits_limit=2,
            freeze_days_limit=0,
        )
        membership = Membership(
            user=client,
            plan=plan,
            starts_at=now,
            expires_at=now + timedelta(days=30),
            remaining_visits=remaining_visits,
            status=MembershipStatus.ACTIVE,
        )
        session.add_all([employee, membership])
        session.commit()
        return client.id, employee.id, membership.id


def test_postgresql_visit_idempotency_and_unique_constraint(
    postgres_factory: sessionmaker[Session],
) -> None:
    client_id, employee_id, membership_id = _seed_membership(postgres_factory)
    with postgres_factory() as session:
        key = uuid4()

        first = register_visit(session, client_id, employee_id, key)
        second = register_visit(session, client_id, employee_id, key)

        assert first.id == second.id
        assert session.scalar(select(func.count()).select_from(Visit)) == 1
        assert session.get_one(Membership, membership_id).remaining_visits == 1

        duplicate = Visit(
            membership_id=membership_id,
            registered_by=employee_id,
            visited_at=datetime.now(UTC),
            idempotency_key=key,
        )
        session.add(duplicate)
        with pytest.raises(IntegrityError):
            session.commit()
        session.rollback()
        assert session.scalar(select(func.count()).select_from(Visit)) == 1


def test_upgrade_preserves_existing_membership_and_backfills_freeze_days(
    postgres_engine: Engine,
) -> None:
    _upgrade(postgres_engine, "20261004_01")
    with postgres_engine.begin() as connection:
        connection.execute(
            text("""
                INSERT INTO users (id, email, password_hash, role)
                VALUES (1, 'legacy@example.com', 'test-hash', 'CLIENT')
                """)
        )
        connection.execute(
            text("""
                INSERT INTO membership_plans (id, name, duration_days, freeze_days_limit)
                VALUES (1, 'Legacy', 30, 7)
                """)
        )
        connection.execute(
            text("""
                INSERT INTO memberships
                    (id, user_id, plan_id, starts_at, expires_at, remaining_visits, status)
                VALUES (1, 1, 1, now(), now() + interval '30 days', 3, 'ACTIVE')
                """)
        )

    _upgrade(postgres_engine, "head")

    with Session(postgres_engine) as session:
        membership = session.get_one(Membership, 1)
        assert membership.remaining_visits == 3
        assert membership.remaining_freeze_days == 7
        assert membership.plan.name == "Legacy"


@pytest.mark.parametrize("same_key", [True, False])
def test_concurrent_visits_cannot_spend_the_last_visit_twice(
    postgres_factory: sessionmaker[Session], same_key: bool
) -> None:
    client_id, employee_id, membership_id = _seed_membership(postgres_factory, remaining_visits=1)
    start = Barrier(2, timeout=5)

    def try_visit(key: UUID) -> int | None:
        with postgres_factory() as session:
            start.wait()
            try:
                return register_visit(session, client_id, employee_id, key).id
            except ConflictError:
                return None

    key = uuid4()
    with ThreadPoolExecutor(max_workers=2) as executor:
        results = list(executor.map(try_visit, (key, key if same_key else uuid4())))

    with postgres_factory() as session:
        visit = session.scalars(select(Visit)).one()
        assert session.get_one(Membership, membership_id).remaining_visits == 0
        assert results.count(visit.id) == (2 if same_key else 1)
        assert results.count(None) == (0 if same_key else 1)


def test_concurrent_payment_confirmation_creates_only_one_paid_term(
    postgres_factory: sessionmaker[Session],
) -> None:
    client_id, employee_id, membership_id = _seed_membership(postgres_factory)
    with postgres_factory() as session:
        initial = session.get_one(Membership, membership_id)
        request = create_membership_request(session, client_id, initial.plan_id, uuid4())
        request_id = request.id
        initial_expiry = initial.expires_at

    start = Barrier(2, timeout=5)

    def confirm() -> int | None:
        with postgres_factory() as session:
            start.wait()
            return confirm_membership_request(session, request_id, employee_id).membership_id

    with ThreadPoolExecutor(max_workers=2) as executor:
        first = executor.submit(confirm)
        second = executor.submit(confirm)
        first_id = first.result(timeout=12)
        assert first_id is not None
        assert first_id == second.result(timeout=12)

    with postgres_factory() as session:
        new_term = session.get_one(Membership, first_id)
        assert new_term.starts_at == initial_expiry
        assert session.scalar(select(func.count()).select_from(Membership)) == 2


def test_concurrent_freezes_cannot_exceed_remaining_days(
    postgres_factory: sessionmaker[Session],
) -> None:
    client_id, _, membership_id = _seed_membership(postgres_factory)
    with postgres_factory() as session:
        membership = session.get_one(Membership, membership_id)
        membership.remaining_freeze_days = 3
        initial_expiry = membership.expires_at
        session.commit()

    tomorrow = datetime.now(UTC).date() + timedelta(days=1)
    start = Barrier(2, timeout=5)

    def try_freeze(offset: int) -> bool:
        with postgres_factory() as session:
            starts_on = tomorrow + timedelta(days=offset)
            start.wait()
            try:
                freeze_membership(session, client_id, starts_on, starts_on + timedelta(days=2))
            except ConflictError:
                return False
            return True

    with ThreadPoolExecutor(max_workers=2) as executor:
        results = list(executor.map(try_freeze, (0, 3)))

    assert results.count(True) == 1
    with postgres_factory() as session:
        membership = session.get_one(Membership, membership_id)
        assert membership.remaining_freeze_days == 1
        assert membership.expires_at == initial_expiry + timedelta(days=2)


def test_database_failure_after_visit_flush_rolls_back_both_changes(
    postgres_factory: sessionmaker[Session],
) -> None:
    client_id, employee_id, membership_id = _seed_membership(postgres_factory)

    def fail_after_flush(session: Session, _: object) -> None:
        session.execute(text("SELECT 1 / 0"))

    def failing_session() -> Iterator[Session]:
        with postgres_factory() as session:
            event.listen(session, "after_flush_postexec", fail_after_flush, once=True)
            yield session

    app.dependency_overrides[get_session] = failing_session
    try:
        response = ApiClient().post(
            "/api/v1/visits",
            json={"user_id": client_id, "idempotency_key": str(uuid4())},
            headers={"Authorization": f"Bearer {create_access_token(employee_id)}"},
        )
    finally:
        app.dependency_overrides.pop(get_session, None)

    assert response.status_code == 503
    assert response.json() == {"detail": "Database is unavailable"}
    with postgres_factory() as session:
        assert session.get_one(Membership, membership_id).remaining_visits == 2
        assert session.scalar(select(func.count()).select_from(Visit)) == 0
