import json

import pytest

from pipeline.assets.hashing import sha256_file
from pipeline.assets.manifest import load_asset_manifest
from pipeline.providers.base import PackageRequest
from pipeline.registry import get_provider_preparer

PROVIDERS = ("meshy", "tripo", "rodin", "trellis")


def _package_fixture(tmp_path, *, missing: str | None = None, bad_hash: bool = False):
    source_root = tmp_path / "input"
    source_root.mkdir()
    views = ["front", "left", "back", "front_three_quarter"]
    for name in views:
        if name != missing:
            (source_root / f"{name}.png").write_bytes(f"real-{name}".encode())
    (source_root / "clay.png").write_bytes(b"diagnostic-only")
    declared_hash = "0" * 64 if bad_hash else None
    hash_yaml = f', sha256: "{declared_hash}"' if declared_hash else ""
    manifest_path = tmp_path / "asset.yaml"
    manifest_path.write_text(
        f"""\
schema_version: 1
asset_id: hero
display_name: Hero
version: 1.0.0
source_state: validated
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
    input_layout: named_views
    views:
      - {{name: front, source: front.png, role: primary, provider_tag: front{hash_yaml}}}
      - {{name: left, source: left.png, role: primary, provider_tag: left}}
      - {{name: back, source: back.png, role: primary, provider_tag: back}}
      - {{name: front_three_quarter, source: front_three_quarter.png, role: primary, provider_tag: front-left three-quarter}}
      - {{name: clay, source: clay.png, role: diagnostic}}
"""
    )
    return load_asset_manifest(manifest_path), source_root


@pytest.mark.parametrize("provider", PROVIDERS)
def test_manual_package_is_deterministic_and_preserves_input_bytes(tmp_path, provider):
    loaded, source_root = _package_fixture(tmp_path)
    request = PackageRequest(
        manifest=loaded,
        component_id="base",
        source_root=source_root,
        output_root=tmp_path / "packages",
    )
    preparer = get_provider_preparer(provider)

    first = preparer.prepare(request)
    first_manifest_bytes = first.manifest_path.read_bytes()
    second = preparer.prepare(request)
    package = json.loads(first.manifest_path.read_text())

    assert second.package_id == first.package_id
    assert second.manifest_path.read_bytes() == first_manifest_bytes
    assert package["mode"] == "manual_upload"
    assert package["provider"] == provider
    assert package["contains_provider_output"] is False
    assert [item["semantic_name"] for item in package["inputs"]] == [
        "front",
        "left",
        "back",
        "front_three_quarter",
    ]
    assert [item["semantic_name"] for item in package["excluded_views"]] == ["clay"]
    for item in package["inputs"]:
        packaged = first.package_dir / item["packaged_filename"]
        source = source_root / item["source"]
        assert packaged.read_bytes() == source.read_bytes()
        assert item["sha256"] == sha256_file(source)


def test_rodin_package_carries_explicit_direction_tags(tmp_path):
    loaded, source_root = _package_fixture(tmp_path)

    result = get_provider_preparer("rodin").prepare(
        PackageRequest(
            manifest=loaded,
            component_id="base",
            source_root=source_root,
            output_root=tmp_path / "packages",
        )
    )
    package = json.loads(result.manifest_path.read_text())

    assert [item["provider_tag"] for item in package["inputs"]] == [
        "front",
        "left",
        "back",
        "front-left three-quarter",
    ]


def test_missing_input_fails_without_complete_package(tmp_path):
    loaded, source_root = _package_fixture(tmp_path, missing="back")
    output_root = tmp_path / "packages"

    with pytest.raises(FileNotFoundError, match="back.png"):
        get_provider_preparer("meshy").prepare(
            PackageRequest(
                manifest=loaded,
                component_id="base",
                source_root=source_root,
                output_root=output_root,
            )
        )

    assert not list(output_root.glob("meshy/package-*"))


def test_declared_hash_mismatch_fails_without_package(tmp_path):
    loaded, source_root = _package_fixture(tmp_path, bad_hash=True)

    with pytest.raises(ValueError, match="declared sha256 mismatch"):
        get_provider_preparer("tripo").prepare(
            PackageRequest(
                manifest=loaded,
                component_id="base",
                source_root=source_root,
                output_root=tmp_path / "packages",
            )
        )


def test_component_without_primary_views_cannot_make_upload_package(tmp_path):
    loaded, source_root = _package_fixture(tmp_path)
    data = loaded.manifest.model_copy(
        update={
            "components": {
                "hair": loaded.manifest.components["base"].model_copy(
                    update={
                        "views": [
                            loaded.manifest.components["base"].views[-1].model_copy(
                                update={"role": "diagnostic"}
                            )
                        ]
                    }
                )
            }
        }
    )
    loaded = loaded.__class__(manifest=data, path=loaded.path, root=loaded.root)

    with pytest.raises(ValueError, match="no primary named views"):
        get_provider_preparer("trellis").prepare(
            PackageRequest(
                manifest=loaded,
                component_id="hair",
                source_root=source_root,
                output_root=tmp_path / "packages",
            )
        )


@pytest.mark.parametrize("mutation", ["delete_instructions", "edit_instructions", "add_output"])
def test_existing_package_verification_rejects_any_directory_tampering(
    tmp_path, mutation
):
    loaded, source_root = _package_fixture(tmp_path)
    request = PackageRequest(
        manifest=loaded,
        component_id="base",
        source_root=source_root,
        output_root=tmp_path / "packages",
    )
    preparer = get_provider_preparer("meshy")
    result = preparer.prepare(request)
    instructions = result.package_dir / "UPLOAD_INSTRUCTIONS.md"
    if mutation == "delete_instructions":
        instructions.unlink()
    elif mutation == "edit_instructions":
        instructions.write_text("tampered")
    else:
        (result.package_dir / "provider-output.glb").write_bytes(b"not-an-input")

    with pytest.raises(FileExistsError, match="existing package"):
        preparer.prepare(request)
