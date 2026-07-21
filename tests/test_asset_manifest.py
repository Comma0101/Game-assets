from pathlib import Path

import pytest

from pipeline.assets.manifest import load_asset_manifest
from pipeline.assets.models import (
    AssetBrief,
    AssetManifest,
    AnimationPlanSpec,
    FaceProductionSpec,
    FixedCameraSpec,
    ComponentSpec,
    Prerendered2DSpec,
    ProportionConstraint,
    RenderProfileSpec,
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
    assert loaded.manifest.delivery_mode == "prerendered_2d"
    assert loaded.manifest.source_mode == "blender_3d_animation"
    assert loaded.manifest.secondary_outputs == ["glb_prototype"]
    assert loaded.manifest.proportions.status == "pending_art_lock"
    assert loaded.manifest.proportions.target_head_ratio is None
    assert loaded.manifest.proportions.allowed_range is None
    assert loaded.manifest.proportions.maturity_constraint == "adult"
    assert [
        profile.target_height_px
        for profile in loaded.manifest.prerendered_2d.render_profiles
    ] == [120, 160, 200, 240, 280]
    assert all(
        profile.source_scale in {2, 4}
        for profile in loaded.manifest.prerendered_2d.render_profiles
    )
    assert loaded.manifest.prerendered_2d.face.methods == [
        "minimal_3d_controls",
        "texture_material_states",
        "post_render_2d_overlays",
    ]
    assert [
        animation.name for animation in loaded.manifest.prerendered_2d.animations
    ] == [
        "idle_observing",
        "signal_reading",
        "picked_up_and_released",
        "edge_sitting",
        "focus_loop",
        "sleep_loop",
        "welcome_back",
        "completion_ritual",
    ]
    assert [
        animation.milestone for animation in loaded.manifest.prerendered_2d.animations
    ] == [1, 1, 1, 2, 2, 2, 2, 2]


def _prerendered_spec(**overrides):
    values = {
        "camera": FixedCameraSpec(
            status="pending_art_lock",
            view_label="slight_three_quarter",
            lighting_profile="velvet_desktop_soft",
        ),
        "render_profiles": [
            RenderProfileSpec(name="desktop_160", target_height_px=160, source_scale=2),
            RenderProfileSpec(name="desktop_280", target_height_px=280, source_scale=2),
        ],
        "face": FaceProductionSpec(
            methods=["minimal_3d_controls", "post_render_2d_overlays"]
        ),
        "animations": [
            AnimationPlanSpec(
                name="idle_observing",
                milestone=1,
                fps=18,
                loop=True,
                duration_range_seconds=(6.0, 15.0),
                source_action="VEL_IDLE_Observing",
            )
        ],
    }
    values.update(overrides)
    return Prerendered2DSpec(**values)


def test_prerendered_delivery_requires_render_spec():
    with pytest.raises(ValueError, match="prerendered_2d spec"):
        _manifest(delivery_mode="prerendered_2d")


def test_generic_manifest_supports_prerendered_and_optional_glb():
    manifest = _manifest(
        delivery_mode="prerendered_2d",
        source_mode="blender_3d_animation",
        secondary_outputs=["glb_prototype"],
        prerendered_2d=_prerendered_spec(),
    )

    assert manifest.delivery_mode == "prerendered_2d"
    assert manifest.source_mode == "blender_3d_animation"
    assert manifest.secondary_outputs == ["glb_prototype"]
    assert manifest.prerendered_2d.camera.projection == "orthographic"
    assert manifest.prerendered_2d.camera.transparent_background is True


def test_render_profiles_reject_duplicate_target_heights():
    with pytest.raises(ValueError, match="target heights must be unique"):
        _prerendered_spec(
            render_profiles=[
                RenderProfileSpec(name="one", target_height_px=160, source_scale=2),
                RenderProfileSpec(name="two", target_height_px=160, source_scale=4),
            ]
        )


def test_pending_art_lock_does_not_require_numeric_ratio():
    constraint = ProportionConstraint(
        status="pending_art_lock",
        provenance_label="B — 3.0 heads",
        target_head_ratio=None,
        allowed_range=None,
        measurement_method="total_height_divided_by_crown_to_chin",
        maturity_constraint="adult",
        approved_reference=None,
        discrepancy="3.0 was a possible readability idea, not final art lock",
    )

    assert constraint.status == "pending_art_lock"
    assert constraint.target_head_ratio is None
    assert constraint.allowed_range is None


def test_approved_art_lock_requires_numeric_target_and_reference():
    with pytest.raises(ValueError, match="approved proportion"):
        ProportionConstraint(
            status="approved",
            provenance_label="locked",
            target_head_ratio=None,
            allowed_range=None,
            measurement_method="total_height_divided_by_crown_to_chin",
            maturity_constraint="adult",
            approved_reference=None,
        )
