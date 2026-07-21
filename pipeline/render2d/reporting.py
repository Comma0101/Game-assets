from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field, model_validator

from pipeline.assets.hashing import canonical_json_bytes


class AnimationPerformanceInput(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    source_frame_count: int = Field(gt=0)
    unique_frame_count: int = Field(gt=0)
    atlas_width_px: int = Field(gt=0)
    atlas_height_px: int = Field(gt=0)
    disk_size_bytes: int = Field(ge=0)
    duration_seconds: float = Field(gt=0)
    occupied_pixel_sum: int = Field(ge=0)
    frame_canvas_pixels: int = Field(gt=0)
    alpha_bbox: tuple[int, int, int, int]

    @model_validator(mode="after")
    def _valid_counts(self) -> "AnimationPerformanceInput":
        if self.unique_frame_count > self.source_frame_count:
            raise ValueError("unique_frame_count cannot exceed source_frame_count")
        maximum = self.source_frame_count * self.frame_canvas_pixels
        if self.occupied_pixel_sum > maximum:
            raise ValueError("occupied pixels cannot exceed total frame canvas pixels")
        return self


class AnimationPerformanceReport(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    source_frame_count: int
    unique_frame_count: int
    duplicate_frame_savings: int
    atlas_dimensions: tuple[int, int]
    decoded_rgba_bytes: int
    disk_size_bytes: int
    animation_duration_seconds: float
    average_frame_occupancy: float
    alpha_bbox: tuple[int, int, int, int]


def build_performance_report(
    metrics: AnimationPerformanceInput,
) -> AnimationPerformanceReport:
    return AnimationPerformanceReport(
        source_frame_count=metrics.source_frame_count,
        unique_frame_count=metrics.unique_frame_count,
        duplicate_frame_savings=(
            metrics.source_frame_count - metrics.unique_frame_count
        ),
        atlas_dimensions=(metrics.atlas_width_px, metrics.atlas_height_px),
        decoded_rgba_bytes=metrics.atlas_width_px * metrics.atlas_height_px * 4,
        disk_size_bytes=metrics.disk_size_bytes,
        animation_duration_seconds=metrics.duration_seconds,
        average_frame_occupancy=(
            metrics.occupied_pixel_sum
            / (metrics.source_frame_count * metrics.frame_canvas_pixels)
        ),
        alpha_bbox=metrics.alpha_bbox,
    )


def write_performance_report(
    report: AnimationPerformanceReport, path: Path
) -> Path:
    """Write an immutable, deterministic runtime performance report."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as output:
        output.write(canonical_json_bytes(report) + b"\n")
    return path
