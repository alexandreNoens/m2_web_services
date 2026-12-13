import json
import uuid
from base64 import urlsafe_b64decode, urlsafe_b64encode
from datetime import datetime, timedelta, timezone

import bcrypt
import jwt
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import delete, select

from app import models
from app.database import SessionLocal
from app.main import JWT_ALGORITHM, JWT_SECRET, app, rate_limit_buckets
from app.seed import seed_database


RESTAURANT_ID = "abedf6ef-f9d1-5e09-a215-9b8530374385"
USER_ID = "c0717134-f8ba-57b2-a72a-2ea5ea7b14f3"
OTHER_USER_ID = "5a719c3f-0d1f-5ca0-8434-83b3634fd2c6"
MENU_ITEM_ID = "b7138268-6bcf-5175-804d-c83bd11cf13c"
ORDER_ID = "4c637586-ea95-55b6-8910-b6254e8b2b8c"
MISSING_ORDER_ID = "00000000-0000-0000-0000-000000000000"
ORDER_SUMMARY_KEYS = {
    "id",
    "restaurantId",
    "userId",
    "status",
    "totalAmountCents",
    "currency",
    "createdAt",
}
ORDER_KEYS = ORDER_SUMMARY_KEYS | {"items", "updatedAt"}


@pytest.fixture(scope="session")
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


def parse_date(value: str) -> datetime:
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    assert parsed.tzinfo is not None
    return parsed


def all_keys(value):
    if isinstance(value, dict):
        for key, child in value.items():
            yield key
            yield from all_keys(child)
    elif isinstance(value, list):
        for child in value:
            yield from all_keys(child)


def test_login_returns_short_lived_token_without_sensitive_data(client):
    response = client.post(
        "/v1/auth/login",
        json={"email": "user1@example.test", "password": "MiamzyDemo123!"},
    )

    assert response.status_code == 200
    body = response.json()
    assert set(body) == {"accessToken", "tokenType", "expiresIn"}
    assert body["tokenType"] == "Bearer"
    assert 1 <= body["expiresIn"] <= 15 * 60
    payload = jwt.decode(body["accessToken"], JWT_SECRET, algorithms=[JWT_ALGORITHM])
    assert set(payload) == {"sub", "role", "iat", "exp"}
    assert payload["sub"] == USER_ID and payload["role"] == "client"
    assert payload["exp"] - payload["iat"] <= 15 * 60


def test_invalid_credentials_have_the_same_401_response(client):
    wrong_password = client.post(
        "/v1/auth/login",
        json={"email": "user1@example.test", "password": "incorrect"},
    )
    unknown_email = client.post(
        "/v1/auth/login",
        json={"email": "unknown@example.test", "password": "incorrect"},
    )

    assert wrong_password.status_code == unknown_email.status_code == 401
    assert wrong_password.json() == unknown_email.json()


def test_login_is_locked_after_five_failures_without_logging_password(client, caplog):
    email = "user2@example.test"
    with SessionLocal() as db:
        user = db.scalar(select(models.User).where(models.User.email == email))
        user.failed_login_attempts = 0
        user.login_locked_until = None
        db.commit()

    try:
        with caplog.at_level("WARNING"):
            failures = [
                client.post(
                    "/v1/auth/login", json={"email": email, "password": "wrong-password"}
                )
                for _ in range(5)
            ]
            locked = client.post(
                "/v1/auth/login",
                json={"email": email, "password": "MiamzyDemo123!"},
            )

        assert [response.status_code for response in failures] == [401] * 5
        assert locked.status_code == 429
        assert locked.headers["Retry-After"].isdigit()
        assert int(locked.headers["Retry-After"]) > 0
        assert locked.headers["content-type"] == "application/problem+json"
        assert locked.json()["status"] == 429
        assert "wrong-password" not in caplog.text
        assert f"email={email}" in caplog.text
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


