import os

from sqlalchemy import create_engine, text
from sqlalchemy.orm import DeclarativeBase, sessionmaker


DATABASE_URL = os.getenv("DATABASE_URL")
if not DATABASE_URL:
    raise RuntimeError("DATABASE_URL doit etre defini dans l'environnement.")

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


def get_db():
    with SessionLocal() as session:
        yield session


def ensure_schema():
    """Apply the additive schema changes needed by block 2."""
    with engine.begin() as connection:
        connection.execute(
            text(
                "ALTER TABLE users ADD COLUMN IF NOT EXISTS role "
                "VARCHAR(20) NOT NULL DEFAULT 'client'"
            )
        )
        connection.execute(
            text(
                "ALTER TABLE orders ADD COLUMN IF NOT EXISTS courier_id "
                "UUID REFERENCES users(id)"
            )
        )
        connection.execute(
            text(
                "ALTER TABLE users ADD COLUMN IF NOT EXISTS failed_login_attempts "
                "INTEGER NOT NULL DEFAULT 0"
            )
        )
        connection.execute(
            text(
                "ALTER TABLE users ADD COLUMN IF NOT EXISTS login_locked_until "
                "TIMESTAMP WITH TIME ZONE"
            )
        )
        connection.execute(
            text(
                "CREATE TABLE IF NOT EXISTS partner_accesses ("
                "id UUID PRIMARY KEY, "
                "name VARCHAR(150) NOT NULL, "
                "restaurant_id UUID NOT NULL REFERENCES restaurants(id), "
                "created_by_user_id UUID NOT NULL REFERENCES users(id), "
                "created_at TIMESTAMP WITH TIME ZONE NOT NULL, "
                "revoked_at TIMESTAMP WITH TIME ZONE)"
            )
        )
        connection.execute(
            text(
                "CREATE INDEX IF NOT EXISTS ix_partner_accesses_restaurant_id "
                "ON partner_accesses (restaurant_id)"
            )
        )
        connection.execute(
            text(
                "CREATE TABLE IF NOT EXISTS partner_consents ("
                "id UUID PRIMARY KEY, "
                "partner_access_id UUID NOT NULL REFERENCES partner_accesses(id), "
                "user_id UUID NOT NULL REFERENCES users(id), "
                "created_at TIMESTAMP WITH TIME ZONE NOT NULL, "
                "revoked_at TIMESTAMP WITH TIME ZONE)"
            )
        )
        connection.execute(
            text(
                "CREATE INDEX IF NOT EXISTS ix_partner_consents_partner_access_id "
                "ON partner_consents (partner_access_id)"
            )
        )
        connection.execute(
            text(
                "CREATE INDEX IF NOT EXISTS ix_partner_consents_user_id "
                "ON partner_consents (user_id)"
            )
        )
