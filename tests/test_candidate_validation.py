from datetime import datetime, timezone

import pytest

from pipeline.assets.candidates import CandidateRecord
from pipeline.assets.models import ProportionConstraint
from pipeline.assets.validation import (
    CandidateScorecard,
    ProportionEvidence,
    assess_proportions,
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
    package.write_text('{"package_id":"package-test"}\n')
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


def test_proportion_assessment_passes_in_range_adult():
    result = assess_proportions(3.02, "adult", _constraint())
    assert result.status == "pass"
    assert result.numeric_in_range is True


def test_proportion_assessment_flags_out_of_range_adult_for_review():
    result = assess_proportions(3.40, "adult", _constraint())
    assert result.status == "review_required"
    assert result.numeric_in_range is False
    assert "outside approved range" in result.flags[0]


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
