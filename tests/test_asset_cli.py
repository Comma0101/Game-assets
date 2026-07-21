import json
from pathlib import Path

from typer.testing import CliRunner

from pipeline.assets.approvals import load_approval_record
from pipeline.cli import app
from pipeline.render2d.manifests import AnimationManifest, write_animation_manifest

runner = CliRunner()


def _velvet_manifest() -> Path:
    return Path(__file__).parents[1] / "assets" / "velvet-signal" / "asset.yaml"


def test_top_level_keeps_legacy_commands_and_adds_asset_group():
    result = runner.invoke(app, ["--help"])

    assert result.exit_code == 0, result.output
    for command in ("generate", "approve", "convert", "asset"):
        assert command in result.output


def test_asset_render2d_group_exposes_validation_and_reporting_commands():
    result = runner.invoke(app, ["asset", "render2d", "--help"])

    assert result.exit_code == 0, result.output
    assert "validate-manifest" in result.output
    assert "validate-frames" in result.output
    assert "performance-report" in result.output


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
  rejection_criteria:
    - juvenile identity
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


def test_asset_approve_inputs_creates_asset_wide_gate_bound_to_all_sources(tmp_path):
    manifest, source_root = _write_materialized_manifest(tmp_path)
    (source_root / "coat.png").write_bytes(b"real-coat-reference")
    with manifest.open("a") as output:
        output.write(
            """\
  coat:
    version: 1.0.0
    input_layout: named_views
    views:
      - {name: front, source: coat.png, role: primary}
"""
        )

    result = runner.invoke(
        app,
        [
            "asset", "approve-inputs",
            "--approved-by", "human:test",
            "--manifest", str(manifest),
            "--source-root", str(source_root),
            "--evidence", "external://input-validation.json",
        ],
    )

    assert result.exit_code == 0, result.output
    record = load_approval_record(Path(result.output.strip()))
    assert record.component_id is None
    assert record.subject_version == "1.0.0"
    assert record.kind == "AI3D_INPUT_APPROVED"
    assert set(record.dependency_hashes) == {
        "view:base:front",
        "view:coat:front",
    }
    assert record.evidence == ["external://input-validation.json"]


def test_asset_wide_input_gate_status_and_reconciliation_follow_source_hashes(
    tmp_path,
):
    manifest, source_root = _write_materialized_manifest(tmp_path)
    approved = runner.invoke(
        app,
        [
            "asset", "approve-inputs",
            "--approved-by", "human:test",
            "--manifest", str(manifest),
            "--source-root", str(source_root),
        ],
    )
    assert approved.exit_code == 0, approved.output
    record_path = Path(approved.output.strip())

    active = runner.invoke(
        app,
        [
            "asset", "approval-status", str(record_path),
            "--manifest", str(manifest),
            "--source-root", str(source_root),
        ],
    )
    assert active.exit_code == 0, active.output
    assert active.output.strip() == "active"

    (source_root / "front.png").write_bytes(b"changed-input")
    reconciled = runner.invoke(
        app,
        [
            "asset", "reconcile", str(record_path),
            "--manifest", str(manifest),
            "--source-root", str(source_root),
            "--invalidated-by", "pipeline:test",
        ],
    )

    assert reconciled.exit_code == 0, reconciled.output
    event = json.loads(Path(reconciled.output.strip()).read_text())
    assert event["approval_id"] == load_approval_record(record_path).record_id
    assert event["causes"][0]["dependency"] == "view:base:front"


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


def test_asset_reconcile_keeps_manually_invalidated_record_inactive(tmp_path):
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
    invalidated = runner.invoke(
        app,
        [
            "asset", "invalidate", str(record_path),
            "--reason", "manual review revoked approval",
            "--invalidated-by", "human:test",
        ],
    )
    assert invalidated.exit_code == 0, invalidated.output

    reconciled = runner.invoke(
        app,
        [
            "asset", "reconcile", str(record_path),
            "--manifest", str(manifest),
            "--source-root", str(source_root),
            "--invalidated-by", "pipeline:test",
        ],
    )

    assert reconciled.exit_code == 0, reconciled.output
    assert reconciled.output.splitlines()[0] == "inactive"
    assert "manual review revoked approval" in reconciled.output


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