def test_tp1_routes_require_a_valid_non_expired_token(client):
    authorization = client.headers["Authorization"]
    client.headers.pop("Authorization")
    missing = client.get("/v1/orders")
    assert missing.status_code == 401
    client.headers["Authorization"] = authorization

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
    expired = client.get("/v1/orders", headers={"Authorization": f"Bearer {expired_token}"})
    assert expired.status_code == 401


def test_tampered_unsigned_and_other_key_jwts_are_rejected(client):
    valid_token = client.post(
        "/v1/auth/login",
        json={"email": "user1@example.test", "password": "MiamzyDemo123!"},
    ).json()["accessToken"]
    header, encoded_payload, signature = valid_token.split(".")
    padding = "=" * (-len(encoded_payload) % 4)
    payload = json.loads(urlsafe_b64decode(encoded_payload + padding))
    payload["role"] = "admin"
    altered_payload = urlsafe_b64encode(
        json.dumps(payload, separators=(",", ":")).encode()
    ).decode().rstrip("=")
    role_tampered_token = f"{header}.{altered_payload}.{signature}"

    unsigned_header = urlsafe_b64encode(b'{"alg":"none","typ":"JWT"}').decode().rstrip("=")
    unsigned_token = f"{unsigned_header}.{altered_payload}."
    other_key_token = jwt.encode(payload, "not-the-api-signing-key", algorithm=JWT_ALGORITHM)

    for token in (role_tampered_token, unsigned_token, other_key_token):
        response = client.get("/v1/orders", headers={"Authorization": f"Bearer {token}"})
        assert response.status_code == 401
        assert response.headers["content-type"] == "application/problem+json"
        assert response.json()["title"] == "Non authentifie"


def test_restaurant_search_is_parameterized_and_resists_sql_injection(client):
    pizzerias = client.get("/v1/restaurants", params={"q": "piz"})
    injection = client.get("/v1/restaurants", params={"q": "' OR '1'='1"})

    assert pizzerias.status_code == injection.status_code == 200
    assert len(pizzerias.json()) == 4
    assert all("piz" in restaurant["name"].lower() for restaurant in pizzerias.json())
    assert injection.json() == []


