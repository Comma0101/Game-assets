import json
from datetime import datetime, timezone

import pytest

from pipeline.assets.candidates import CandidateRecord
from pipeline.assets.models import (
    AssetBrief,
    AssetManifest,
    ComponentSpec,
    ProportionConstraint,
)
from pipeline.assets.validation import (
    CandidateScorecard,
    ProportionEvidence,
    assess_proportions,
    initialize_scorecard,
    validate_reference_set,
    validate_candidate,
)

NOW = datetime(2026, 7, 21, 13, 0, tzinfo=timezone.utc)


def _constraint():
    return ProportionConstraint(
        provenance_label="B — 3.0 heads",
        target_head_ratio=3.0,
        allowed_range=(2.95, 3.10),
        measurement_method="total_height_divided_by_crown_to_chin",
        maturity_constraint="adult",
        approved_reference="external://approved.png",
        discrepancy="approved adult silhouette visually reads taller",
    )


def _record(tmp_path, **overrides):
    candidate_dir = tmp_path / "candidate"
    original_dir = candidate_dir / "original"
    original_dir.mkdir(parents=True)
    original = original_dir / "candidate.glb"
    original.write_bytes(b"glTF-real-download")
    from pipeline.assets.hashing import sha256_file

    package = tmp_path / "package.json"
    package.write_text(
        json.dumps(
            {
                "package_id": "package-test",
                "provider": "meshy",
                "asset_id": "velvet-signal",
                "asset_version": "1.0.0",
                "component_id": "base",
                "component_version": "1.0.0",
            },
            sort_keys=True,
        )
        + "\n"
    )
    values = {
        "candidate_id": "candidate-test",
        "asset_id": "velvet-signal",
        "asset_version": "1.0.0",
        "component_id": "base",
        "component_version": "1.0.0",
        "provider": "meshy",
        "provider_model_version": None,
        "generation_mode": None,
        "parameters": {},
        "seed": None,
        "source_package_id": "package-test",
        "source_package_manifest": str(package),
        "source_package_sha256": sha256_file(package),
        "original_filename": "candidate.glb",
        "original_relative_path": "original/candidate.glb",
        "original_sha256": sha256_file(original),
        "ingested_at": NOW,
        "license_status": "unknown",
        "license_evidence": None,
    }
    values.update(overrides)
    return CandidateRecord(**values), candidate_dir


def _scorecard(candidate_id="candidate-test", **overrides):
    values = {
        "candidate_id": candidate_id,
        "proportion": ProportionEvidence(
            subject_kind="candidate",
            measured_head_ratio=3.02,
            measurement_method="total_height_divided_by_crown_to_chin",
            maturity_assessment="adult",
            evidence=["measurement.png"],
        ),
        "silhouette_score": 8.0,
        "identity_score": 8.0,
        "rejection_criteria": {},
    }
    values.update(overrides)
    return CandidateScorecard(**values)


def _manifest_with_rejections():
    return AssetManifest(
        asset_id="velvet-signal",
        display_name="Velvet Signal",
        version="1.0.0",
        source_state="validated",
        brief=AssetBrief(
            identity="adult operative",
            rejection_criteria=["juvenile identity", "coat fused to hands"],
        ),
        proportions=_constraint(),
        components={"base": ComponentSpec(version="1.0.0")},
    )


def test_proportion_assessment_passes_in_range_adult():
    result = assess_proportions(3.02, "adult", _constraint())
    assert result.status == "pass"
    assert result.numeric_in_range is True


def test_proportion_assessment_flags_out_of_range_adult_for_review():
    result = assess_proportions(3.40, "adult", _constraint())
    assert result.status == "review_required"
    assert result.numeric_in_range is False
    assert "outside approved range" in result.flags[0]


def test_pending_art_lock_records_measurement_without_enforcing_three_heads():
    constraint = ProportionConstraint(
        status="pending_art_lock",
        provenance_label="B — 3.0 heads",
        target_head_ratio=None,
        allowed_range=None,
        measurement_method="total_height_divided_by_crown_to_chin",
        maturity_constraint="adult",
        approved_reference=None,
    )

    result = assess_proportions(5.4, "adult", constraint)

    assert result.status == "review_required"
    assert result.numeric_in_range is None
    assert any("pending art lock" in flag for flag in result.flags)
    assert not any("outside approved range" in flag for flag in result.flags)


