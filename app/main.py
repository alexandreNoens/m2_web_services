import base64
import hashlib
import json
import logging
import math
import os
import threading
import time
import uuid
from collections import deque
from datetime import datetime, timedelta, timezone
from html import escape

import bcrypt
import jwt
from fastapi import Depends, FastAPI, Header, Query, Request, Response
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.responses import HTMLResponse
from sqlalchemy import select, tuple_
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload
from starlette.exceptions import HTTPException as StarletteHTTPException

from app import models, schemas
from app.database import Base, engine, ensure_schema, get_db


app = FastAPI(title="Miamzy API", version="1.0.0")
logger = logging.getLogger(__name__)
DEFAULT_ORDER_PAGE_SIZE = 20
MAX_ORDER_PAGE_SIZE = 100
RATE_LIMIT_REQUESTS = 100
RATE_LIMIT_WINDOW_SECONDS = 60
COURIER_LOCATION_RATE_LIMIT_REQUESTS = 30
COURIER_LOCATION_RATE_LIMIT_WINDOW_SECONDS = 60
JWT_ALGORITHM = "HS256"
JWT_SECRET = os.getenv("JWT_SECRET")
if not JWT_SECRET or len(JWT_SECRET) < 32:
    raise RuntimeError("JWT_SECRET doit contenir au moins 32 caracteres.")
JWT_EXPIRATION_SECONDS = 15 * 60
LOGIN_MAX_FAILURES = 5
LOGIN_LOCK_SECONDS = 15 * 60
rate_limit_buckets: dict[str, deque[float]] = {}
rate_limit_lock = threading.Lock()
courier_location_rate_limit_buckets: dict[uuid.UUID, deque[float]] = {}
courier_location_rate_limit_lock = threading.Lock()
bearer_scheme = HTTPBearer(auto_error=False)


class ApiProblem(Exception):
    def __init__(
        self,
        status: int,
        title: str,
        detail: str,
        problem_type: str | None = None,
        headers: dict[str, str] | None = None,
    ):
        self.status = status
        self.title = title
        self.detail = detail
        self.problem_type = problem_type
        self.headers = headers or {}


def problem_response(
    request: Request,
    status: int,
    title: str,
    detail: str,
    problem_type: str | None = None,
    headers: dict[str, str] | None = None,
):
    body = schemas.Problem(
        type=problem_type or "about:blank",
        title=title,
        status=status,
        detail=detail,
        instance=request.url.path,
    )
    return JSONResponse(
        status_code=status,
        content=body.model_dump(mode="json", by_alias=True),
        media_type="application/problem+json",
        headers=headers,
    )


@app.middleware("http")
async def rate_limit(request: Request, call_next):
    if not request.url.path.startswith("/v1/"):
        return await call_next(request)

    client_ip = request.client.host if request.client else "unknown"
    now = time.monotonic()
    window_start = now - RATE_LIMIT_WINDOW_SECONDS

    with rate_limit_lock:
        bucket = rate_limit_buckets.setdefault(client_ip, deque())
        while bucket and bucket[0] <= window_start:
            bucket.popleft()

        if len(bucket) >= RATE_LIMIT_REQUESTS:
            retry_after = max(1, math.ceil(bucket[0] + RATE_LIMIT_WINDOW_SECONDS - now))
            response = problem_response(
                request,
                429,
                "Trop de requetes",
                f"Limite de {RATE_LIMIT_REQUESTS} requetes par {RATE_LIMIT_WINDOW_SECONDS} secondes depassee. Reessayez dans {retry_after} secondes.",
            )
            response.headers["Retry-After"] = str(retry_after)
            response.headers["X-RateLimit-Limit"] = str(RATE_LIMIT_REQUESTS)
            response.headers["X-RateLimit-Remaining"] = "0"
            return response

        bucket.append(now)
        remaining = RATE_LIMIT_REQUESTS - len(bucket)

    response = await call_next(request)
    response.headers.setdefault("X-RateLimit-Limit", str(RATE_LIMIT_REQUESTS))
    response.headers.setdefault("X-RateLimit-Remaining", str(remaining))
    return response


