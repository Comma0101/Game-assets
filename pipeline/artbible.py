import json
import re
from pathlib import Path

import yaml
from pydantic import BaseModel, field_validator

_HEX = re.compile(r"^#[0-9a-fA-F]{6}$")


class Palette(BaseModel):
    colors: list[str]

    @field_validator("colors")
    @classmethod
    def _valid_hex(cls, v: list[str]) -> list[str]:
        for c in v:
            if not _HEX.match(c):
                raise ValueError(f"invalid hex color: {c!r}")
        return v


class ArtBible(BaseModel):
    style: str
    proportions: str
    shading: str
    pose: str
    background: str
    views: list[str] = ["front", "side", "back"]
    palette: Palette


def load_art_bible(dir: Path) -> ArtBible:
    dir = Path(dir)
    bible_file = dir / "art-bible.yaml"
    palette_file = dir / "palette.json"
    if not bible_file.exists():
        raise FileNotFoundError(f"missing art bible: {bible_file}")
    if not palette_file.exists():
        raise FileNotFoundError(f"missing palette: {palette_file}")
    data = yaml.safe_load(bible_file.read_text()) or {}
    data["palette"] = json.loads(palette_file.read_text())
    return ArtBible(**data)
