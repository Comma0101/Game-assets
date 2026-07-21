import pytest

from pipeline.render2d.reporting import (
    AnimationPerformanceInput,
    build_performance_report,
)


def test_performance_report_calculates_runtime_and_storage_metrics():
    report = build_performance_report(
        AnimationPerformanceInput(
            source_frame_count=144,
            unique_frame_count=120,
            atlas_width_px=2048,
            atlas_height_px=2048,
            disk_size_bytes=1_500_000,
            duration_seconds=8.0,
            occupied_pixel_sum=4_000_000,
            frame_canvas_pixels=50_000,
            alpha_bbox=(10, 20, 180, 260),
        )
    )

    assert report.decoded_rgba_bytes == 2048 * 2048 * 4
    assert report.duplicate_frame_savings == 24
    assert report.average_frame_occupancy == pytest.approx(4_000_000 / (144 * 50_000))
    assert report.animation_duration_seconds == 8.0
    assert report.alpha_bbox == (10, 20, 180, 260)


def test_unique_frame_count_cannot_exceed_source_count():
    with pytest.raises(ValueError, match="unique_frame_count"):
        AnimationPerformanceInput(
            source_frame_count=10,
            unique_frame_count=11,
            atlas_width_px=512,
            atlas_height_px=512,
            disk_size_bytes=100,
            duration_seconds=1.0,
            occupied_pixel_sum=100,
            frame_canvas_pixels=100,
            alpha_bbox=(0, 0, 10, 10),
        )