def test_proportion_assessment_rejects_juvenile_identity():
    result = assess_proportions(3.02, "juvenile", _constraint())
    assert result.status == "fail"
    assert "juvenile" in " ".join(result.flags)


def test_unknown_reference_set_measurement_requires_review():
    evidence = ProportionEvidence(
        subject_kind="reference_set",
        measured_head_ratio=None,
        measurement_method="total_height_divided_by_crown_to_chin",
        maturity_assessment="unknown",
    )
    result = assess_proportions(
        evidence.measured_head_ratio,
        evidence.maturity_assessment,
        _constraint(),
        measurement_method=evidence.measurement_method,
    )
    assert result.status == "review_required"


def test_scorecard_rejects_scores_outside_ten_point_range():
    with pytest.raises(ValueError):
        _scorecard(identity_score=10.1)


def test_candidate_can_pass_fixed_view_disposition_without_realtime_acceptance():
    scorecard = _scorecard(
        dispositions=[
            "accept_as_animation_source",
            "accept_as_fixed_view_render_source",
        ],
        fixed_camera_render_quality_score=8.5,
        poseability_score=8.0,
    )

    assert "accept_as_animation_source" in scorecard.dispositions
    assert "accept_as_realtime_3d_candidate" not in scorecard.dispositions


def test_candidate_integrity_can_pass_while_blender_checks_remain_pending(tmp_path):
    record, candidate_dir = _record(tmp_path)

    report = validate_candidate(record, candidate_dir, _scorecard(), _constraint())

    assert report.status == "review_required"
    assert not any(issue.code == "original_hash_mismatch" for issue in report.issues)
    assert any(issue.code == "blender_validation_pending" for issue in report.issues)
    assert all(issue.code != "geometry_valid" for issue in report.issues)


def test_candidate_hash_tampering_fails_validation(tmp_path):
    record, candidate_dir = _record(tmp_path)
    (candidate_dir / record.original_relative_path).write_bytes(b"changed")

    report = validate_candidate(record, candidate_dir, _scorecard(), _constraint())

    assert report.status == "fail"
    assert any(issue.code == "original_hash_mismatch" for issue in report.issues)


def test_triggered_rejection_criterion_fails_validation(tmp_path):
    record, candidate_dir = _record(tmp_path)
    scorecard = _scorecard(rejection_criteria={"juvenile identity": True})

    report = validate_candidate(record, candidate_dir, scorecard, _constraint())

    assert report.status == "fail"
    assert any(issue.code == "rejection_criterion_triggered" for issue in report.issues)


def test_scorecard_candidate_mismatch_fails_validation(tmp_path):
    record, candidate_dir = _record(tmp_path)

    report = validate_candidate(
        record, candidate_dir, _scorecard(candidate_id="other"), _constraint()
    )

    assert report.status == "fail"
    assert any(issue.code == "scorecard_candidate_mismatch" for issue in report.issues)


def test_source_package_identity_mismatch_fails_validation(tmp_path):
    record, candidate_dir = _record(tmp_path)
    package = tmp_path / "package.json"
    package.write_text('{"package_id":"different-package"}\n')
    from pipeline.assets.hashing import sha256_file

    record = record.model_copy(update={"source_package_sha256": sha256_file(package)})

    report = validate_candidate(record, candidate_dir, _scorecard(), _constraint())

    assert report.status == "fail"
    assert any(issue.code == "source_package_identity_mismatch" for issue in report.issues)


def test_initialized_scorecard_includes_every_manifest_rejection_criterion(tmp_path):
    record, _ = _record(tmp_path)

    scorecard = initialize_scorecard(
        record,
        _constraint(),
        required_rejection_criteria=_manifest_with_rejections().brief.rejection_criteria,
    )

    assert scorecard.rejection_criteria == {
        "juvenile identity": None,
        "coat fused to hands": None,
    }


def test_validation_flags_manifest_rejection_criteria_omitted_from_scorecard(tmp_path):
    record, candidate_dir = _record(tmp_path)

    report = validate_candidate(
        record,
        candidate_dir,
        _scorecard(rejection_criteria={}),
        _constraint(),
        manifest=_manifest_with_rejections(),
    )

    unresolved = [
        issue.message
        for issue in report.issues
        if issue.code == "rejection_criterion_unresolved"
    ]
    assert unresolved == [
        "unresolved rejection criterion: coat fused to hands",
        "unresolved rejection criterion: juvenile identity",
    ]


