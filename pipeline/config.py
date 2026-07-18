from pathlib import Path

import yaml
from pydantic import BaseModel


class Config(BaseModel):
    root: Path
    imagegen_engine: str = "fake"
    mesh_engine: str = "fake"
    art_bible_dir: Path = Path("art-bible")
    species_dir: Path = Path("species")
    views: int = 3

    @property
    def art_bible_path(self) -> Path:
        return self.root / self.art_bible_dir

    @property
    def species_path(self) -> Path:
        return self.root / self.species_dir


def load_config(path: Path) -> Config:
    path = Path(path)
    data = {}
    if path.exists():
        data = yaml.safe_load(path.read_text()) or {}
    data["root"] = path.parent
    return Config(**data)
