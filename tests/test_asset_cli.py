from pathlib import Path

from typer.testing import CliRunner

from pipeline.cli import app

runner = CliRunner()


def _velvet_manifest() -> Path:
    return Path(__file__).parents[1] / "assets" / "velvet-signal" / "asset.yaml"


def test_top_level_keeps_legacy_commands_and_adds_asset_group():
    result = runner.invoke(app, ["--help"])

    assert result.exit_code == 0, result.output
    for command in ("generate", "approve", "convert", "asset"):
        assert command in result.output


def test_asset_validate_reports_manifest_identity():
    result = runner.invoke(
        app, ["asset", "validate", "--manifest", str(_velvet_manifest())]
    )

    assert result.exit_code == 0, result.output
    assert "valid velvet-signal 1.0.0" in result.output


def test_asset_views_prints_semantic_manifest_order():
    result = runner.invoke(
        app,
        ["asset", "views", "base", "--manifest", str(_velvet_manifest())],
    )

    assert result.exit_code == 0, result.output
    names = [line.split("\t", 1)[0] for line in result.output.strip().splitlines()]
    assert names[:4] == ["front", "left", "back", "front_three_quarter"]


def _write_materialized_manifest(tmp_path: Path) -> tuple[Path, Path]:
    source_root = tmp_path / "input"
    source_root.mkdir()
    (source_root / "front.png").write_bytes(b"real-reference-bytes")
    manifest = tmp_path / "asset.yaml"
    manifest.write_text(
        """\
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
      - {name: front, source: front.png, role: primary}
"""
    )
    return manifest, source_root


def test_asset_approve_creates_immutable_hash_bound_record(tmp_path):
    manifest, source_root = _write_materialized_manifest(tmp_path)

    result = runner.invoke(
        app,
        [
            "asset",
            "approve",
            "base",
            "--kind",
            "AI3D_INPUT_APPROVED",
            "--approved-by",
            "human:test",
            "--manifest",
            str(manifest),
            "--source-root",
            str(source_root),
        ],
    )

    assert result.exit_code == 0, result.output
    record_path = Path(result.output.strip())
    assert record_path.exists()
    assert record_path.parent == tmp_path / "approvals" / "records"


def test_asset_reconcile_writes_invalidation_without_editing_approval(tmp_path):
    manifest, source_root = _write_materialized_manifest(tmp_path)
    approved = runner.invoke(
        app,
        [
            "asset",
            "approve",
            "base",
            "--kind",
            "AI3D_INPUT_APPROVED",
            "--approved-by",
            "human:test",
            "--manifest",
            str(manifest),
            "--source-root",
            str(source_root),
        ],
    )
    record_path = Path(approved.output.strip())
    original = record_path.read_bytes()
    (source_root / "front.png").write_bytes(b"changed-reference-bytes")

    result = runner.invoke(
        app,
        [
            "asset",
            "reconcile",
            str(record_path),
            "--manifest",
            str(manifest),
            "--source-root",
            str(source_root),
            "--invalidated-by",
            "pipeline:test",
        ],
    )

    assert result.exit_code == 0, result.output
    event_path = Path(result.output.strip())
    assert event_path.exists()
    assert event_path.parent == tmp_path / "approvals" / "invalidations"
    assert record_path.read_bytes() == original


def test_asset_approve_requires_upstream_component_approvals(tmp_path):
    manifest, source_root = _write_materialized_manifest(tmp_path)
    with manifest.open("a") as output:
        output.write(
            """\
  coat:
    version: 1.0.0
    dependencies: [base]
    input_layout: named_views
    views:
      - {name: front, source: front.png, role: primary}
"""
        )

    result = runner.invoke(
        app,
        [
            "asset",
            "approve",
            "coat",
            "--kind",
            "COMPONENT_APPROVED",
            "--approved-by",
            "human:test",
            "--manifest",
            str(manifest),
            "--source-root",
            str(source_root),
        ],
    )

    assert result.exit_code != 0
    assert "requires active approvals for dependencies: base" in result.output


def test_asset_approval_status_derives_active_from_current_hashes(tmp_path):
    manifest, source_root = _write_materialized_manifest(tmp_path)
    approved = runner.invoke(
        app,
        [
            "asset",
            "approve",
            "base",
            "--kind",
            "AI3D_INPUT_APPROVED",
            "--approved-by",
            "human:test",
            "--manifest",
            str(manifest),
            "--source-root",
            str(source_root),
        ],
    )
    record_path = Path(approved.output.strip())

    status = runner.invoke(
        app,
        [
            "asset",
            "approval-status",
            str(record_path),
            "--manifest",
            str(manifest),
            "--source-root",
            str(source_root),
        ],
    )

    assert status.exit_code == 0, status.output
    assert status.output.strip() == "active"


def test_dependent_approval_status_resolves_upstream_records(tmp_path):
    manifest, source_root = _write_materialized_manifest(tmp_path)
    with manifest.open("a") as output:
        output.write(
            """\
  coat:
    version: 1.0.0
    dependencies: [base]
    input_layout: named_views
    views:
      - {name: front, source: front.png, role: primary}
"""
        )
    base = runner.invoke(
        app,
        [
            "asset", "approve", "base",
            "--kind", "COMPONENT_APPROVED",
            "--approved-by", "human:test",
            "--manifest", str(manifest),
            "--source-root", str(source_root),
        ],
    )
    base_path = Path(base.output.strip())
    coat = runner.invoke(
        app,
        [
            "asset", "approve", "coat",
            "--kind", "COMPONENT_APPROVED",
            "--approved-by", "human:test",
            "--manifest", str(manifest),
            "--source-root", str(source_root),
            "--upstream-approval", str(base_path),
        ],
    )
    assert coat.exit_code == 0, coat.output

    status = runner.invoke(
        app,
        [
            "asset", "approval-status", coat.output.strip(),
            "--manifest", str(manifest),
            "--source-root", str(source_root),
        ],
    )

    assert status.exit_code == 0, status.output
    assert status.output.strip() == "active"


def test_reconcile_records_a_deleted_source_as_hash_invalidation(tmp_path):
    manifest, source_root = _write_materialized_manifest(tmp_path)
    approved = runner.invoke(
        app,
        [
            "asset", "approve", "base",
            "--kind", "AI3D_INPUT_APPROVED",
            "--approved-by", "human:test",
            "--manifest", str(manifest),
            "--source-root", str(source_root),
        ],
    )
    record_path = Path(approved.output.strip())
    (source_root / "front.png").unlink()

    result = runner.invoke(
        app,
        [
            "asset", "reconcile", str(record_path),
            "--manifest", str(manifest),
            "--source-root", str(source_root),
            "--invalidated-by", "pipeline:test",
        ],
    )

    assert result.exit_code == 0, result.output
    event = Path(result.output.strip()).read_text()
    assert '"dependency":"view:base:front"' in event
    assert '"observed_sha256":null' in event


def test_asset_package_prepares_manual_inputs_only(tmp_path):
    manifest, source_root = _write_materialized_manifest(tmp_path)

    result = runner.invoke(
        app,
        [
            "asset", "package", "base",
            "--provider", "meshy",
            "--manifest", str(manifest),
            "--source-root", str(source_root),
            "--output", str(tmp_path / "packages"),
        ],
    )

    assert result.exit_code == 0, result.output
    package_manifest = Path(result.output.strip())
    assert package_manifest.name == "package.json"
    assert '"contains_provider_output":false' in package_manifest.read_text()
