import re
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from pipeline.assets.hashing import canonical_json_bytes

_ANIMATION_NAME = re.compile(r"^[a-z0-9]+(?:_[a-z0-9]+)*$")


class FrameTiming(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    frame: str
    duration_ms: int = Field(gt=0)


class AnimationManifest(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: Literal[1] = 1
    name: str
    fps: int = Field(ge=12, le=24)
    loop: bool
    frame_count: int = Field(gt=0)
    unique_frame_count: int = Field(gt=0)
    anchor: tuple[float, float] = (0.5, 1.0)
    interruptible: bool = True
    attention_level: Literal["low", "medium", "high"] = "low"
    atlas: str | None = None
    frames_directory: str | None = None
    alpha_mode: Literal["straight"] = "straight"
    source_action: str
    frame_timings: list[FrameTiming] = Field(default_factory=list)

    @field_validator("name")
    @classmethod
    def _valid_name(cls, value: str) -> str:
        if not _ANIMATION_NAME.fullmatch(value):
            raise ValueError("animation name must be lowercase snake_case")
        return value

    @field_validator("anchor")
    @classmethod
    def _valid_anchor(cls, value: tuple[float, float]) -> tuple[float, float]:
        if any(coordinate < 0 or coordinate > 1 for coordinate in value):
            raise ValueError("anchor coordinates must be normalized")
        return value

    @model_validator(mode="after")
    def _valid_frames(self) -> "AnimationManifest":
        if self.unique_frame_count > self.frame_count:
            raise ValueError("unique_frame_count cannot exceed frame_count")
        if self.frame_timings and len(self.frame_timings) != self.frame_count:
            raise ValueError("frame_timings length must match frame_count")
        if self.frames_directory is None and self.atlas is None:
            raise ValueError("animation requires frames_directory or atlas")
        return self

    @property
    def duration_seconds(self) -> float:
        if self.frame_timings:
            return sum(frame.duration_ms for frame in self.frame_timings) / 1000
        return self.frame_count / self.fps


def write_animation_manifest(manifest: AnimationManifest, path: Path) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as output:
        output.write(canonical_json_bytes(manifest) + b"\n")
    return path


def load_animation_manifest(path: Path) -> AnimationManifest:
    return AnimationManifest.model_validate_json(Path(path).read_text())
