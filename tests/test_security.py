import json
import uuid
from base64 import urlsafe_b64decode, urlsafe_b64encode
from datetime import datetime, timedelta, timezone

import jwt
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select

from app import models
from app.database import SessionLocal
from app.main import JWT_ALGORITHM, JWT_SECRET, app, rate_limit_buckets
from app.seed import seed_database


RESTAURANT_ID = "abedf6ef-f9d1-5e09-a215-9b8530374385"
USER_ID = "c0717134-f8ba-57b2-a72a-2ea5ea7b14f3"
OTHER_USER_ID = "5a719c3f-0d1f-5ca0-8434-83b3634fd2c6"


@pytest.fixture(scope="module")
def client():
    seed_database()
    rate_limit_buckets.clear()
    with TestClient(app) as test_client:
        login = test_client.post(
            "/v1/auth/login",
            json={"email": "user1@example.test", "password": "MiamzyDemo123!"},
        )
        assert login.status_code == 200
        test_client.headers.update({"Authorization": f"Bearer {login.json()['accessToken']}"})
        yield test_client


def database_counts():
    with SessionLocal() as db:
        return (
            db.scalar(select(func.count()).select_from(models.Order)),
            db.scalar(select(func.count()).select_from(models.Payment)),
            db.scalar(select(func.count()).select_from(models.Restaurant)),
        )


def test_jwt_attacks_are_refused_without_database_effect(client):
    valid_token = client.post(
        "/v1/auth/login",
        json={"email": "user1@example.test", "password": "MiamzyDemo123!"},
    ).json()["accessToken"]
    header, encoded_payload, signature = valid_token.split(".")
    payload = json.loads(urlsafe_b64decode(encoded_payload + "=" * (-len(encoded_payload) % 4)))
    payload["role"] = "admin"
    modified_payload = urlsafe_b64encode(
        json.dumps(payload, separators=(",", ":")).encode()
    ).decode().rstrip("=")
    expired_token = jwt.encode(
        {
            "sub": USER_ID,
            "role": "client",
            "iat": datetime.now(timezone.utc) - timedelta(minutes=16),
            "exp": datetime.now(timezone.utc) - timedelta(minutes=1),
        },
        JWT_SECRET,
        algorithm=JWT_ALGORITHM,
    )
    before = database_counts()

    authorization = client.headers.pop("Authorization")
    try:
        missing = client.get("/v1/orders")
    finally:
        client.headers["Authorization"] = authorization

    responses = [
        missing,
        client.get("/v1/orders", headers={"Authorization": f"Bearer {expired_token}"}),
        client.get(
            "/v1/orders",
            headers={"Authorization": f"Bearer {header}.{modified_payload}.{signature}"},
        ),
    ]

    assert [response.status_code for response in responses] == [401, 401, 401]
    assert database_counts() == before


def test_other_clients_order_cannot_be_paid(client):
    with SessionLocal() as db:
        other_order = db.scalar(
            select(models.Order).where(models.Order.user_id == uuid.UUID(OTHER_USER_ID))
        )
        original_status = other_order.status
    before = database_counts()

    response = client.post(
        f"/v1/orders/{other_order.id}/payments",
        headers={"Idempotency-Key": f"security-foreign-{uuid.uuid4()}"},
        json={"method": "card", "cardToken": "tok_attack"},
    )

    assert response.status_code == 404
    assert database_counts() == before
    with SessionLocal() as db:
        assert db.get(models.Order, other_order.id).status == original_status


def test_client_cannot_access_admin_orders(client):
    before = database_counts()

    response = client.get("/v1/admin/orders")

    assert response.status_code == 403
    assert database_counts() == before


def test_brute_force_locks_even_the_correct_password(client):
    email = "user2@example.test"
    with SessionLocal() as db:
        user = db.scalar(select(models.User).where(models.User.email == email))
        user.failed_login_attempts = 0
        user.login_locked_until = None
        db.commit()

    try:
        failures = [
            client.post("/v1/auth/login", json={"email": email, "password": "incorrect"})
            for _ in range(5)
        ]
        blocked = client.post(
            "/v1/auth/login", json={"email": email, "password": "MiamzyDemo123!"}
        )

        assert [response.status_code for response in failures] == [401] * 5
        assert blocked.status_code == 429
        assert blocked.headers["Retry-After"].isdigit()
        with SessionLocal() as db:
            user = db.scalar(select(models.User).where(models.User.email == email))
            assert user.failed_login_attempts == 5
            assert user.login_locked_until is not None
    finally:
        with SessionLocal() as db:
            user = db.scalar(select(models.User).where(models.User.email == email))
            user.failed_login_attempts = 0
            user.login_locked_until = None
            db.commit()


def test_sql_injection_search_returns_no_extra_restaurants(client):
    before = database_counts()

    response = client.get("/v1/restaurants", params={"q": "' OR '1'='1"})

    assert response.status_code == 200
    assert response.json() == []
    assert database_counts() == before


def test_registration_cannot_elevate_role(client):
    email = f"security-role-{uuid.uuid4()}@example.test"
    try:
        response = client.post(
            "/v1/auth/register",
            json={
                "firstName": "Attaquant",
                "lastName": "Role",
                "email": email,
                "phone": "0612345678",
                "password": "MotDePasseSolide123!",
                "role": "admin",
            },
        )

        assert response.status_code == 201
        assert response.json()["role"] == "client"
        with SessionLocal() as db:
            user = db.scalar(select(models.User).where(models.User.email == email))
            assert user.role == "client"
            assert db.scalar(select(func.count()).select_from(models.User).where(models.User.role == "admin")) == 1
    finally:
        with SessionLocal() as db:
            user = db.scalar(select(models.User).where(models.User.email == email))
            if user is not None:
                db.delete(user)
                db.commit()


def test_client_consent_limits_partner_token_and_revocation(client):
    admin_token = client.post(
        "/v1/auth/login",
        json={"email": "user4@example.test", "password": "MiamzyDemo123!"},
    ).json()["accessToken"]
    created_access = client.post(
        "/v1/admin/partner-accesses",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={"name": "Statistiques Miamzy", "restaurantId": RESTAURANT_ID},
    )
    assert created_access.status_code == 201
    access_id = created_access.json()["partnerAccessId"]

    screen = client.get(f"/v1/consents/partner-accesses/{access_id}")
    assert screen.status_code == 200
    assert "Cette application souhaite lire vos commandes" in screen.text
    assert "Refuser" in screen.text and "Autoriser" in screen.text

    authorized = client.post(f"/v1/consents/partner-accesses/{access_id}/authorize")
    assert authorized.status_code == 201
    partner_headers = {"Authorization": f"Bearer {authorized.json()['accessToken']}"}

    allowed = client.get(f"/v1/partner/users/{USER_ID}/orders", headers=partner_headers)
    other_user = client.get(
        f"/v1/partner/users/{OTHER_USER_ID}/orders", headers=partner_headers
    )
    assert allowed.status_code == 200
    assert all(order["userId"] == USER_ID for order in allowed.json()["data"])
    assert other_user.status_code == 403

    revoked = client.delete(f"/v1/consents/partner-accesses/{access_id}")
    refused_after_revocation = client.get(
        f"/v1/partner/users/{USER_ID}/orders", headers=partner_headers
    )
    assert revoked.status_code == 204
    assert refused_after_revocation.status_code == 403
