from abc import ABC, abstractmethod
from pathlib import Path

from pydantic import BaseModel


class MeshRequest(BaseModel):
    views: list[Path]
    out_path: Path
    options: dict = {}


class MeshResult(BaseModel):
    mesh_path: Path


class MeshEngineAdapter(ABC):
    name: str

    @abstractmethod
    def image_to_mesh(self, req: MeshRequest) -> MeshResult: ...