@app.exception_handler(ApiProblem)
async def api_problem_handler(request: Request, exc: ApiProblem):
    return problem_response(
        request, exc.status, exc.title, exc.detail, exc.problem_type, exc.headers
    )


@app.exception_handler(RequestValidationError)
async def validation_error_handler(request: Request, exc: RequestValidationError):
    errors = []
    for error in exc.errors():
        location = ".".join(str(part) for part in error["loc"] if part != "body")
        errors.append(f"{location}: {error['msg']}")
    return problem_response(
        request,
        422,
        "Donnees invalides",
        "; ".join(errors),
        "https://miamzy.dev/errors/validation",
    )


@app.exception_handler(StarletteHTTPException)
async def http_error_handler(request: Request, exc: StarletteHTTPException):
    return problem_response(request, exc.status_code, "Erreur HTTP", str(exc.detail))


@app.exception_handler(Exception)
async def internal_error_handler(request: Request, exc: Exception):
    logger.exception("Unhandled API error", exc_info=exc)
    return problem_response(
        request,
        500,
        "Erreur interne",
        "Une erreur interne est survenue.",
        "https://miamzy.dev/errors/internal",
    )


@app.on_event("startup")
def create_tables():
    Base.metadata.create_all(engine)
    ensure_schema()
    models.order_pagination_index.create(engine, checkfirst=True)


def encode_cursor(order: models.Order) -> str:
    payload = json.dumps(
        {"createdAt": order.created_at.isoformat(), "id": str(order.id)},
        separators=(",", ":"),
    ).encode()
    return base64.urlsafe_b64encode(payload).decode().rstrip("=")


def decode_cursor(cursor: str) -> tuple[datetime, uuid.UUID]:
    try:
        padded = cursor + "=" * (-len(cursor) % 4)
        data = json.loads(base64.urlsafe_b64decode(padded).decode())
        return datetime.fromisoformat(data["createdAt"]), uuid.UUID(data["id"])
    except (ValueError, KeyError, TypeError, json.JSONDecodeError):
        raise ApiProblem(422, "Curseur invalide", "Le curseur de pagination est invalide.")


def check_courier_location_rate_limit(courier_id: uuid.UUID) -> int:
    now = time.monotonic()
    window_start = now - COURIER_LOCATION_RATE_LIMIT_WINDOW_SECONDS

    with courier_location_rate_limit_lock:
        bucket = courier_location_rate_limit_buckets.setdefault(courier_id, deque())
        while bucket and bucket[0] <= window_start:
            bucket.popleft()

        if len(bucket) >= COURIER_LOCATION_RATE_LIMIT_REQUESTS:
            retry_after = max(
                1,
                math.ceil(
                    bucket[0] + COURIER_LOCATION_RATE_LIMIT_WINDOW_SECONDS - now
                ),
            )
            raise ApiProblem(
                429,
                "Trop de positions",
                f"Limite de {COURIER_LOCATION_RATE_LIMIT_REQUESTS} positions par livreur et par minute depassee. Reessayez dans {retry_after} secondes.",
                headers={
                    "Retry-After": str(retry_after),
                    "X-RateLimit-Limit": str(COURIER_LOCATION_RATE_LIMIT_REQUESTS),
                    "X-RateLimit-Remaining": "0",
                },
            )

        bucket.append(now)
        return COURIER_LOCATION_RATE_LIMIT_REQUESTS - len(bucket)


def unauthenticated() -> ApiProblem:
    return ApiProblem(401, "Non authentifie", "Authentification requise.")


def require_authenticated_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> dict:
    if credentials is None:
        raise unauthenticated()
    try:
        return jwt.decode(
            credentials.credentials,
            JWT_SECRET,
            algorithms=[JWT_ALGORITHM],
            options={
                "require": ["sub", "role", "iat", "exp"],
                "verify_signature": True,
                "verify_exp": True,
            },
        )
    except jwt.PyJWTError:
        raise unauthenticated()


def current_user_id(current_user: dict) -> uuid.UUID:
    try:
        return uuid.UUID(current_user["sub"])
    except (KeyError, ValueError):
        raise unauthenticated()


