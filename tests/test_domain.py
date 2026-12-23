from server.domain import BoundingBox, bounding_box_coverage, grade_condition


def test_grade_condition_preserves_not_damaged_rule():
    assert grade_condition(0.49, 0, 0) == "Intact"
    assert grade_condition(0.49, 1, 0.01) == "Uncertain"
    assert grade_condition(0.50, 0, 0) == "Uncertain"


def test_grade_condition_coverage_boundaries():
    assert grade_condition(0.8, 1, 0.099) == "Minor"
    assert grade_condition(0.8, 1, 0.10) == "Moderate"
    assert grade_condition(0.8, 1, 0.35) == "Severe"


def test_bounding_box_coverage_is_union_not_sum():
    boxes = [BoundingBox(0, 0, 5, 5, 0.9, 0, "crack"), BoundingBox(2, 2, 7, 7, 0.8, 0, "crack")]
    assert bounding_box_coverage(boxes, 10, 10) == 0.41
