from collections.abc import Callable
from datetime import UTC, datetime, timedelta

import jwt
import pytest

from club_service.core.security import ALGORITHM
from club_service.core.settings import EXAMPLE_JWT_SECRET, LOCAL_JWT_SECRET, Settings, get_settings
from club_service.domain.enums import UserRole
from club_service.infrastructure.models import User
from tests.conftest import ApiClient


def test_successful_registration(api_client: ApiClient) -> None:
    response = api_client.post(
        "/api/v1/auth/register",
        json={"email": "Client@Example.com", "password": "secure-password"},
    )

    assert response.status_code == 201
    assert response.json()["email"] == "client@example.com"
    assert response.json()["role"] == "CLIENT"
    assert "password" not in response.json()
    assert "password_hash" not in response.json()


def test_duplicate_email_is_rejected(api_client: ApiClient) -> None:
    payload = {"email": "client@example.com", "password": "secure-password"}
    assert api_client.post("/api/v1/auth/register", json=payload).status_code == 201

    response = api_client.post("/api/v1/auth/register", json=payload)

    assert response.status_code == 409


def test_registration_cannot_set_role(api_client: ApiClient) -> None:
    response = api_client.post(
        "/api/v1/auth/register",
        json={
            "email": "client@example.com",
            "password": "secure-password",
            "role": "ADMIN",
        },
    )

    assert response.status_code == 422


@pytest.mark.parametrize(("path", "password"), [("register", "short!"), ("login", "x" * 129)])
def test_validation_error_does_not_return_password(
    api_client: ApiClient, path: str, password: str
) -> None:
    response = api_client.post(
        f"/api/v1/auth/{path}",
        json={"email": "client@example.com", "password": password},
    )

    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["body", "password"]
    assert password not in response.text


def test_successful_login_and_current_user(api_client: ApiClient) -> None:
    api_client.post(
        "/api/v1/auth/register",
        json={"email": "client@example.com", "password": "secure-password"},
    )

    login = api_client.post(
        "/api/v1/auth/login",
        json={"email": "client@example.com", "password": "secure-password"},
    )
    token = login.json()["access_token"]
    current_user = api_client.get(
        "/api/v1/users/me",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert login.status_code == 200
    assert login.json()["token_type"] == "bearer"
    assert current_user.status_code == 200
    assert current_user.json()["email"] == "client@example.com"
    assert "password_hash" not in current_user.json()


def test_wrong_password_is_rejected(api_client: ApiClient) -> None:
    api_client.post(
        "/api/v1/auth/register",
        json={"email": "client@example.com", "password": "secure-password"},
    )

    response = api_client.post(
        "/api/v1/auth/login",
        json={"email": "client@example.com", "password": "wrong-password"},
    )

    assert response.status_code == 401


def test_protected_endpoint_requires_token(api_client: ApiClient) -> None:
    assert api_client.get("/api/v1/users/me").status_code == 401


@pytest.mark.parametrize("invalid", ["expired", "missing_expiry", "wrong_signature"])
def test_protected_endpoint_rejects_invalid_token(
    api_client: ApiClient, user_factory: Callable[[str, UserRole], User], invalid: str
) -> None:
    user = user_factory("client@example.com", UserRole.CLIENT)
    now = datetime.now(UTC)
    claims = {"sub": str(user.id)}
    if invalid != "missing_expiry":
        claims["exp"] = (
            now - timedelta(minutes=1) if invalid == "expired" else now + timedelta(minutes=1)
        )
    key = (
        "a-different-key-used-only-by-this-test"
        if invalid == "wrong_signature"
        else (get_settings().jwt_secret_key)
    )
    token = jwt.encode(claims, key, algorithm=ALGORITHM)

    response = api_client.get("/api/v1/users/me", headers={"Authorization": f"Bearer {token}"})

    assert response.status_code == 401


@pytest.mark.parametrize("key", [LOCAL_JWT_SECRET, EXAMPLE_JWT_SECRET, "short"])
def test_nonlocal_environment_requires_unique_jwt_key(key: str) -> None:
    with pytest.raises(ValueError, match="JWT_SECRET_KEY"):
        Settings(app_env="production", jwt_secret_key=key)


def test_client_cannot_access_another_user_via_employee_api(
    api_client: ApiClient,
    user_factory: Callable[[str, UserRole], User],
    auth_headers: Callable[[User], dict[str, str]],
) -> None:
    client_a = user_factory("a@example.com", UserRole.CLIENT)
    client_b = user_factory("b@example.com", UserRole.CLIENT)

    own_response = api_client.get("/api/v1/users/me", headers=auth_headers(client_a))
    other_response = api_client.get(
        f"/api/v1/users/{client_b.id}",
        headers=auth_headers(client_a),
    )

    assert own_response.status_code == 200
    assert own_response.json()["id"] == client_a.id
    assert other_response.status_code == 403


def test_employee_can_view_client_without_password_hash(
    api_client: ApiClient,
    user_factory: Callable[[str, UserRole], User],
    auth_headers: Callable[[User], dict[str, str]],
) -> None:
    employee = user_factory("employee@example.com", UserRole.EMPLOYEE)
    client = user_factory("client@example.com", UserRole.CLIENT)

    response = api_client.get(
        f"/api/v1/users/{client.id}",
        headers=auth_headers(employee),
    )

    assert response.status_code == 200
    assert "password_hash" not in response.json()
