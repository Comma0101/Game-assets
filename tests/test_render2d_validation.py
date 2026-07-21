import pytest

from pipeline.render2d.atlas import plan_atlas
from pipeline.render2d.frame_validation import (
    FrameValidationMetrics,
    validate_frame_metrics,
)
from pipeline.render2d.trimming import AlphaBounds, stable_union_bounds


def _metrics(**overrides):
    values = {
        "target_height_px": 200,
        "face_readable": True,
        "blink_readable": True,
        "gaze_readable": True,
        "mature_identity_preserved": True,
        "anchor_max_drift_px": 0.5,
        "size_max_delta_ratio": 0.01,
        "silhouette_flicker_score": 0.01,
        "facial_flicker_score": 0.01,
        "hair_flicker_score": 0.01,
        "texture_crawl_score": 0.01,
        "loop_seam_score": 0.01,
        "transition_seam_score": 0.01,
        "alpha_halo_on_light": False,
        "alpha_halo_on_dark": False,
        "background_contamination_pixels": 0,
        "cropped_accessories": False,
        "feet_max_drift_px": 0.5,
        "empty_canvas_ratio": 0.4,
        "atlas_padding_px": 4,
        "constant_attention_required": False,
    }
    values.update(overrides)
    return FrameValidationMetrics(**values)


def test_complete_good_frame_evidence_passes():
    report = validate_frame_metrics(_metrics())
    assert report.status == "pass"
    assert report.issues == []


@pytest.mark.parametrize(
    "field,value,code",
    [
        ("face_readable", False, "target_size_face_unreadable"),
        ("blink_readable", False, "blink_unreadable"),
        ("mature_identity_preserved", False, "mature_identity_lost"),
        ("alpha_halo_on_light", True, "alpha_halo"),
        ("alpha_halo_on_dark", True, "alpha_halo"),
        ("cropped_accessories", True, "cropped_accessories"),
        ("constant_attention_required", True, "attention_demand_excessive"),
    ],
)
def test_required_visual_gate_failures_are_rejected(field, value, code):
    report = validate_frame_metrics(_metrics(**{field: value}))
    assert report.status == "fail"
    assert any(issue.code == code for issue in report.issues)


@pytest.mark.parametrize(
    "field,value,code",
    [
        ("anchor_max_drift_px", 2.0, "anchor_instability"),
        ("size_max_delta_ratio", 0.1, "size_instability"),
        ("silhouette_flicker_score", 0.2, "silhouette_flicker"),
        ("facial_flicker_score", 0.2, "facial_flicker"),
        ("hair_flicker_score", 0.2, "hair_flicker"),
        ("texture_crawl_score", 0.2, "texture_crawling"),
        ("loop_seam_score", 0.2, "loop_seam"),
        ("transition_seam_score", 0.2, "transition_seam"),
        ("feet_max_drift_px", 2.0, "feet_instability"),
        ("empty_canvas_ratio", 0.8, "excess_empty_canvas"),
        ("atlas_padding_px", 1, "atlas_padding"),
    ],
)
def test_quantitative_gate_thresholds_are_enforced(field, value, code):
    report = validate_frame_metrics(_metrics(**{field: value}))
    assert report.status == "fail"
    assert any(issue.code == code for issue in report.issues)


def test_unknown_measurement_is_review_required_not_pass():
    report = validate_frame_metrics(_metrics(facial_flicker_score=None))
    assert report.status == "review_required"
    assert any(issue.code == "measurement_missing" for issue in report.issues)


def test_atlas_plan_includes_bleed_padding_and_memory():
    plan = plan_atlas(
        frame_width_px=280,
        frame_height_px=320,
        frame_count=10,
        padding_px=4,
        columns=4,
    )
    assert plan.rows == 3
    assert plan.atlas_width_px == 4 * (280 + 8)
    assert plan.atlas_height_px == 3 * (320 + 8)
    assert plan.decoded_rgba_bytes == plan.atlas_width_px * plan.atlas_height_px * 4


def test_stable_union_bounds_preserve_alignment_across_frames():
    bounds = stable_union_bounds(
        [
            AlphaBounds(x=10, y=20, width=100, height=200),
            AlphaBounds(x=8, y=22, width=105, height=198),
        ],
        canvas_width=200,
        canvas_height=300,
        padding_px=4,
    )
    assert bounds == AlphaBounds(x=4, y=16, width=113, height=208)
