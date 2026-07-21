"""Manifest-driven generic asset pipeline contracts."""

from pipeline.assets.manifest import LoadedAssetManifest, load_asset_manifest
from pipeline.assets.models import (
    AssetBrief,
    AssetManifest,
    ComponentSpec,
    NamedView,
    ProportionConstraint,
    SheetSlice,
)

__all__ = [
    "AssetBrief",
    "AssetManifest",
    "ComponentSpec",
    "LoadedAssetManifest",
    "NamedView",
    "ProportionConstraint",
    "SheetSlice",
    "load_asset_manifest",
]
