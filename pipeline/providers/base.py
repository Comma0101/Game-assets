from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path

from pipeline.assets.manifest import LoadedAssetManifest


@dataclass(frozen=True)
class PackageRequest:
    manifest: LoadedAssetManifest
    component_id: str
    source_root: Path
    output_root: Path


@dataclass(frozen=True)
class PackageResult:
    package_id: str
    package_dir: Path
    manifest_path: Path


class ProviderPackagePreparer(ABC):
    name: str

    @abstractmethod
    def prepare(self, request: PackageRequest) -> PackageResult: ...
