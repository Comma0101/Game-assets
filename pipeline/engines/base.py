from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field, model_validator


class MeshInputView(BaseModel):
    """One semantically named mesh input; list position remains authoritative."""

    name: str
    path: Path


class MeshArtifact(BaseModel):
    """A provenance-bearing artifact associated with a mesh conversion result."""

    kind: str
    path: Path
    sha256: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class MeshRequest(BaseModel):
    views: list[Path] = Field(default_factory=list)
    named_views: list[MeshInputView] = Field(default_factory=list)
    out_path: Path
    options: dict[str, Any] = Field(default_factory=dict)
    provenance: dict[str, Any] = Field(default_factory=dict)

    @model_validator(mode="after")
    def _unique_named_views(self) -> "MeshRequest":
        names = [view.name for view in self.named_views]
        if len(names) != len(set(names)):
            raise ValueError("named mesh view names must be unique")
        return self

    @property
    def effective_views(self) -> list[Path]:
        if self.named_views:
            return [view.path for view in self.named_views]
        return list(self.views)


class MeshResult(BaseModel):
    mesh_path: Path
    artifacts: list[MeshArtifact] = Field(default_factory=list)
    provider_metadata: dict[str, Any] = Field(default_factory=dict)


class MeshEngineAdapter(ABC):
    name: str

    @abstractmethod
    def image_to_mesh(self, req: MeshRequest) -> MeshResult: ...
