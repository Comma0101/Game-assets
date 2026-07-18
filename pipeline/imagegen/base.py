from abc import ABC, abstractmethod
from pathlib import Path

from pydantic import BaseModel

from pipeline.brief import SpeciesBrief


class GenRequest(BaseModel):
    brief: SpeciesBrief
    refs: list[Path] = []
    out_dir: Path
    options: dict = {}


class GenResult(BaseModel):
    image_path: Path


class ImageGenAdapter(ABC):
    name: str

    @abstractmethod
    def generate(self, req: GenRequest) -> GenResult: ...
