import json
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from pipeline.assets.candidates import CandidateRecord
from pipeline.assets.hashing import canonical_json_bytes, sha256_file
from pipeline.assets.approvals import (
    asset_dependency_hashes,
    manifest_sha256,
)
from pipeline.assets.manifest import LoadedAssetManifest
from pipeline.assets.models import AssetManifest, ProportionConstraint

ValidationStatus = Literal["pass", "review_required", "fail"]
CandidateDisposition = Literal[
    "accept_as_animation_source",
    "accept_as_fixed_view_render_source",
    "accept_as_body_volume_reference",
    "accept_as_hair_mass_reference",
    "accept_as_material_reference",
    "accept_as_realtime_3d_candidate",
    "reject",
]


class ProportionEvidence(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    subject_kind: Literal["candidate", "reference_set"]
    measured_head_ratio: float | None
    measurement_method: str
    maturity_assessment: Literal["adult", "juvenile", "unknown"]
    evidence: list[str] = Field(default_factory=list)


class ProportionAssessment(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    status: ValidationStatus
    measured_head_ratio: float | None
    numeric_in_range: bool | None
    maturity_assessment: Literal["adult", "juvenile", "unknown"]
    flags: list[str] = Field(default_factory=list)


class CandidateScorecard(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: Literal[1] = 1
    candidate_id: str
    proportion: ProportionEvidence
    silhouette_score: float | None = Field(default=None, ge=0, le=10)
    identity_score: float | None = Field(default=None, ge=0, le=10)
    polygon_count: int | None = Field(default=None, ge=0)
    watertight_status: Literal["pass", "fail", "unknown"] = "unknown"
    hidden_surface_errors: int | None = Field(default=None, ge=0)
    cleanup_estimate_hours: float | None = Field(default=None, ge=0)
    body_volume_score: float | None = Field(default=None, ge=0, le=10)
    clothing_mass_score: float | None = Field(default=None, ge=0, le=10)
    hair_mass_score: float | None = Field(default=None, ge=0, le=10)
    poseability_score: float | None = Field(default=None, ge=0, le=10)
    fixed_camera_render_quality_score: float | None = Field(
        default=None, ge=0, le=10
    )
    dispositions: list[CandidateDisposition] = Field(default_factory=list)
    rejection_criteria: dict[str, bool | None] = Field(default_factory=dict)
    evidence: list[str] = Field(default_factory=list)
    blender_checks_status: Literal["pending_milestone_b"] = "pending_milestone_b"

    @model_validator(mode="after")
    def _valid_dispositions(self) -> "CandidateScorecard":
        if len(self.dispositions) != len(set(self.dispositions)):
            raise ValueError("candidate dispositions must be unique")
        if "reject" in self.dispositions and len(self.dispositions) > 1:
            raise ValueError("reject disposition cannot be combined with acceptance")
        return self


class ValidationIssue(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    code: str
    severity: Literal["error", "review", "pending"]
    message: str


class ValidationReport(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    status: ValidationStatus
    issues: list[ValidationIssue] = Field(default_factory=list)


class ReferenceSetValidationReport(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: Literal[1] = 1
    asset_id: str
    asset_version: str
    asset_manifest_sha256: str
    source_hashes: dict[str, str]
    proportion: ProportionAssessment
    status: ValidationStatus
    issues: list[ValidationIssue] = Field(default_factory=list)


def assess_proportions(
    measured_head_ratio: float | None,
    maturity_assessment: Literal["adult", "juvenile", "unknown"],
    constraint: ProportionConstraint,
    *,
    measurement_method: str | None = None,
) -> ProportionAssessment:
    flags: list[str] = []
    numeric_in_range = None
    status: ValidationStatus = "pass"

    if constraint.status == "pending_art_lock":
        flags.append("numeric head ratio is pending art lock and is not enforced")
        status = "review_required"
    elif measured_head_ratio is None:
        flags.append("head ratio measurement is unknown")
        status = "review_required"
    else:
        assert constraint.allowed_range is not None
        lower, upper = constraint.allowed_range
        numeric_in_range = lower <= measured_head_ratio <= upper
        if not numeric_in_range:
            flags.append(
                f"measured head ratio {measured_head_ratio} is outside approved "
                f"range [{lower}, {upper}]"
            )
            status = "review_required"

    if measurement_method is not None and measurement_method != constraint.measurement_method:
        flags.append(
            f"measurement method {measurement_method!r} does not match approved "
            f"method {constraint.measurement_method!r}"
        )
        status = "review_required"

    if maturity_assessment == "unknown":
        flags.append("maturity assessment is unknown")
        status = "review_required"
    elif maturity_assessment == "juvenile":
        flags.append("juvenile identity violates the approved adult constraint")
        status = "fail"

    return ProportionAssessment(
        status=status,
        measured_head_ratio=measured_head_ratio,
        numeric_in_range=numeric_in_range,
        maturity_assessment=maturity_assessment,
        flags=flags,
    )


def initialize_scorecard(
    record: CandidateRecord,
    constraint: ProportionConstraint,
    *,
    required_rejection_criteria: list[str] | None = None,
) -> CandidateScorecard:
    return CandidateScorecard(
        candidate_id=record.candidate_id,
        proportion=ProportionEvidence(
            subject_kind="candidate",
            measured_head_ratio=None,
            measurement_method=constraint.measurement_method,
            maturity_assessment="unknown",
        ),
        rejection_criteria={
            criterion: None for criterion in (required_rejection_criteria or [])
        },
    )


def write_scorecard(scorecard: CandidateScorecard, path: Path) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as output:
        output.write(canonical_json_bytes(scorecard) + b"\n")
    return path


def load_scorecard(path: Path) -> CandidateScorecard:
    return CandidateScorecard.model_validate_json(Path(path).read_text())


def validate_reference_set(
    loaded: LoadedAssetManifest,
    source_root: Path,
    evidence: ProportionEvidence,
) -> ReferenceSetValidationReport:
    issues: list[ValidationIssue] = []
    source_hashes: dict[str, str] = {}
    if evidence.subject_kind != "reference_set":
        _issue(
            issues,
            "invalid_proportion_subject",
            "error",
            "reference validation evidence must target a reference_set",
        )
    try:
        source_hashes = asset_dependency_hashes(loaded, source_root)
    except (FileNotFoundError, ValueError) as exc:
        _issue(issues, "reference_source_invalid", "error", str(exc))

    proportion = assess_proportions(
        evidence.measured_head_ratio,
        evidence.maturity_assessment,
        loaded.manifest.proportions,
        measurement_method=evidence.measurement_method,
    )
    if proportion.status == "fail":
        _issue(
            issues,
            "proportion_or_maturity_failed",
            "error",
            "; ".join(proportion.flags),
        )
    elif proportion.status == "review_required":
        _issue(
            issues,
            "proportion_review_required",
            "review",
            "; ".join(proportion.flags),
        )

    if any(issue.severity == "error" for issue in issues):
        status: ValidationStatus = "fail"
    elif issues:
        status = "review_required"
    else:
        status = "pass"
    return ReferenceSetValidationReport(
        asset_id=loaded.manifest.asset_id,
        asset_version=loaded.manifest.version,
        asset_manifest_sha256=manifest_sha256(loaded),
        source_hashes=source_hashes,
        proportion=proportion,
        status=status,
        issues=issues,
    )


def write_reference_set_report(
    report: ReferenceSetValidationReport, path: Path
) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as output:
        output.write(canonical_json_bytes(report) + b"\n")
    return path


def _issue(
    issues: list[ValidationIssue], code: str, severity: str, message: str
) -> None:
    issues.append(ValidationIssue(code=code, severity=severity, message=message))


def validate_candidate(
    record: CandidateRecord,
    candidate_dir: Path,
    scorecard: CandidateScorecard,
    constraint: ProportionConstraint,
    manifest: AssetManifest | None = None,
) -> ValidationReport:
    issues: list[ValidationIssue] = []
    candidate_root = Path(candidate_dir).resolve()
    relative = Path(record.original_relative_path)
    if relative.is_absolute() or ".." in relative.parts:
        _issue(issues, "unsafe_original_path", "error", "original path is not safe")
    else:
        original = (candidate_root / relative).resolve()
        if not original.is_relative_to(candidate_root) or not original.exists():
            _issue(issues, "original_missing", "error", "candidate original is missing")
        elif sha256_file(original) != record.original_sha256:
            _issue(
                issues,
                "original_hash_mismatch",
                "error",
                "candidate original hash differs from ingestion record",
            )

    package_path = Path(record.source_package_manifest)
    if not package_path.exists():
        _issue(issues, "source_package_missing", "error", "source package is missing")
    elif sha256_file(package_path) != record.source_package_sha256:
        _issue(
            issues,
            "source_package_hash_mismatch",
            "error",
            "source package hash differs from ingestion record",
        )
    else:
        try:
            package = json.loads(package_path.read_text())
        except json.JSONDecodeError:
            _issue(
                issues,
                "source_package_invalid",
                "error",
                "source package is not valid JSON",
            )
        else:
            expected = {
                "package_id": record.source_package_id,
                "provider": record.provider,
                "asset_id": record.asset_id,
                "asset_version": record.asset_version,
                "component_id": record.component_id,
                "component_version": record.component_version,
            }
            missing_identity = sorted(set(expected) - set(package))
            if missing_identity:
                _issue(
                    issues,
                    "source_package_incomplete",
                    "error",
                    "source package is missing identity fields: "
                    + ", ".join(missing_identity),
                )
            mismatches = [
                key
                for key, value in expected.items()
                if key in package and package[key] != value
            ]
            if mismatches:
                _issue(
                    issues,
                    "source_package_identity_mismatch",
                    "error",
                    "source package identity differs for: "
                    + ", ".join(sorted(mismatches)),
                )

    if manifest is not None:
        if record.asset_id != manifest.asset_id or record.asset_version != manifest.version:
            _issue(
                issues,
                "asset_version_mismatch",
                "error",
                "candidate does not target the current asset version",
            )
        component = manifest.components.get(record.component_id)
        if component is None or component.version != record.component_version:
            _issue(
                issues,
                "component_version_mismatch",
                "error",
                "candidate does not target the current component version",
            )

    if scorecard.candidate_id != record.candidate_id:
        _issue(
            issues,
            "scorecard_candidate_mismatch",
            "error",
            "scorecard belongs to a different candidate",
        )

    if scorecard.proportion.subject_kind != "candidate":
        _issue(
            issues,
            "invalid_proportion_subject",
            "error",
            "candidate scorecard proportion evidence must target a candidate",
        )

    proportion = assess_proportions(
        scorecard.proportion.measured_head_ratio,
        scorecard.proportion.maturity_assessment,
        constraint,
        measurement_method=scorecard.proportion.measurement_method,
    )
    if proportion.status == "fail":
        _issue(
            issues,
            "proportion_or_maturity_failed",
            "error",
            "; ".join(proportion.flags),
        )
    elif proportion.status == "review_required":
        _issue(
            issues,
            "proportion_review_required",
            "review",
            "; ".join(proportion.flags),
        )

    if manifest is not None:
        missing_criteria = sorted(
            set(manifest.brief.rejection_criteria) - set(scorecard.rejection_criteria)
        )
        for criterion in missing_criteria:
            _issue(
                issues,
                "rejection_criterion_unresolved",
                "review",
                f"unresolved rejection criterion: {criterion}",
            )

    for criterion, triggered in scorecard.rejection_criteria.items():
        if triggered is True:
            _issue(
                issues,
                "rejection_criterion_triggered",
                "error",
                f"triggered rejection criterion: {criterion}",
            )
        elif triggered is None:
            _issue(
                issues,
                "rejection_criterion_unresolved",
                "review",
                f"unresolved rejection criterion: {criterion}",
            )

    if scorecard.silhouette_score is None or scorecard.identity_score is None:
        _issue(
            issues,
            "scorecard_incomplete",
            "review",
            "silhouette and identity scores require real visual evidence",
        )
    if record.license_status == "restricted":
        _issue(
            issues,
            "license_restricted",
            "error",
            "candidate license is restricted for production use",
        )
    elif record.license_status == "provided" and not record.license_evidence:
        _issue(
            issues,
            "license_evidence_missing",
            "review",
            "provided license status requires an evidence reference",
        )
    elif record.license_status == "unknown":
        _issue(
            issues,
            "license_metadata_unknown",
            "review",
            "commercial licensing metadata is unknown",
        )
    _issue(
        issues,
        "blender_validation_pending",
        "pending",
        "topology, rig, animation, materials, and runtime export await Milestone B",
    )

    if any(issue.severity == "error" for issue in issues):
        status: ValidationStatus = "fail"
    elif issues:
        status = "review_required"
    else:
        status = "pass"
    return ValidationReport(status=status, issues=issues)