def test_partner_token_is_read_only_scoped_and_revocable(client):
    restaurant_id = uuid.UUID(RESTAURANT_ID)
    other_restaurant_id = uuid.uuid5(uuid.UUID("ca42e9e2-43bb-4ab5-b91f-94a06fc445df"), "restaurant-2")
    with SessionLocal() as db:
        order_count = db.query(models.Order).count()
        payment_count = db.query(models.Payment).count()
    admin_token = client.post(
        "/v1/auth/login",
        json={"email": "user4@example.test", "password": "MiamzyDemo123!"},
    ).json()["accessToken"]
    issued = client.post(
        "/v1/admin/partner-accesses",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={"name": "Statistiques restaurant 1", "restaurantId": str(restaurant_id)},
    )
    assert issued.status_code == 201
    partner = issued.json()
    assert set(partner) == {"partnerAccessId", "restaurantId", "accessToken", "tokenType", "expiresIn"}
    partner_headers = {"Authorization": f"Bearer {partner['accessToken']}"}

    readable = client.get(
        f"/v1/partner/restaurants/{restaurant_id}/orders?limit=2", headers=partner_headers
    )
    other_restaurant = client.get(
        f"/v1/partner/restaurants/{other_restaurant_id}/orders", headers=partner_headers
    )
    create = client.post(
        f"/v1/restaurants/{restaurant_id}/orders",
        headers=partner_headers,
        json={"userId": USER_ID, "items": [{"menuItemId": MENU_ITEM_ID, "quantity": 1}]},
    )
    pay = client.post(
        f"/v1/orders/{ORDER_ID}/payments",
        headers=partner_headers | {"Idempotency-Key": f"partner-{uuid.uuid4()}"},
        json={"method": "card", "cardToken": "tok_partner"},
    )

    assert readable.status_code == 200
    assert readable.json()["data"] and all(
        order["restaurantId"] == str(restaurant_id) for order in readable.json()["data"]
    )
    assert other_restaurant.status_code == create.status_code == pay.status_code == 403
    with SessionLocal() as db:
        assert db.query(models.Order).count() == order_count
        assert db.query(models.Payment).count() == payment_count
    revoked = client.delete(
        f"/v1/admin/partner-accesses/{partner['partnerAccessId']}",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert revoked.status_code == 204
    assert client.get(
        f"/v1/partner/restaurants/{restaurant_id}/orders", headers=partner_headers
    ).status_code == 403


def test_order_list_is_bounded_and_rejects_oversized_limit(client):
    response = client.get("/v1/orders", params={"limit": 100})

    assert response.status_code == 200
    assert response.headers["content-type"] == "application/json"
    body = response.json()
    assert set(body) == {"data", "nextCursor"}
    assert 1 <= len(body["data"]) <= 100
    assert all(set(order) == ORDER_SUMMARY_KEYS for order in body["data"])
    assert all(order["userId"] == USER_ID for order in body["data"])
    assert all(uuid.UUID(order["id"]) and order["currency"] == "EUR" for order in body["data"])

    for requested_limit in (101, 100_000):
        oversized = client.get("/v1/orders", params={"limit": requested_limit})
        problem = oversized.json()
        assert oversized.status_code == 422
        assert oversized.headers["content-type"] == "application/problem+json"
        assert set(problem) == {"type", "title", "status", "detail", "instance"}
        assert problem["type"] == "https://miamzy.dev/errors/validation"
        assert problem["status"] == 422
        assert problem["instance"] == "/v1/orders"
        assert "limit" in problem["detail"] and "100" in problem["detail"]
        assert "data" not in problem


def test_cursor_returns_a_distinct_ordered_next_page(client):
    first = client.get("/v1/orders", params={"limit": 20})
    first_body = first.json()
    second = client.get(
        "/v1/orders",
        params={"limit": 20, "cursor": first_body["nextCursor"]},
    )
    second_body = second.json()

    assert first.status_code == second.status_code == 200
    assert set(first_body) == set(second_body) == {"data", "nextCursor"}
    assert len(first_body["data"]) == len(second_body["data"]) == 20
    first_ids = {order["id"] for order in first_body["data"]}
    second_ids = {order["id"] for order in second_body["data"]}
    assert first_ids.isdisjoint(second_ids)
    orders = first_body["data"] + second_body["data"]
    ordering = [
        (parse_date(order["createdAt"]), uuid.UUID(order["id"]))
        for order in orders
    ]
    assert ordering == sorted(ordering, reverse=True)
    assert first_body["data"][0]["id"] == ORDER_ID


def test_replayed_payment_has_one_database_effect(client):
    idempotency_key = "step-8-double-payment"
    headers = {"Idempotency-Key": idempotency_key}
    payload = {"method": "card", "cardToken": "tok_step_8"}
    with SessionLocal() as db:
        seeded_order = db.get(models.Order, uuid.UUID(ORDER_ID))
        original_status = seeded_order.status
        original_updated_at = seeded_order.updated_at

    try:
        responses = [
            client.post(f"/v1/orders/{ORDER_ID}/payments", headers=headers, json=payload)
            for _ in range(3)
        ]
        bodies = [response.json() for response in responses]

        assert all(response.status_code == 201 for response in responses)
        assert bodies[0] == bodies[1] == bodies[2]
        assert set(bodies[0]) == {
            "id",
            "orderId",
            "amountCents",
            "currency",
            "method",
            "status",
            "paidAt",
        }
        assert uuid.UUID(bodies[0]["id"])
        assert parse_date(bodies[0]["paidAt"])
        assert bodies[0] | {"id": None, "paidAt": None} == {
            "id": None,
            "orderId": ORDER_ID,
            "amountCents": 3195,
            "currency": "EUR",
            "method": "card",
            "status": "succeeded",
            "paidAt": None,
        }

        with SessionLocal() as db:
            payments = list(
                db.scalars(
                    select(models.Payment).where(
                        models.Payment.idempotency_key == idempotency_key
                    )
                )
            )
            order = db.get(models.Order, uuid.UUID(ORDER_ID))
            assert len(payments) == 1
            assert str(payments[0].id) == bodies[0]["id"]
            assert payments[0].amount_cents == 3195
            assert order.status == "paid"
    finally:
        with SessionLocal() as db:
            db.execute(
                delete(models.Payment).where(
                    models.Payment.idempotency_key == idempotency_key
                )
            )
            order = db.get(models.Order, uuid.UUID(ORDER_ID))
            order.status = original_status
            order.updated_at = original_updated_at
            db.commit()


def test_public_profile_and_order_do_not_leak_user_secrets(client):
    with SessionLocal() as db:
        user = db.get(models.User, uuid.UUID(USER_ID))
        assert user.password_hash.startswith("$2")
        assert bcrypt.checkpw(b"MiamzyDemo123!", user.password_hash.encode())
        secrets = {user.email, user.phone, user.password_hash}

    profile_response = client.get(f"/v1/users/{USER_ID}/profile")
    order_response = client.get(f"/v1/orders/{ORDER_ID}")
    profile = profile_response.json()
    order = order_response.json()

    assert profile_response.status_code == order_response.status_code == 200
    assert set(profile) == {"id", "firstName", "lastName", "createdAt"}
    assert profile["id"] == USER_ID
    assert profile["firstName"] == "Prenom1"
    assert profile["lastName"] == "Utilisateur1"
    assert parse_date(profile["createdAt"])
    assert order["userId"] == USER_ID and "user" not in order
    forbidden_keys = {"email", "phone", "password", "passwordHash", "password_hash", "user"}
    assert forbidden_keys.isdisjoint(all_keys(profile))
    assert forbidden_keys.isdisjoint(all_keys(order))
    serialized_responses = json.dumps([profile, order])
    assert all(secret not in serialized_responses for secret in secrets)


def test_client_cannot_access_or_pay_another_clients_resources(client):
    with SessionLocal() as db:
        other_order = db.scalar(
            select(models.Order).where(models.Order.user_id == uuid.UUID(OTHER_USER_ID))
        )
        original_status = other_order.status

    other_order_response = client.get(f"/v1/orders/{other_order.id}")
    other_profile_response = client.get(f"/v1/users/{OTHER_USER_ID}/profile")
    payment_response = client.post(
        f"/v1/orders/{other_order.id}/payments",
        headers={"Idempotency-Key": f"forbidden-payment-{uuid.uuid4()}"},
        json={"method": "card", "cardToken": "tok_forbidden"},
    )

    assert other_order_response.status_code == 404
    assert other_profile_response.status_code == 404
    assert payment_response.status_code == 404
    with SessionLocal() as db:
        assert db.get(models.Order, other_order.id).status == original_status


def test_role_restricted_admin_and_delivery_routes(client):
    admin_token = client.post(
        "/v1/auth/login",
        json={"email": "user4@example.test", "password": "MiamzyDemo123!"},
    ).json()["accessToken"]
    courier_token = client.post(
        "/v1/auth/login",
        json={"email": "user3@example.test", "password": "MiamzyDemo123!"},
    ).json()["accessToken"]

    authorization = client.headers.pop("Authorization")
    try:
        anonymous = client.get("/v1/admin/orders")
    finally:
        client.headers["Authorization"] = authorization
    client_admin = client.get(
        "/v1/admin/orders", headers={"Authorization": f"Bearer {admin_token}"}
    )
    client_forbidden = client.get("/v1/admin/orders")

    assert anonymous.status_code == 401
    assert client_forbidden.status_code == 403
    assert client_admin.status_code == 200
    assert len({order["userId"] for order in client_admin.json()["data"]}) > 1

    courier_id = uuid.UUID("121e1ef3-e5b8-5ba5-aa4b-3caabad96ea3")
    with SessionLocal() as db:
        order = db.scalar(
            select(models.Order).where(
                models.Order.courier_id == courier_id, models.Order.status == "paid"
            )
        )
        original_status = order.status
        original_updated_at = order.updated_at

    try:
        client_delivery = client.patch(f"/v1/orders/{order.id}/delivery")
        courier_delivery = client.patch(
            f"/v1/orders/{order.id}/delivery",
            headers={"Authorization": f"Bearer {courier_token}"},
        )

        assert client_delivery.status_code == 403
        assert courier_delivery.status_code == 200
        assert courier_delivery.json()["status"] == "delivered"
        with SessionLocal() as db:
            assert db.get(models.Order, order.id).status == "delivered"
    finally:
        with SessionLocal() as db:
            order = db.get(models.Order, order.id)
            order.status = original_status
            order.updated_at = original_updated_at
            db.commit()


def test_order_creation_uses_the_verified_jwt_identity(client):
    payload = {
        "userId": OTHER_USER_ID,
        "items": [{"menuItemId": MENU_ITEM_ID, "quantity": 1}],
    }
    created_order_id = None
    try:
        response = client.post(f"/v1/restaurants/{RESTAURANT_ID}/orders", json=payload)
        assert response.status_code == 201
        created_order_id = uuid.UUID(response.json()["id"])
        assert response.json()["userId"] == USER_ID
        with SessionLocal() as db:
            assert db.get(models.Order, created_order_id).user_id == uuid.UUID(USER_ID)
    finally:
        if created_order_id is not None:
            with SessionLocal() as db:
                db.execute(delete(models.OrderItem).where(models.OrderItem.order_id == created_order_id))
                db.execute(delete(models.Order).where(models.Order.id == created_order_id))
                db.commit()


def test_order_writes_reject_invalid_fields_and_ignore_client_price(client):
    baseline_ids = set()
    with SessionLocal() as db:
        baseline_ids = set(db.scalars(select(models.Order.id)))

    try:
        negative_quantity = client.post(
            f"/v1/restaurants/{RESTAURANT_ID}/orders",
            json={"userId": USER_ID, "items": [{"menuItemId": MENU_ITEM_ID, "quantity": -1}]},
        )
        invalid_status = client.post(
            f"/v1/restaurants/{RESTAURANT_ID}/orders",
            json={
                "userId": USER_ID,
                "status": "delivered",
                "items": [{"menuItemId": MENU_ITEM_ID, "quantity": 1}],
            },
        )
        client_price = client.post(
            f"/v1/restaurants/{RESTAURANT_ID}/orders",
            json={
                "userId": USER_ID,
                "items": [
                    {"menuItemId": MENU_ITEM_ID, "quantity": 2, "unitPriceCents": 1}
                ],
            },
        )

        assert negative_quantity.status_code == invalid_status.status_code == 422
        assert client_price.status_code == 201
        assert client_price.json()["status"] == "pending_payment"
        assert client_price.json()["totalAmountCents"] == 1780
        assert client_price.json()["items"][0]["unitPriceCents"] == 890
        with SessionLocal() as db:
            assert set(db.scalars(select(models.Order.id))) == baseline_ids | {
                uuid.UUID(client_price.json()["id"])
            }
    finally:
        with SessionLocal() as db:
            created_ids = set(db.scalars(select(models.Order.id))) - baseline_ids
            if created_ids:
                db.execute(delete(models.OrderItem).where(models.OrderItem.order_id.in_(created_ids)))
                db.execute(delete(models.Order).where(models.Order.id.in_(created_ids)))
                db.commit()


def test_registration_forces_client_role_and_never_exposes_password(client):
    email = f"registration-{uuid.uuid4()}@example.test"
    payload = {
        "firstName": "Nouveau",
        "lastName": "Client",
        "email": email,
        "phone": "0612345678",
        "password": "UnMotDePasseSolide123!",
        "role": "admin",
    }
    user_id = None
    try:
        response = client.post("/v1/auth/register", json=payload)
        body = response.json()

        assert response.status_code == 201
        assert set(body) == {"id", "firstName", "lastName", "email", "phone", "role", "createdAt"}
        assert body["role"] == "client"
        assert "password" not in body and "passwordHash" not in body
        user_id = uuid.UUID(body["id"])

        with SessionLocal() as db:
            user = db.get(models.User, user_id)
            assert user.role == "client"
            assert user.password_hash != payload["password"]
            assert bcrypt.checkpw(payload["password"].encode(), user.password_hash.encode())
            assert [
                db.scalar(select(models.User.role).where(models.User.email == f"user{index}@example.test"))
                for index in range(1, 5)
            ] == ["client", "client", "courier", "admin"]
    finally:
        if user_id is not None:
            with SessionLocal() as db:
                db.execute(delete(models.User).where(models.User.id == user_id))
                db.commit()


def test_missing_order_returns_the_exact_problem_document(client):
    response = client.get(f"/v1/orders/{MISSING_ORDER_ID}")

    assert response.status_code == 404
    assert response.headers["content-type"] == "application/problem+json"
    assert response.json() == {
        "type": "about:blank",
        "title": "Commande introuvable",
        "status": 404,
        "detail": "Aucune commande ne correspond a cet identifiant.",
        "instance": f"/v1/orders/{MISSING_ORDER_ID}",
    }
    with SessionLocal() as db:
        assert db.get(models.Order, uuid.UUID(MISSING_ORDER_ID)) is None


def test_promotion_changes_only_the_total_and_preserves_v1_shape(client):
    payload = {
        "userId": USER_ID,
        "items": [{"menuItemId": MENU_ITEM_ID, "quantity": 2}],
    }
    with SessionLocal() as db:
        baseline_ids = set(db.scalars(select(models.Order.id)))

    try:
        without_promo = client.post(f"/v1/restaurants/{RESTAURANT_ID}/orders", json=payload)
        with_promo = client.post(
            f"/v1/restaurants/{RESTAURANT_ID}/orders",
            json=payload | {"promoCode": "BIENVENUE10"},
        )
        bodies = [without_promo.json(), with_promo.json()]
        response_ids = [uuid.UUID(body["id"]) for body in bodies]

        assert without_promo.status_code == with_promo.status_code == 201
        assert all(set(body) == ORDER_KEYS for body in bodies)
        assert response_ids[0] != response_ids[1]
        assert [body["totalAmountCents"] for body in bodies] == [1780, 1602]
        assert bodies[0]["totalAmountCents"] - bodies[1]["totalAmountCents"] == 178
        for body in bodies:
            assert body["restaurantId"] == RESTAURANT_ID
            assert body["userId"] == USER_ID
            assert body["status"] == "pending_payment"
            assert body["currency"] == "EUR"
            assert body["createdAt"] == body["updatedAt"]
            assert body["items"] == [
                {
                    "menuItemId": MENU_ITEM_ID,
                    "name": "Burger classique",
                    "quantity": 2,
                    "unitPriceCents": 890,
                }
            ]
            assert "promoCode" not in body

        with SessionLocal() as db:
            totals = list(
                db.scalars(
                    select(models.Order.total_amount_cents)
                    .where(models.Order.id.in_(response_ids))
                    .order_by(models.Order.total_amount_cents.desc())
                )
            )
            assert totals == [1780, 1602]
    finally:
        with SessionLocal() as db:
            created_ids = set(db.scalars(select(models.Order.id))) - baseline_ids
            if created_ids:
                db.execute(delete(models.OrderItem).where(models.OrderItem.order_id.in_(created_ids)))
                db.execute(delete(models.Order).where(models.Order.id.in_(created_ids)))
                db.commit()
