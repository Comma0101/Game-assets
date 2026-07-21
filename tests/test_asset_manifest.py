from pathlib import Path

import pytest

from pipeline.assets.manifest import load_asset_manifest
from pipeline.assets.models import (
    AssetBrief,
    AssetManifest,
    ComponentSpec,
    ProportionConstraint,
)


def _proportions(**overrides) -> ProportionConstraint:
    values = {
        "provenance_label": "B — 3.0 heads",
        "target_head_ratio": 3.0,
        "allowed_range": (2.95, 3.10),
        "measurement_method": "total_height_divided_by_crown_to_chin",
        "maturity_constraint": "adult",
        "approved_reference": "external://approved.png",
        "discrepancy": "The approved silhouette visually reads taller.",
    }
    values.update(overrides)
    return ProportionConstraint(**values)


def _manifest(**overrides) -> AssetManifest:
    values = {
        "asset_id": "velvet-signal",
        "display_name": "Velvet Signal Companion",
        "version": "1.0.0",
        "brief": AssetBrief(identity="mature adult signal operative"),
        "proportions": _proportions(),
        "components": {"base": ComponentSpec(version="1.0.0")},
    }
    values.update(overrides)
    return AssetManifest(**values)


def test_proportion_target_must_be_inside_range():
    with pytest.raises(ValueError, match="target_head_ratio"):
        _proportions(allowed_range=(3.1, 3.2))


def test_proportion_range_must_be_ascending():
    with pytest.raises(ValueError, match="allowed_range"):
        _proportions(allowed_range=(3.1, 2.95))


def test_proportion_conflict_cannot_enable_auto_rescale():
    with pytest.raises(ValueError, match="auto_rescale_on_conflict"):
        _proportions(auto_rescale_on_conflict=True)


def test_manifest_rejects_non_slug_asset_id():
    with pytest.raises(ValueError, match="asset_id"):
        _manifest(asset_id="Velvet Signal")


def test_manifest_rejects_unknown_component_dependency():
    with pytest.raises(ValueError, match="unknown component"):
        _manifest(
            components={
                "coat": ComponentSpec(version="1.0.0", dependencies=["missing"])
            }
        )


def test_manifest_rejects_component_dependency_cycle():
    with pytest.raises(ValueError, match="dependency cycle"):
        _manifest(
            components={
                "base": ComponentSpec(version="1.0.0", dependencies=["coat"]),
                "coat": ComponentSpec(version="1.0.0", dependencies=["base"]),
            }
        )


def test_load_asset_manifest_records_manifest_root(tmp_path):
    path = tmp_path / "assets" / "hero" / "asset.yaml"
    path.parent.mkdir(parents=True)
    path.write_text(
        """\
schema_version: 1
asset_id: hero
display_name: Hero
version: 1.0.0
brief:
  identity: adult hero
proportions:
  provenance_label: B
  target_head_ratio: 3.0
  allowed_range: [2.95, 3.10]
  measurement_method: total_height_divided_by_crown_to_chin
  maturity_constraint: adult
  approved_reference: external://approved.png
components:
  base:
    version: 1.0.0
"""
    )

    loaded = load_asset_manifest(path)

    assert loaded.path == path.resolve()
    assert loaded.root == path.parent.resolve()
    assert loaded.manifest.asset_id == "hero"


def test_load_asset_manifest_rejects_empty_yaml(tmp_path):
    path = tmp_path / "asset.yaml"
    path.write_text("")

    with pytest.raises(ValueError, match="empty asset manifest"):
        load_asset_manifest(path)


def test_repository_velvet_template_loads():
    path = Path(__file__).parents[1] / "assets" / "velvet-signal" / "asset.yaml"

    loaded = load_asset_manifest(path)

    assert loaded.manifest.asset_id == "velvet-signal"
    assert set(loaded.manifest.components) == {
        "base",
        "hair",
        "coat",
        "accessories",
        "communicator",
    }
    assert loaded.manifest.proportions.target_head_ratio == 3.0
    assert loaded.manifest.proportions.maturity_constraint == "adult"
