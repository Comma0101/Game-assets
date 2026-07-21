import json
import re
import shutil
import tempfile
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from pipeline.assets.hashing import canonical_json_bytes, canonical_sha256, sha256_file

_PROVIDER = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
_ALLOWED_SUFFIXES = {".glb", ".gltf", ".fbx", ".obj", ".ply", ".stl", ".zip"}


class CandidateRecord(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: Literal[1] = 1
    candidate_id: str
    asset_id: str
    asset_version: str
    component_id: str
    component_version: str
    provider: str
    provider_model_version: str | None
    generation_mode: str | None
    parameters: dict[str, Any] = Field(default_factory=dict)
    seed: int | None
    source_package_id: str
    source_package_manifest: str
    source_package_sha256: str
    original_filename: str
    original_relative_path: str
    original_sha256: str
    ingested_at: datetime
    license_status: Literal["unknown", "provided", "restricted"] = "unknown"
    license_evidence: str | None = None

    @field_validator("provider")
    @classmethod
    def _valid_provider(cls, value: str) -> str:
        if not _PROVIDER.fullmatch(value):
            raise ValueError("provider must be a lowercase slug")
        return value

    @field_validator("ingested_at")
    @classmethod
    def _aware_datetime(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("ingested_at must include a timezone")
        return value


@dataclass(frozen=True)
class CandidateIngestRequest:
    source_file: Path
    provider: str
    package_manifest: Path
    output_root: Path
    provider_model_version: str | None = None
    generation_mode: str | None = None
    parameters: dict[str, Any] | None = None
    seed: int | None = None
    license_status: Literal["unknown", "provided", "restricted"] = "unknown"
    license_evidence: str | None = None
    ingested_at: datetime | None = None


@dataclass(frozen=True)
class CandidateIngestResult:
    record: CandidateRecord
    candidate_dir: Path
    record_path: Path
    original_path: Path


def _load_package(path: Path) -> dict:
    resolved = Path(path).resolve()
    if not resolved.exists():
        raise FileNotFoundError(f"missing source package manifest: {resolved}")
    try:
        package = json.loads(resolved.read_text())
    except json.JSONDecodeError as exc:
        raise ValueError(f"invalid source package JSON: {resolved}") from exc
    required = {
        "package_id",
        "mode",
        "provider",
        "asset_id",
        "asset_version",
        "component_id",
        "component_version",
        "contains_provider_output",
    }
    missing = sorted(required - set(package))
    if missing:
        raise ValueError(f"source package missing fields: {missing}")
    if package["mode"] != "manual_upload" or package["contains_provider_output"]:
        raise ValueError("source package must be a manual upload input package")
    return package


def ingest_candidate(request: CandidateIngestRequest) -> CandidateIngestResult:
    source = Path(request.source_file).resolve()
    if not source.exists() or not source.is_file():
        raise FileNotFoundError(f"missing provider download: {source}")
    if source.suffix.lower() not in _ALLOWED_SUFFIXES:
        raise ValueError(f"unsupported provider download type: {source.suffix}")

    package_path = Path(request.package_manifest).resolve()
    package = _load_package(package_path)
    if package["provider"] != request.provider:
        raise ValueError(
            f"package provider {package['provider']!r} does not match "
            f"candidate provider {request.provider!r}"
        )

    original_sha256 = sha256_file(source)
    identity = {
        "provider": request.provider,
        "source_package_id": package["package_id"],
        "original_sha256": original_sha256,
    }
    candidate_id = f"candidate-{canonical_sha256(identity)[:24]}"
    original_filename = source.name
    record = CandidateRecord(
        candidate_id=candidate_id,
        asset_id=package["asset_id"],
        asset_version=package["asset_version"],
        component_id=package["component_id"],
        component_version=package["component_version"],
        provider=request.provider,
        provider_model_version=request.provider_model_version,
        generation_mode=request.generation_mode,
        parameters=request.parameters or {},
        seed=request.seed,
        source_package_id=package["package_id"],
        source_package_manifest=str(package_path),
        source_package_sha256=sha256_file(package_path),
        original_filename=original_filename,
        original_relative_path=f"original/{original_filename}",
        original_sha256=original_sha256,
        ingested_at=request.ingested_at or datetime.now(timezone.utc),
        license_status=request.license_status,
        license_evidence=request.license_evidence,
    )

    provider_dir = Path(request.output_root).resolve() / request.provider
    candidate_dir = provider_dir / candidate_id
    if candidate_dir.exists():
        raise FileExistsError(f"candidate already exists: {candidate_dir}")

    provider_dir.mkdir(parents=True, exist_ok=True)
    temp_dir = Path(tempfile.mkdtemp(prefix=f".{candidate_id}-", dir=provider_dir))
    try:
        original_dir = temp_dir / "original"
        original_dir.mkdir()
        copied = original_dir / original_filename
        shutil.copyfile(source, copied)
        if sha256_file(copied) != original_sha256:
            raise OSError(f"candidate copy hash mismatch: {copied}")
        (temp_dir / "candidate.json").write_bytes(
            canonical_json_bytes(record) + b"\n"
        )
        temp_dir.replace(candidate_dir)
    finally:
        if temp_dir.exists():
            shutil.rmtree(temp_dir)

    return CandidateIngestResult(
        record=record,
        candidate_dir=candidate_dir,
        record_path=candidate_dir / "candidate.json",
        original_path=candidate_dir / "original" / original_filename,
    )


def load_candidate_record(path: Path) -> CandidateRecord:
    return CandidateRecord.model_validate_json(Path(path).read_text())
