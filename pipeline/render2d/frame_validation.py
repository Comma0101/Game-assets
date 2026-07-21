from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class FrameValidationMetrics(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    target_height_px: int = Field(gt=0)
    face_readable: bool | None
    blink_readable: bool | None
    gaze_readable: bool | None
    mature_identity_preserved: bool | None
    anchor_max_drift_px: float | None = Field(ge=0)
    size_max_delta_ratio: float | None = Field(ge=0)
    silhouette_flicker_score: float | None = Field(ge=0)
    facial_flicker_score: float | None = Field(ge=0)
    hair_flicker_score: float | None = Field(ge=0)
    texture_crawl_score: float | None = Field(ge=0)
    loop_seam_score: float | None = Field(ge=0)
    transition_seam_score: float | None = Field(ge=0)
    alpha_halo_on_light: bool | None
    alpha_halo_on_dark: bool | None
    background_contamination_pixels: int | None = Field(ge=0)
    cropped_accessories: bool | None
    feet_max_drift_px: float | None = Field(ge=0)
    empty_canvas_ratio: float | None = Field(ge=0, le=1)
    atlas_padding_px: int | None = Field(ge=0)
    constant_attention_required: bool | None


class FrameValidationThresholds(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    anchor_max_drift_px: float = 1.0
    size_max_delta_ratio: float = 0.03
    flicker_max_score: float = 0.05
    seam_max_score: float = 0.05
    feet_max_drift_px: float = 1.0
    empty_canvas_max_ratio: float = 0.65
    atlas_min_padding_px: int = 4


class FrameValidationIssue(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    code: str
    severity: Literal["error", "review"]
    message: str


class FrameValidationReport(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    status: Literal["pass", "review_required", "fail"]
    issues: list[FrameValidationIssue]


def validate_frame_metrics(
    metrics: FrameValidationMetrics,
    thresholds: FrameValidationThresholds | None = None,
) -> FrameValidationReport:
    thresholds = thresholds or FrameValidationThresholds()
    issues: list[FrameValidationIssue] = []

    def error(code: str, message: str) -> None:
        issues.append(FrameValidationIssue(code=code, severity="error", message=message))

    def missing(field: str) -> None:
        issues.append(
            FrameValidationIssue(
                code="measurement_missing",
                severity="review",
                message=f"required frame measurement is missing: {field}",
            )
        )

    boolean_failures = [
        ("face_readable", metrics.face_readable, "target_size_face_unreadable"),
        ("blink_readable", metrics.blink_readable, "blink_unreadable"),
        ("gaze_readable", metrics.gaze_readable, "gaze_unreadable"),
        (
            "mature_identity_preserved",
            metrics.mature_identity_preserved,
            "mature_identity_lost",
        ),
    ]
    for field, value, code in boolean_failures:
        if value is None:
            missing(field)
        elif value is False:
            error(code, f"required visual gate failed: {field}")

    for field, value in (
        ("alpha_halo_on_light", metrics.alpha_halo_on_light),
        ("alpha_halo_on_dark", metrics.alpha_halo_on_dark),
    ):
        if value is None:
            missing(field)
        elif value:
            error("alpha_halo", f"severe alpha halo detected: {field}")

    for field, value, code in (
        (
            "cropped_accessories",
            metrics.cropped_accessories,
            "cropped_accessories",
        ),
        (
            "constant_attention_required",
            metrics.constant_attention_required,
            "attention_demand_excessive",
        ),
    ):
        if value is None:
            missing(field)
        elif value:
            error(code, f"required desktop comfort gate failed: {field}")

    numeric_maxima = [
        (
            "anchor_max_drift_px",
            metrics.anchor_max_drift_px,
            thresholds.anchor_max_drift_px,
            "anchor_instability",
        ),
        (
            "size_max_delta_ratio",
            metrics.size_max_delta_ratio,
            thresholds.size_max_delta_ratio,
            "size_instability",
        ),
        (
            "silhouette_flicker_score",
            metrics.silhouette_flicker_score,
            thresholds.flicker_max_score,
            "silhouette_flicker",
        ),
        (
            "facial_flicker_score",
            metrics.facial_flicker_score,
            thresholds.flicker_max_score,
            "facial_flicker",
        ),
        (
            "hair_flicker_score",
            metrics.hair_flicker_score,
            thresholds.flicker_max_score,
            "hair_flicker",
        ),
        (
            "texture_crawl_score",
            metrics.texture_crawl_score,
            thresholds.flicker_max_score,
            "texture_crawling",
        ),
        (
            "loop_seam_score",
            metrics.loop_seam_score,
            thresholds.seam_max_score,
            "loop_seam",
        ),
        (
            "transition_seam_score",
            metrics.transition_seam_score,
            thresholds.seam_max_score,
            "transition_seam",
        ),
        (
            "feet_max_drift_px",
            metrics.feet_max_drift_px,
            thresholds.feet_max_drift_px,
            "feet_instability",
        ),
        (
            "empty_canvas_ratio",
            metrics.empty_canvas_ratio,
            thresholds.empty_canvas_max_ratio,
            "excess_empty_canvas",
        ),
    ]
    for field, value, maximum, code in numeric_maxima:
        if value is None:
            missing(field)
        elif value > maximum:
            error(code, f"{field}={value} exceeds maximum {maximum}")

    if metrics.atlas_padding_px is None:
        missing("atlas_padding_px")
    elif metrics.atlas_padding_px < thresholds.atlas_min_padding_px:
        error(
            "atlas_padding",
            f"atlas padding {metrics.atlas_padding_px}px is below "
            f"{thresholds.atlas_min_padding_px}px",
        )

    if metrics.background_contamination_pixels is None:
        missing("background_contamination_pixels")
    elif metrics.background_contamination_pixels > 0:
        error(
            "background_contamination",
            "transparent frame contains background contamination",
        )

    if any(issue.severity == "error" for issue in issues):
        status = "fail"
    elif issues:
        status = "review_required"
    else:
        status = "pass"
    return FrameValidationReport(status=status, issues=issues)
