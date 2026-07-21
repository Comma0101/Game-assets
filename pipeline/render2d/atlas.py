import math

from pydantic import BaseModel, ConfigDict, Field


class AtlasPlan(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    frame_width_px: int
    frame_height_px: int
    frame_count: int
    padding_px: int
    columns: int
    rows: int
    atlas_width_px: int
    atlas_height_px: int
    decoded_rgba_bytes: int


def plan_atlas(
    *,
    frame_width_px: int,
    frame_height_px: int,
    frame_count: int,
    padding_px: int = 4,
    columns: int | None = None,
) -> AtlasPlan:
    if frame_width_px <= 0 or frame_height_px <= 0 or frame_count <= 0:
        raise ValueError("frame dimensions and count must be positive")
    if padding_px < 1:
        raise ValueError("atlas padding must be positive")
    columns = columns or math.ceil(math.sqrt(frame_count))
    if columns <= 0:
        raise ValueError("atlas columns must be positive")
    rows = math.ceil(frame_count / columns)
    atlas_width = columns * (frame_width_px + 2 * padding_px)
    atlas_height = rows * (frame_height_px + 2 * padding_px)
    return AtlasPlan(
        frame_width_px=frame_width_px,
        frame_height_px=frame_height_px,
        frame_count=frame_count,
        padding_px=padding_px,
        columns=columns,
        rows=rows,
        atlas_width_px=atlas_width,
        atlas_height_px=atlas_height,
        decoded_rgba_bytes=atlas_width * atlas_height * 4,
    )
