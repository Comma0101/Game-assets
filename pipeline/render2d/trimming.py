from pydantic import BaseModel, ConfigDict, Field


class AlphaBounds(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    x: int = Field(ge=0)
    y: int = Field(ge=0)
    width: int = Field(gt=0)
    height: int = Field(gt=0)


def stable_union_bounds(
    bounds: list[AlphaBounds],
    *,
    canvas_width: int,
    canvas_height: int,
    padding_px: int = 0,
) -> AlphaBounds:
    if not bounds:
        raise ValueError("at least one alpha bound is required")
    if canvas_width <= 0 or canvas_height <= 0 or padding_px < 0:
        raise ValueError("canvas dimensions and padding must be valid")
    left = max(0, min(bound.x for bound in bounds) - padding_px)
    top = max(0, min(bound.y for bound in bounds) - padding_px)
    right = min(
        canvas_width,
        max(bound.x + bound.width for bound in bounds) + padding_px,
    )
    bottom = min(
        canvas_height,
        max(bound.y + bound.height for bound in bounds) + padding_px,
    )
    return AlphaBounds(x=left, y=top, width=right - left, height=bottom - top)
