import pytest

from pipeline.assets.models import RenderProfileSpec
from pipeline.render2d.profiles import (
    build_downsample_plan,
    profile_for_height,
    source_height_px,
)


def test_source_height_uses_configured_high_resolution_scale():
    profile = RenderProfileSpec(
        name="desktop_160", target_height_px=160, source_scale=4
    )

    assert source_height_px(profile) == 640
    plan = build_downsample_plan(profile)
    assert plan.source_height_px == 640
    assert plan.target_height_px == 160
    assert plan.filter == "lanczos"


def test_profile_lookup_uses_target_height_not_list_position():
    profiles = [
        RenderProfileSpec(name="large", target_height_px=280, source_scale=2),
        RenderProfileSpec(name="small", target_height_px=120, source_scale=4),
    ]

    assert profile_for_height(profiles, 120).name == "small"


def test_profile_lookup_rejects_missing_height():
    profiles = [
        RenderProfileSpec(name="desktop", target_height_px=200, source_scale=2)
    ]

    with pytest.raises(KeyError, match="no render profile"):
        profile_for_height(profiles, 160)