def require_roles(*allowed_roles: str):
    def check_role(
        current_user: dict = Depends(require_authenticated_user),
    ) -> dict:
        if current_user.get("role") not in allowed_roles:
            raise ApiProblem(403, "Acces interdit", "Cette action n'est pas autorisee pour ce role.")
        return current_user

    return check_role


def require_partner_access(
    current_user: dict = Depends(require_authenticated_user),
    db: Session = Depends(get_db),
) -> models.PartnerAccess:
    if current_user.get("role") != "partner" or current_user.get("scope") != "orders:read":
        raise ApiProblem(403, "Acces interdit", "Ce jeton ne donne pas acces aux commandes partenaire.")
    try:
        access_id = uuid.UUID(current_user["jti"])
        restaurant_id = uuid.UUID(current_user["restaurantId"])
    except (KeyError, ValueError):
        raise ApiProblem(403, "Acces interdit", "Ce jeton partenaire est invalide.")
    access = db.get(models.PartnerAccess, access_id)
    if access is None or access.revoked_at is not None or access.restaurant_id != restaurant_id:
        raise ApiProblem(403, "Acces interdit", "Ce jeton partenaire est revoque ou invalide.")
    return access


def active_partner_access(access_id: uuid.UUID, db: Session) -> models.PartnerAccess:
    access = db.get(models.PartnerAccess, access_id)
    if access is None or access.revoked_at is not None:
        raise ApiProblem(404, "Partenaire introuvable", "Cet acces partenaire n'est plus disponible.")
    return access


def require_partner_consent(
    current_user: dict = Depends(require_authenticated_user),
    db: Session = Depends(get_db),
) -> models.PartnerConsent:
    if current_user.get("role") != "partner" or current_user.get("scope") != "user-orders:read":
        raise ApiProblem(403, "Acces interdit", "Ce jeton ne donne pas acces aux commandes d'un client.")
    try:
        consent_id = uuid.UUID(current_user["jti"])
        user_id = uuid.UUID(current_user["userId"])
    except (KeyError, ValueError):
        raise ApiProblem(403, "Acces interdit", "Ce jeton partenaire est invalide.")
    consent = db.get(models.PartnerConsent, consent_id)
    if consent is None or consent.revoked_at is not None or consent.user_id != user_id:
        raise ApiProblem(403, "Acces interdit", "Le consentement est revoque ou invalide.")
    active_partner_access(consent.partner_access_id, db)
    return consent


@app.post(
    "/v1/auth/register",
    response_model=schemas.RegisteredUser,
    response_model_by_alias=True,
    status_code=201,
)
def register(request: schemas.RegisterRequest, db: Session = Depends(get_db)):
    email = request.email.strip().lower()
    if db.scalar(select(models.User.id).where(models.User.email == email)) is not None:
        raise ApiProblem(409, "E-mail deja utilise", "Un compte utilise deja cette adresse e-mail.")

    user = models.User(
        id=uuid.uuid4(),
        first_name=request.first_name.strip(),
        last_name=request.last_name.strip(),
        email=email,
        phone=request.phone.strip(),
        password_hash=bcrypt.hashpw(request.password.encode(), bcrypt.gensalt()).decode(),
        role="client",
        created_at=datetime.now(timezone.utc),
    )
    db.add(user)
    db.commit()
    return user