def test_candidate_validation_rejects_reference_set_evidence(tmp_path):
    record, candidate_dir = _record(tmp_path)
    scorecard = _scorecard(
        proportion=ProportionEvidence(
            subject_kind="reference_set",
            measured_head_ratio=3.02,
            measurement_method="total_height_divided_by_crown_to_chin",
            maturity_assessment="adult",
        )
    )

    report = validate_candidate(record, candidate_dir, scorecard, _constraint())

    assert report.status == "fail"
    assert any(issue.code == "invalid_proportion_subject" for issue in report.issues)


def test_restricted_license_fails_and_provided_license_requires_evidence(tmp_path):
    restricted, restricted_dir = _record(tmp_path, license_status="restricted")
    restricted_report = validate_candidate(
        restricted, restricted_dir, _scorecard(), _constraint()
    )
    assert restricted_report.status == "fail"
    assert any(issue.code == "license_restricted" for issue in restricted_report.issues)

    provided, provided_dir = _record(tmp_path / "provided", license_status="provided")
    provided_report = validate_candidate(
        provided, provided_dir, _scorecard(), _constraint()
    )
    assert provided_report.status == "review_required"
    assert any(
        issue.code == "license_evidence_missing" for issue in provided_report.issues
    )


def test_source_package_missing_identity_field_fails_validation(tmp_path):
    record, candidate_dir = _record(tmp_path)
    package = tmp_path / "package.json"
    data = json.loads(package.read_text())
    del data["provider"]
    package.write_text(json.dumps(data, sort_keys=True) + "\n")
    from pipeline.assets.hashing import sha256_file

    record = record.model_copy(update={"source_package_sha256": sha256_file(package)})

    report = validate_candidate(record, candidate_dir, _scorecard(), _constraint())

    assert report.status == "fail"
    assert any(issue.code == "source_package_incomplete" for issue in report.issues)


def test_reference_set_validation_binds_source_hashes_and_flags_ratio_drift(tmp_path):
    source = tmp_path / "front.png"
    source.write_bytes(b"reference-set-v1")
    manifest = _manifest_with_rejections().model_copy(
        update={
            "components": {
                "base": ComponentSpec(
                    version="1.0.0",
                    views=[
                        __import__(
                            "pipeline.assets.models", fromlist=["NamedView"]
                        ).NamedView(
                            name="front", source="front.png", role="primary"
                        )
                    ],
                )
            }
        }
    )
    from pipeline.assets.manifest import LoadedAssetManifest

    loaded = LoadedAssetManifest(
        manifest=manifest, path=tmp_path / "asset.yaml", root=tmp_path
    )
    evidence = ProportionEvidence(
        subject_kind="reference_set",
        measured_head_ratio=3.4,
        measurement_method="total_height_divided_by_crown_to_chin",
        maturity_assessment="adult",
        evidence=["measurement-overlay.png"],
    )

    first = validate_reference_set(loaded, tmp_path, evidence)
    source.write_bytes(b"reference-set-v2")
    second = validate_reference_set(loaded, tmp_path, evidence)

    assert first.status == "review_required"
    assert "view:base:front" in first.source_hashes
    assert first.source_hashes["view:base:front"] != second.source_hashes[
        "view:base:front"
    ]
    assert any(issue.code == "proportion_review_required" for issue in first.issues)


def test_reference_set_validation_rejects_juvenile_identity(tmp_path):
    manifest = _manifest_with_rejections()
    from pipeline.assets.manifest import LoadedAssetManifest

    loaded = LoadedAssetManifest(
        manifest=manifest, path=tmp_path / "asset.yaml", root=tmp_path
    )
    evidence = ProportionEvidence(
        subject_kind="reference_set",
        measured_head_ratio=3.0,
        measurement_method="total_height_divided_by_crown_to_chin",
        maturity_assessment="juvenile",
    )

    report = validate_reference_set(loaded, tmp_path, evidence)

    assert report.status == "fail"
    assert any(issue.code == "proportion_or_maturity_failed" for issue in report.issues)