def test_asset_candidate_ingest_scorecard_and_validation_cli(tmp_path):
    manifest, _ = _write_materialized_manifest(tmp_path)
    package = tmp_path / "package.json"
    package.write_text(
        """{"asset_id":"hero","asset_version":"1.0.0","component_id":"base","component_version":"1.0.0","contains_provider_output":false,"mode":"manual_upload","package_id":"package-test","provider":"meshy","schema_version":1}\n"""
    )
    download = tmp_path / "provider.glb"
    download.write_bytes(b"glTF-real-provider-download")

    ingested = runner.invoke(
        app,
        [
            "asset", "ingest-candidate", str(download),
            "--provider", "meshy",
            "--package", str(package),
            "--output", str(tmp_path / "candidates"),
        ],
    )
    assert ingested.exit_code == 0, ingested.output
    candidate_json = Path(ingested.output.strip())

    initialized = runner.invoke(
        app,
        [
            "asset", "init-scorecard", str(candidate_json),
            "--manifest", str(manifest),
        ],
    )
    assert initialized.exit_code == 0, initialized.output
    scorecard_json = Path(initialized.output.strip())
    assert json.loads(scorecard_json.read_text())["rejection_criteria"] == {
        "juvenile identity": None
    }

    validated = runner.invoke(
        app,
        [
            "asset", "validate-candidate", str(candidate_json),
            "--scorecard", str(scorecard_json),
            "--manifest", str(manifest),
        ],
    )
    assert validated.exit_code == 0, validated.output
    assert "review_required" in validated.output
    assert "blender_validation_pending" in validated.output


def test_asset_validate_references_writes_source_bound_report(tmp_path):
    manifest, source_root = _write_materialized_manifest(tmp_path)
    output = tmp_path / "reference-validation.json"

    result = runner.invoke(
        app,
        [
            "asset", "validate-references",
            "--manifest", str(manifest),
            "--source-root", str(source_root),
            "--measured-head-ratio", "3.4",
            "--maturity-assessment", "adult",
            "--output", str(output),
        ],
    )

    assert result.exit_code == 0, result.output
    report = json.loads(output.read_text())
    assert report["status"] == "review_required"
    assert "view:base:front" in report["source_hashes"]


def _good_frame_metrics():
    return {
        "target_height_px": 200,
        "face_readable": True,
        "blink_readable": True,
        "gaze_readable": True,
        "mature_identity_preserved": True,
        "anchor_max_drift_px": 0.5,
        "size_max_delta_ratio": 0.01,
        "silhouette_flicker_score": 0.01,
        "facial_flicker_score": 0.01,
        "hair_flicker_score": 0.01,
        "texture_crawl_score": 0.01,
        "loop_seam_score": 0.01,
        "transition_seam_score": 0.01,
        "alpha_halo_on_light": False,
        "alpha_halo_on_dark": False,
        "background_contamination_pixels": 0,
        "cropped_accessories": False,
        "feet_max_drift_px": 0.5,
        "empty_canvas_ratio": 0.4,
        "atlas_padding_px": 4,
        "constant_attention_required": False,
    }


def test_asset_render2d_validates_runtime_manifest_and_frame_evidence(tmp_path):
    animation_path = write_animation_manifest(
        AnimationManifest(
            name="idle_observing",
            fps=18,
            loop=True,
            frame_count=144,
            unique_frame_count=120,
            atlas="atlas.png",
            frames_directory="frames",
            source_action="VEL_IDLE_Observing",
        ),
        tmp_path / "animation.json",
    )
    animation = runner.invoke(
        app, ["asset", "render2d", "validate-manifest", str(animation_path)]
    )
    assert animation.exit_code == 0, animation.output
    assert "valid idle_observing" in animation.output

    metrics = tmp_path / "metrics.json"
    metrics.write_text(json.dumps(_good_frame_metrics()))
    frames = runner.invoke(
        app, ["asset", "render2d", "validate-frames", str(metrics)]
    )
    assert frames.exit_code == 0, frames.output
    assert frames.output.splitlines()[0] == "pass"


def test_asset_render2d_frame_failure_uses_nonzero_exit(tmp_path):
    metrics = _good_frame_metrics()
    metrics["face_readable"] = False
    path = tmp_path / "bad-metrics.json"
    path.write_text(json.dumps(metrics))

    result = runner.invoke(
        app, ["asset", "render2d", "validate-frames", str(path)]
    )

    assert result.exit_code == 1
    assert "target_size_face_unreadable" in result.output


def test_asset_render2d_writes_performance_report(tmp_path):
    metrics = tmp_path / "performance-input.json"
    metrics.write_text(
        json.dumps(
            {
                "source_frame_count": 144,
                "unique_frame_count": 120,
                "atlas_width_px": 2048,
                "atlas_height_px": 2048,
                "disk_size_bytes": 1500000,
                "duration_seconds": 8.0,
                "occupied_pixel_sum": 4000000,
                "frame_canvas_pixels": 50000,
                "alpha_bbox": [10, 20, 180, 260],
            }
        )
    )
    output = tmp_path / "performance-report.json"

    result = runner.invoke(
        app,
        [
            "asset", "render2d", "performance-report", str(metrics),
            "--output", str(output),
        ],
    )

    assert result.exit_code == 0, result.output
    assert json.loads(output.read_text())["duplicate_frame_savings"] == 24