@app.post("/v1/auth/login", response_model=schemas.AccessToken, response_model_by_alias=True)
def login(request: schemas.LoginRequest, db: Session = Depends(get_db)):
    email = request.email.strip().lower()
    user = db.scalar(
        select(models.User).where(models.User.email == email).with_for_update()
    )
    now = datetime.now(timezone.utc)
    if user is not None and user.login_locked_until is not None:
        if user.login_locked_until > now:
            retry_after = max(1, math.ceil((user.login_locked_until - now).total_seconds()))
            logger.warning("Blocked login attempt for account email=%s", email)
            raise ApiProblem(
                429,
                "Compte temporairement bloque",
                f"Trop de tentatives de connexion. Reessayez dans {retry_after} secondes.",
                headers={"Retry-After": str(retry_after)},
            )
        user.failed_login_attempts = 0
        user.login_locked_until = None

    password_valid = user is not None and bcrypt.checkpw(
        request.password.encode(), user.password_hash.encode()
    )
    if not password_valid:
        if user is not None:
            user.failed_login_attempts += 1
            if user.failed_login_attempts >= LOGIN_MAX_FAILURES:
                user.login_locked_until = now + timedelta(seconds=LOGIN_LOCK_SECONDS)
            db.commit()
        logger.warning("Failed login attempt for account email=%s", email)
        raise ApiProblem(401, "Identifiants invalides", "E-mail ou mot de passe invalide.")

    user.failed_login_attempts = 0
    user.login_locked_until = None
    db.commit()
    expires_at = now + timedelta(seconds=JWT_EXPIRATION_SECONDS)
    token = jwt.encode(
        {"sub": str(user.id), "role": user.role, "iat": now, "exp": expires_at},
        JWT_SECRET,
        algorithm=JWT_ALGORITHM,
    )
    return schemas.AccessToken(
        access_token=token,
        token_type="Bearer",
        expires_in=JWT_EXPIRATION_SECONDS,
    )


@app.get(
    "/v1/restaurants",
    response_model=list[schemas.RestaurantSearchResult],
    response_model_by_alias=True,
)
def search_restaurants(
    q: str = Query(min_length=1, max_length=100),
    db: Session = Depends(get_db),
):
    return list(
        db.scalars(
            select(models.Restaurant)
            .where(models.Restaurant.name.ilike(f"%{q}%"))
            .order_by(models.Restaurant.name)
        )
    )


@app.post(
    "/v1/admin/partner-accesses",
    response_model=schemas.PartnerAccessToken,
    response_model_by_alias=True,
    status_code=201,
)
def create_partner_access(
    request: schemas.CreatePartnerAccessRequest,
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_roles("admin")),
):
    if db.get(models.Restaurant, request.restaurant_id) is None:
        raise ApiProblem(404, "Restaurant introuvable", "Aucun restaurant ne correspond a cet identifiant.")
    now = datetime.now(timezone.utc)
    access = models.PartnerAccess(
        id=uuid.uuid4(),
        name=request.name.strip(),
        restaurant_id=request.restaurant_id,
        created_by_user_id=current_user_id(current_user),
        created_at=now,
    )
    db.add(access)
    db.commit()
    expires_at = now + timedelta(seconds=JWT_EXPIRATION_SECONDS)
    token = jwt.encode(
        {
            "sub": str(access.id),
            "role": "partner",
            "scope": "orders:read",
            "restaurantId": str(access.restaurant_id),
            "jti": str(access.id),
            "iat": now,
            "exp": expires_at,
        },
        JWT_SECRET,
        algorithm=JWT_ALGORITHM,
    )
    return schemas.PartnerAccessToken(
        partner_access_id=access.id,
        restaurant_id=access.restaurant_id,
        access_token=token,
        token_type="Bearer",
        expires_in=JWT_EXPIRATION_SECONDS,
    )


@app.delete("/v1/admin/partner-accesses/{access_id}", status_code=204)
def revoke_partner_access(
    access_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_roles("admin")),
):
    access = db.get(models.PartnerAccess, access_id)
    if access is None:
        raise ApiProblem(404, "Acces partenaire introuvable", "Aucun acces partenaire ne correspond a cet identifiant.")
    if access.revoked_at is None:
        access.revoked_at = datetime.now(timezone.utc)
        db.commit()


