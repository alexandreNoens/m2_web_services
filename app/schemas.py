import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class ApiModel(BaseModel):
    model_config = ConfigDict(populate_by_name=True, from_attributes=True, extra="forbid")


class Problem(ApiModel):
    type: str = "about:blank"
    title: str
    status: int
    detail: str
    instance: str | None = None


class RestaurantSearchResult(ApiModel):
    id: uuid.UUID
    name: str
    is_open: bool = Field(alias="isOpen")


class OrderItem(ApiModel):
    menu_item_id: uuid.UUID = Field(alias="menuItemId")
    name: str
    quantity: int
    unit_price_cents: int = Field(alias="unitPriceCents")


class OrderSummary(ApiModel):
    id: uuid.UUID
    restaurant_id: uuid.UUID = Field(alias="restaurantId")
    user_id: uuid.UUID = Field(alias="userId")
    status: str
    total_amount_cents: int = Field(alias="totalAmountCents")
    currency: str
    created_at: datetime = Field(alias="createdAt")


class Order(OrderSummary):
    items: list[OrderItem]
    updated_at: datetime = Field(alias="updatedAt")


class OrderListResponse(ApiModel):
    data: list[OrderSummary]
    next_cursor: str | None = Field(alias="nextCursor")


class CreateOrderItem(ApiModel):
    menu_item_id: uuid.UUID = Field(alias="menuItemId")
    quantity: int = Field(ge=1, le=100)
    # Kept solely to ignore legacy client-side prices; the server reads its own price.
    unit_price_cents: int | None = Field(default=None, alias="unitPriceCents", ge=0)


class CreateOrderRequest(ApiModel):
    user_id: uuid.UUID = Field(alias="userId")
    items: list[CreateOrderItem] = Field(min_length=1, max_length=100)
    promo_code: str | None = Field(default=None, alias="promoCode", min_length=1, max_length=64)


class CreatePaymentRequest(ApiModel):
    method: str = Field(pattern="^card$")
    card_token: str = Field(alias="cardToken", min_length=1)


class Payment(ApiModel):
    id: uuid.UUID
    order_id: uuid.UUID = Field(alias="orderId")
    amount_cents: int = Field(alias="amountCents")
    currency: str
    method: str
    status: str
    paid_at: datetime = Field(alias="paidAt")


class UserProfile(ApiModel):
    id: uuid.UUID
    first_name: str = Field(alias="firstName")
    last_name: str = Field(alias="lastName")
    created_at: datetime = Field(alias="createdAt")


class RegisterRequest(ApiModel):
    first_name: str = Field(alias="firstName", min_length=1, max_length=100)
    last_name: str = Field(alias="lastName", min_length=1, max_length=100)
    email: str = Field(min_length=3, max_length=255)
    phone: str = Field(min_length=1, max_length=30)
    password: str = Field(min_length=8, max_length=128)
    # Accepted only so a malicious role sent by a client can be demonstrably ignored.
    role: str | None = None


class LoginRequest(ApiModel):
    email: str = Field(min_length=3, max_length=255)
    password: str = Field(min_length=1, max_length=128)


class AccessToken(ApiModel):
    access_token: str = Field(alias="accessToken")
    token_type: str = Field(alias="tokenType")
    expires_in: int = Field(alias="expiresIn")


class CreatePartnerAccessRequest(ApiModel):
    name: str = Field(min_length=1, max_length=150)
    restaurant_id: uuid.UUID = Field(alias="restaurantId")


class PartnerAccessToken(AccessToken):
    partner_access_id: uuid.UUID = Field(alias="partnerAccessId")
    restaurant_id: uuid.UUID = Field(alias="restaurantId")


class PartnerConsentToken(AccessToken):
    consent_id: uuid.UUID = Field(alias="consentId")


class RegisteredUser(ApiModel):
    id: uuid.UUID
    first_name: str = Field(alias="firstName")
    last_name: str = Field(alias="lastName")
    email: str
    phone: str
    role: str
    created_at: datetime = Field(alias="createdAt")


class UpdateCourierLocationRequest(ApiModel):
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)


class CourierLocation(UpdateCourierLocationRequest):
    courier_id: uuid.UUID = Field(alias="courierId")
    updated_at: datetime = Field(alias="updatedAt")
