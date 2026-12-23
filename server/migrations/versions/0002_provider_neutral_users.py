"""Decouple local users from a provider-owned auth.users table."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect


revision = "0002_provider_neutral_users"
down_revision = "0001_initial_schema"
branch_labels = None
depends_on = None


def upgrade() -> None:
    inspector = inspect(op.get_bind())
    columns = {column["name"] for column in inspector.get_columns("users", schema="public")}
    if "auth_subject" in columns:
        return
    op.drop_constraint("users_id_fkey", "users", schema="public", type_="foreignkey")
    op.add_column("users", sa.Column("auth_subject", sa.String(length=255), nullable=True), schema="public")
    op.add_column("users", sa.Column("email", sa.String(length=320), nullable=True), schema="public")
    op.execute(sa.text("UPDATE public.users SET auth_subject = id::text WHERE auth_subject IS NULL"))
    op.alter_column("users", "auth_subject", nullable=False, schema="public")
    op.create_unique_constraint("uq_users_auth_subject", "users", ["auth_subject"], schema="public")


def downgrade() -> None:
    inspector = inspect(op.get_bind())
    columns = {column["name"] for column in inspector.get_columns("users", schema="public")}
    if "auth_subject" not in columns:
        return
    op.drop_constraint("uq_users_auth_subject", "users", schema="public", type_="unique")
    op.drop_column("users", "email", schema="public")
    op.drop_column("users", "auth_subject", schema="public")