@app.get(
    "/v1/partner/restaurants/{restaurant_id}/orders",
    response_model=schemas.OrderListResponse,
    response_model_by_alias=True,
)
def list_partner_restaurant_orders(
    restaurant_id: uuid.UUID,
    limit: int = Query(default=DEFAULT_ORDER_PAGE_SIZE, ge=1, le=MAX_ORDER_PAGE_SIZE),
    cursor: str | None = None,
    db: Session = Depends(get_db),
    access: models.PartnerAccess = Depends(require_partner_access),
):
    if restaurant_id != access.restaurant_id:
        raise ApiProblem(403, "Acces interdit", "Ce jeton partenaire est limite a un autre restaurant.")
    statement = (
        select(models.Order)
        .where(models.Order.restaurant_id == restaurant_id)
        .order_by(models.Order.created_at.desc(), models.Order.id.desc())
    )
    if cursor:
        created_at, order_id = decode_cursor(cursor)
        statement = statement.where(
            tuple_(models.Order.created_at, models.Order.id) < tuple_(created_at, order_id)
        )
    orders = list(db.scalars(statement.limit(limit + 1)))
    has_next_page = len(orders) > limit
    orders = orders[:limit]
    return schemas.OrderListResponse(
        data=orders,
        next_cursor=encode_cursor(orders[-1]) if has_next_page else None,
    )


@app.get("/v1/consents/partner-accesses/{access_id}", response_class=HTMLResponse)
def partner_consent_screen(
    access_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_roles("client")),
):
    access = active_partner_access(access_id, db)
    application_name = escape(access.name)
    return HTMLResponse(
        f"""<!doctype html>
<html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Autorisation partenaire</title></head><body>
<main><h1>Autoriser {application_name}</h1>
<p>Cette application souhaite lire vos commandes.</p>
<button id="refuse" type="button">Refuser</button>
<button id="authorize" type="button">Autoriser</button>
<p id="result" role="status"></p></main>
<script>
const token = sessionStorage.getItem('accessToken');
const headers = token ? {{Authorization: `Bearer ${{token}}`}} : {{}};
const result = document.getElementById('result');
async function send(path, method) {{
  if (!token) {{ result.textContent = 'Connectez-vous avant de continuer.'; return; }}
  const response = await fetch(path, {{method, headers}});
  if (response.status === 204) {{ result.textContent = 'Accès refusé.'; return; }}
  if (!response.ok) {{ result.textContent = 'Cette action a été refusée.'; return; }}
  const consent = await response.json();
  result.textContent = 'Accès autorisé. Jeton émis pour cette application.';
  sessionStorage.setItem('partnerAccessToken', consent.accessToken);
}}
document.getElementById('refuse').onclick = () => send(location.pathname + '/refuse', 'POST');
document.getElementById('authorize').onclick = () => send(location.pathname + '/authorize', 'POST');
</script></body></html>"""
    )


@app.post(
    "/v1/consents/partner-accesses/{access_id}/authorize",
    response_model=schemas.PartnerConsentToken,
    response_model_by_alias=True,
    status_code=201,
)
def authorize_partner_access(
    access_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_roles("client")),
):
    access = active_partner_access(access_id, db)
    user_id = current_user_id(current_user)
    now = datetime.now(timezone.utc)
    existing_consents = list(
        db.scalars(
            select(models.PartnerConsent).where(
                models.PartnerConsent.partner_access_id == access.id,
                models.PartnerConsent.user_id == user_id,
                models.PartnerConsent.revoked_at.is_(None),
            )
        )
    )
    for consent in existing_consents:
        consent.revoked_at = now
    consent = models.PartnerConsent(
        id=uuid.uuid4(), partner_access_id=access.id, user_id=user_id, created_at=now
    )
    db.add(consent)
    db.commit()
    expires_at = now + timedelta(seconds=JWT_EXPIRATION_SECONDS)
    token = jwt.encode(
        {
            "sub": str(access.id),
            "role": "partner",
            "scope": "user-orders:read",
            "userId": str(user_id),
            "jti": str(consent.id),
            "iat": now,
            "exp": expires_at,
        },
        JWT_SECRET,
        algorithm=JWT_ALGORITHM,
    )
    return schemas.PartnerConsentToken(
        consent_id=consent.id,
        access_token=token,
        token_type="Bearer",
        expires_in=JWT_EXPIRATION_SECONDS,
    )


@app.post("/v1/consents/partner-accesses/{access_id}/refuse", status_code=204)
def refuse_partner_access(
    access_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_roles("client")),
):
    active_partner_access(access_id, db)


