from pydantic import BaseModel, ConfigDict

from pipeline.assets.models import RenderProfileSpec


class DownsamplePlan(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    profile_name: str
    source_height_px: int
    target_height_px: int
    filter: str


def source_height_px(profile: RenderProfileSpec) -> int:
    return profile.target_height_px * profile.source_scale


def build_downsample_plan(profile: RenderProfileSpec) -> DownsamplePlan:
    source_height = source_height_px(profile)
    if source_height <= profile.target_height_px:
        raise ValueError("source render must be larger than the target render")
    return DownsamplePlan(
        profile_name=profile.name,
        source_height_px=source_height,
        target_height_px=profile.target_height_px,
        filter=profile.downsample_filter,
    )


def profile_for_height(
    profiles: list[RenderProfileSpec], target_height_px: int
) -> RenderProfileSpec:
    for profile in profiles:
        if profile.target_height_px == target_height_px:
            return profile
    raise KeyError(f"no render profile for target height {target_height_px}px")
