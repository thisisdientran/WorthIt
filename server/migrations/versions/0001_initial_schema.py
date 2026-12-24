"""Create WorthIt users, assessments, and feedback tables."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision = "0001_initial_schema"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("auth_issuer", sa.String(length=512), nullable=False),
        sa.Column("auth_subject", sa.String(length=255), nullable=False),
        sa.Column("email", sa.String(length=320), nullable=True),
        sa.Column("display_name", sa.String(length=120), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.UniqueConstraint("auth_issuer", "auth_subject", name="uq_users_auth_issuer_subject"),
        sa.PrimaryKeyConstraint("id"),
        schema="public",
    )
    op.create_table(
        "assessments",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("image_storage_path", sa.String(length=512), nullable=True),
        sa.Column("image_mime_type", sa.String(length=100), nullable=False),
        sa.Column("image_width", sa.Integer(), nullable=False),
        sa.Column("image_height", sa.Integer(), nullable=False),
        sa.Column("cnn_damage_score", sa.Numeric(5, 4), nullable=False),
        sa.Column("cnn_label", sa.String(length=20), nullable=False),
        sa.Column("cnn_threshold", sa.Numeric(5, 4), nullable=False),
        sa.Column("yolo_confidence_threshold", sa.Numeric(5, 4), nullable=False),
        sa.Column("crack_count", sa.Integer(), nullable=False),
        sa.Column("bounding_box_coverage", sa.Numeric(5, 4), nullable=False),
        sa.Column("condition_grade", sa.String(length=20), nullable=False),
        sa.Column("bounding_boxes", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("yolo_model_version", sa.String(length=120), nullable=False),
        sa.Column("cnn_model_version", sa.String(length=120), nullable=False),
        sa.Column("inference_version", sa.String(length=120), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint("cnn_damage_score >= 0 AND cnn_damage_score <= 1", name="ck_assessments_cnn_score_range"),
        sa.CheckConstraint("cnn_threshold >= 0 AND cnn_threshold <= 1", name="ck_assessments_cnn_threshold_range"),
        sa.CheckConstraint("yolo_confidence_threshold >= 0 AND yolo_confidence_threshold <= 1", name="ck_assessments_yolo_threshold_range"),
        sa.CheckConstraint("bounding_box_coverage >= 0 AND bounding_box_coverage <= 1", name="ck_assessments_coverage_range"),
        sa.CheckConstraint("crack_count >= 0", name="ck_assessments_crack_count_nonnegative"),
        sa.CheckConstraint("condition_grade IN ('Intact', 'Minor', 'Moderate', 'Severe', 'Uncertain')", name="ck_assessments_condition_grade"),
        sa.ForeignKeyConstraint(["user_id"], ["public.users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("id", "user_id", name="uq_assessments_id_user"),
        schema="public",
    )
    op.create_index("ix_assessments_user_created_at", "assessments", ["user_id", "created_at"], schema="public")
    op.create_index("ix_assessments_user_grade_created_at", "assessments", ["user_id", "condition_grade", "created_at"], schema="public")
    op.create_table(
        "feedback",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("assessment_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("rating", sa.Integer(), nullable=True),
        sa.Column("was_accurate", sa.Boolean(), nullable=True),
        sa.Column("comment", sa.String(length=2000), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint("rating IS NULL OR (rating >= 1 AND rating <= 5)", name="ck_feedback_rating_range"),
        sa.ForeignKeyConstraint(["assessment_id", "user_id"], ["public.assessments.id", "public.assessments.user_id"], ondelete="CASCADE", name="fk_feedback_assessment_owner"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("assessment_id", "user_id", name="uq_feedback_assessment_user"),
        schema="public",
    )
    op.create_index("ix_feedback_user_created_at", "feedback", ["user_id", "created_at"], schema="public")
    op.create_index("ix_feedback_assessment", "feedback", ["assessment_id"], schema="public")


def downgrade() -> None:
    op.drop_index("ix_feedback_assessment", table_name="feedback", schema="public")
    op.drop_index("ix_feedback_user_created_at", table_name="feedback", schema="public")
    op.drop_table("feedback", schema="public")
    op.drop_index("ix_assessments_user_grade_created_at", table_name="assessments", schema="public")
    op.drop_index("ix_assessments_user_created_at", table_name="assessments", schema="public")
    op.drop_table("assessments", schema="public")
    op.drop_table("users", schema="public")