@app.delete("/v1/consents/partner-accesses/{access_id}", status_code=204)
def revoke_partner_consent(
    access_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_roles("client")),
):
    user_id = current_user_id(current_user)
    consents = list(
        db.scalars(
            select(models.PartnerConsent).where(
                models.PartnerConsent.partner_access_id == access_id,
                models.PartnerConsent.user_id == user_id,
                models.PartnerConsent.revoked_at.is_(None),
            )
        )
    )
    if not consents:
        raise ApiProblem(404, "Consentement introuvable", "Aucun consentement actif ne correspond a cet acces.")
    now = datetime.now(timezone.utc)
    for consent in consents:
        consent.revoked_at = now
    db.commit()


@app.get(
    "/v1/partner/users/{user_id}/orders",
    response_model=schemas.OrderListResponse,
    response_model_by_alias=True,
)
def list_consented_user_orders(
    user_id: uuid.UUID,
    limit: int = Query(default=DEFAULT_ORDER_PAGE_SIZE, ge=1, le=MAX_ORDER_PAGE_SIZE),
    cursor: str | None = None,
    db: Session = Depends(get_db),
    consent: models.PartnerConsent = Depends(require_partner_consent),
):
    if user_id != consent.user_id:
        raise ApiProblem(403, "Acces interdit", "Ce jeton est limite aux commandes d'un autre client.")
    statement = (
        select(models.Order)
        .where(models.Order.user_id == user_id)
        .order_by(models.Order.created_at.desc(), models.Order.id.desc())
    )
    if cursor:
        created_at, order_id = decode_cursor(cursor)
        statement = statement.where(
            tuple_(models.Order.created_at, models.Order.id) < tuple_(created_at, order_id)
        )
    orders = list(db.scalars(statement.limit(limit + 1)))
    has_next_page = len(orders) > limit
    orders = orders[:limit]
    return schemas.OrderListResponse(
        data=orders,
        next_cursor=encode_cursor(orders[-1]) if has_next_page else None,
    )


@app.get("/v1/orders", response_model=schemas.OrderListResponse, response_model_by_alias=True)
def list_orders(
    limit: int = Query(default=DEFAULT_ORDER_PAGE_SIZE, ge=1, le=MAX_ORDER_PAGE_SIZE),
    cursor: str | None = None,
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_roles("client")),
):
    user_id = current_user_id(current_user)
    statement = (
        select(models.Order)
        .where(models.Order.user_id == user_id)
        .order_by(models.Order.created_at.desc(), models.Order.id.desc())
    )
    if cursor:
        created_at, order_id = decode_cursor(cursor)
        statement = statement.where(
            tuple_(models.Order.created_at, models.Order.id) < tuple_(created_at, order_id)
        )

    orders = list(db.scalars(statement.limit(limit + 1)))
    has_next_page = len(orders) > limit
    orders = orders[:limit]
    next_cursor = encode_cursor(orders[-1]) if has_next_page else None
    return schemas.OrderListResponse(data=orders, next_cursor=next_cursor)


@app.get("/v1/orders/{order_id}", response_model=schemas.Order, response_model_by_alias=True)
def get_order(
    order_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_roles("client")),
):
    user_id = current_user_id(current_user)
    order = db.scalar(
        select(models.Order)
        .where(models.Order.id == order_id, models.Order.user_id == user_id)
        .options(selectinload(models.Order.items))
    )
    if order is None:
        raise ApiProblem(404, "Commande introuvable", "Aucune commande ne correspond a cet identifiant.")
    return order


