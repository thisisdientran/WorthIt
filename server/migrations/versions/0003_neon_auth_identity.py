"""Store external authentication issuer and subject as a provider-neutral identity."""

from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect


revision = "0003_neon_auth_identity"
down_revision = "0002_provider_neutral_users"
branch_labels = None
depends_on = None


def upgrade() -> None:
    inspector = inspect(op.get_bind())
    columns = {column["name"] for column in inspector.get_columns("users", schema="public")}
    if "auth_issuer" not in columns:
        op.add_column("users", sa.Column("auth_issuer", sa.String(length=512), nullable=True), schema="public")
        # Existing rows predate issuer-aware identities. They remain available for
        # manual data review, but new Neon identities use the real issuer value.
        op.execute(sa.text("UPDATE public.users SET auth_issuer = 'legacy' WHERE auth_issuer IS NULL"))
        op.alter_column("users", "auth_issuer", nullable=False, schema="public")

    unique_constraints = {constraint["name"] for constraint in inspector.get_unique_constraints("users", schema="public")}
    if "uq_users_auth_subject" in unique_constraints:
        op.drop_constraint("uq_users_auth_subject", "users", schema="public", type_="unique")
    if "uq_users_auth_issuer_subject" not in unique_constraints:
        op.create_unique_constraint("uq_users_auth_issuer_subject", "users", ["auth_issuer", "auth_subject"], schema="public")


def downgrade() -> None:
    inspector = inspect(op.get_bind())
    unique_constraints = {constraint["name"] for constraint in inspector.get_unique_constraints("users", schema="public")}
    if "uq_users_auth_issuer_subject" in unique_constraints:
        op.drop_constraint("uq_users_auth_issuer_subject", "users", schema="public", type_="unique")
    op.create_unique_constraint("uq_users_auth_subject", "users", ["auth_subject"], schema="public")
    if "auth_issuer" in {column["name"] for column in inspector.get_columns("users", schema="public")}:
        op.drop_column("users", "auth_issuer", schema="public")
