from sqlalchemy.dialects import postgresql

from server.db.models import Assessment, Feedback, User


def test_phase_one_tables_and_columns_are_registered():
    assert {User.__table__.fullname, Assessment.__table__.fullname, Feedback.__table__.fullname} == {
        "public.users",
        "public.assessments",
        "public.feedback",
    }
    assert Assessment.__table__.c.bounding_boxes.type.__class__.__name__ == "JSONB"
    assert isinstance(Assessment.__table__.c.id.type, postgresql.UUID)


def test_assessment_has_grading_and_model_version_constraints():
    names = {constraint.name for constraint in Assessment.__table__.constraints}
    assert "ck_assessments_cnn_score_range" in names
    assert "ck_assessments_coverage_range" in names
    assert "ck_assessments_condition_grade" in names
    assert "uq_assessments_id_user" in names
    assert {"yolo_model_version", "cnn_model_version", "inference_version"} <= set(Assessment.__table__.c.keys())
    assert "auth_issuer" in User.__table__.c
    assert "auth_subject" in User.__table__.c
    assert "uq_users_auth_issuer_subject" in {constraint.name for constraint in User.__table__.constraints}
    assert "email" in User.__table__.c
    assert not any(foreign_key.target_fullname == "auth.users.id" for foreign_key in User.__table__.c.id.foreign_keys)


def test_feedback_has_composite_owner_constraint_and_unique_per_assessment():
    foreign_keys = [constraint for constraint in Feedback.__table__.constraints if constraint.name == "fk_feedback_assessment_owner"]
    assert len(foreign_keys) == 1
    assert {column.name for column in foreign_keys[0].columns} == {"assessment_id", "user_id"}
    assert any(constraint.name == "uq_feedback_assessment_user" for constraint in Feedback.__table__.constraints)


def test_uuid_defaults_are_callable():
    assert callable(Assessment.__table__.c.id.default.arg)
    assert callable(Feedback.__table__.c.id.default.arg)