@app.post(
    "/v1/restaurants/{restaurant_id}/orders",
    response_model=schemas.Order,
    response_model_by_alias=True,
    status_code=201,
)
def create_order(
    restaurant_id: uuid.UUID,
    request: schemas.CreateOrderRequest,
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_roles("client")),
):
    user_id = current_user_id(current_user)
    restaurant = db.get(models.Restaurant, restaurant_id)
    if restaurant is None:
        raise ApiProblem(404, "Restaurant introuvable", "Aucun restaurant ne correspond a cet identifiant.")
    if not restaurant.is_open:
        raise ApiProblem(409, "Restaurant ferme", "Ce restaurant ne prend pas de commandes actuellement.")
    requested_ids = {item.menu_item_id for item in request.items}
    menu_items = {
        item.id: item
        for item in db.scalars(select(models.MenuItem).where(models.MenuItem.id.in_(requested_ids)))
    }
    if len(menu_items) != len(requested_ids):
        raise ApiProblem(404, "Article introuvable", "Au moins un article demande est introuvable.")

    order_items = []
    total = 0
    for requested_item in request.items:
        menu_item = menu_items[requested_item.menu_item_id]
        if menu_item.restaurant_id != restaurant_id:
            raise ApiProblem(409, "Article invalide", "Un article n'appartient pas a ce restaurant.")
        if not menu_item.is_available:
            raise ApiProblem(409, "Article indisponible", f"L'article {menu_item.name} est indisponible.")
        total += menu_item.price_cents * requested_item.quantity
        order_items.append(
            models.OrderItem(
                menu_item_id=menu_item.id,
                name=menu_item.name,
                quantity=requested_item.quantity,
                unit_price_cents=menu_item.price_cents,
            )
        )

    if request.promo_code is not None:
        promo_code = db.get(models.PromoCode, request.promo_code)
        if promo_code is None or not promo_code.is_active:
            raise ApiProblem(
                422,
                "Code promotionnel invalide",
                "Ce code promotionnel est inconnu ou inactif.",
            )
        discount_cents = total * promo_code.discount_percent // 100
        total -= discount_cents

    now = datetime.now(timezone.utc)
    order = models.Order(
        id=uuid.uuid4(),
        restaurant_id=restaurant_id,
        user_id=user_id,
        status="pending_payment",
        total_amount_cents=total,
        currency="EUR",
        created_at=now,
        updated_at=now,
        items=order_items,
    )
    db.add(order)
    db.commit()
    return order


@app.post(
    "/v1/orders/{order_id}/payments",
    response_model=schemas.Payment,
    response_model_by_alias=True,
    status_code=201,
)
def create_payment(
    order_id: uuid.UUID,
    request: schemas.CreatePaymentRequest,
    idempotency_key: str = Header(alias="Idempotency-Key", min_length=1, max_length=128),
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_roles("client")),
):
    user_id = current_user_id(current_user)
    fingerprint = hashlib.sha256(
        f"{order_id}:{request.method}:{request.card_token}".encode()
    ).hexdigest()
    existing = db.scalar(
        select(models.Payment).where(models.Payment.idempotency_key == idempotency_key)
    )
    if existing is not None:
        if existing.request_fingerprint != fingerprint:
            raise ApiProblem(
                409,
                "Cle d'idempotence deja utilisee",
                "Cette cle correspond deja a une autre requete de paiement.",
            )
        return existing

    order = db.scalar(
        select(models.Order).where(models.Order.id == order_id, models.Order.user_id == user_id)
    )
    if order is None:
        raise ApiProblem(404, "Commande introuvable", "Aucune commande ne correspond a cet identifiant.")
    if order.status == "cancelled":
        raise ApiProblem(
            409,
            "Commande annulee",
            "Une commande annulee ne peut pas etre payee.",
            "https://miamzy.dev/errors/order-cancelled",
        )
    if request.card_token == "tok_declined":
        raise ApiProblem(402, "Paiement refuse", "Le prestataire de paiement a refuse la carte.")

    now = datetime.now(timezone.utc)
    payment = models.Payment(
        id=uuid.uuid4(),
        order_id=order.id,
        amount_cents=order.total_amount_cents,
        currency=order.currency,
        method=request.method,
        status="succeeded",
        paid_at=now,
        idempotency_key=idempotency_key,
        request_fingerprint=fingerprint,
    )
    order.status = "paid"
    order.updated_at = now
    db.add(payment)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        concurrent = db.scalar(
            select(models.Payment).where(models.Payment.idempotency_key == idempotency_key)
        )
        if concurrent is not None and concurrent.request_fingerprint == fingerprint:
            return concurrent
        raise ApiProblem(409, "Cle d'idempotence deja utilisee", "Cette cle est deja utilisee.")
    return payment


