from dataclasses import dataclass
from pathlib import Path

import yaml

from pipeline.assets.models import AssetManifest


@dataclass(frozen=True)
class LoadedAssetManifest:
    manifest: AssetManifest
    path: Path
    root: Path


def load_asset_manifest(path: Path) -> LoadedAssetManifest:
    """Load and validate an asset manifest without resolving external inputs."""

    resolved_path = Path(path).resolve()
    if not resolved_path.exists():
        raise FileNotFoundError(f"missing asset manifest: {resolved_path}")
    data = yaml.safe_load(resolved_path.read_text())
    if not isinstance(data, dict):
        raise ValueError(f"empty asset manifest: {resolved_path}")
    manifest = AssetManifest.model_validate(data)
    return LoadedAssetManifest(
        manifest=manifest,
        path=resolved_path,
        root=resolved_path.parent,
    )