@app.get(
    "/v1/users/{user_id}/profile",
    response_model=schemas.UserProfile,
    response_model_by_alias=True,
)
def get_user_profile(
    user_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_roles("client")),
):
    current_user_id_value = current_user_id(current_user)
    if user_id != current_user_id_value:
        raise ApiProblem(404, "Utilisateur introuvable", "Aucun utilisateur ne correspond a cet identifiant.")
    profile = db.execute(
        select(
            models.User.id,
            models.User.first_name,
            models.User.last_name,
            models.User.created_at,
        ).where(models.User.id == user_id)
    ).one_or_none()
    if profile is None:
        raise ApiProblem(404, "Utilisateur introuvable", "Aucun utilisateur ne correspond a cet identifiant.")
    return schemas.UserProfile.model_validate(profile)


@app.get(
    "/v1/admin/orders",
    response_model=schemas.OrderListResponse,
    response_model_by_alias=True,
)
def list_all_orders(
    limit: int = Query(default=DEFAULT_ORDER_PAGE_SIZE, ge=1, le=MAX_ORDER_PAGE_SIZE),
    cursor: str | None = None,
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_roles("admin")),
):
    statement = select(models.Order).order_by(models.Order.created_at.desc(), models.Order.id.desc())
    if cursor:
        created_at, order_id = decode_cursor(cursor)
        statement = statement.where(
            tuple_(models.Order.created_at, models.Order.id) < tuple_(created_at, order_id)
        )

    orders = list(db.scalars(statement.limit(limit + 1)))
    has_next_page = len(orders) > limit
    orders = orders[:limit]
    next_cursor = encode_cursor(orders[-1]) if has_next_page else None
    return schemas.OrderListResponse(data=orders, next_cursor=next_cursor)


@app.patch(
    "/v1/orders/{order_id}/delivery",
    response_model=schemas.Order,
    response_model_by_alias=True,
)
def mark_order_delivered(
    order_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_roles("courier")),
):
    courier_id = current_user_id(current_user)
    order = db.scalar(
        select(models.Order)
        .where(models.Order.id == order_id, models.Order.courier_id == courier_id)
        .options(selectinload(models.Order.items))
    )
    if order is None:
        raise ApiProblem(403, "Acces interdit", "Cette commande n'est pas attribuee a ce livreur.")
    if order.status != "paid":
        raise ApiProblem(409, "Commande non livrable", "Seule une commande payee peut etre livree.")

    order.status = "delivered"
    order.updated_at = datetime.now(timezone.utc)
    db.commit()
    return order


@app.put(
    "/v1/couriers/{courier_id}/location",
    response_model=schemas.CourierLocation,
    response_model_by_alias=True,
)
def update_courier_location(
    courier_id: uuid.UUID,
    request: schemas.UpdateCourierLocationRequest,
    response: Response,
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_authenticated_user),
):
    remaining = check_courier_location_rate_limit(courier_id)
    response.headers["X-RateLimit-Limit"] = str(COURIER_LOCATION_RATE_LIMIT_REQUESTS)
    response.headers["X-RateLimit-Remaining"] = str(remaining)

    if db.get(models.Courier, courier_id) is None:
        raise ApiProblem(404, "Livreur introuvable", "Aucun livreur ne correspond a cet identifiant.")

    location = db.get(models.CourierLocation, courier_id)
    if location is None:
        location = models.CourierLocation(courier_id=courier_id)
        db.add(location)
    location.latitude = request.latitude
    location.longitude = request.longitude
    location.updated_at = datetime.now(timezone.utc)
    db.commit()
    return location


@app.get(
    "/v1/couriers/{courier_id}/location",
    response_model=schemas.CourierLocation,
    response_model_by_alias=True,
)
def get_courier_location(
    courier_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_authenticated_user),
):
    location = db.get(models.CourierLocation, courier_id)
    if location is None:
        raise ApiProblem(
            404,
            "Position introuvable",
            "Aucune position n'est disponible pour ce livreur.",
        )
    return location
