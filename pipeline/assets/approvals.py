from datetime import datetime, timezone
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from pipeline.assets.hashing import canonical_json_bytes, canonical_sha256, sha256_file
from pipeline.assets.manifest import LoadedAssetManifest
from pipeline.assets.views import resolve_named_views


class InvalidationCause(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    dependency: str
    reason: str
    expected_sha256: str | None = None
    observed_sha256: str | None = None
    expected_state: str | None = None
    observed_state: str | None = None


class ApprovalRecord(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: Literal[1] = 1
    record_id: str
    asset_id: str
    component_id: str | None
    subject_version: str
    kind: str
    manifest_sha256: str
    dependency_hashes: dict[str, str]
    upstream_approval_ids: list[str] = Field(default_factory=list)
    approved_by: str
    created_at: datetime
    evidence: list[str] = Field(default_factory=list)

    @field_validator("created_at")
    @classmethod
    def _aware_datetime(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("created_at must include a timezone")
        return value


class InvalidationEvent(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: Literal[1] = 1
    event_id: str
    approval_id: str
    created_at: datetime
    invalidated_by: str
    causes: list[InvalidationCause]

    @field_validator("created_at")
    @classmethod
    def _aware_datetime(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("created_at must include a timezone")
        return value


class ApprovalState(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    approval_id: str
    active: bool
    causes: list[InvalidationCause] = Field(default_factory=list)


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def build_approval_record(
    *,
    asset_id: str,
    component_id: str | None,
    subject_version: str,
    kind: str,
    manifest_sha256: str,
    dependency_hashes: dict[str, str],
    upstream_approval_ids: list[str],
    approved_by: str,
    created_at: datetime | None = None,
    evidence: list[str] | None = None,
) -> ApprovalRecord:
    payload = {
        "schema_version": 1,
        "asset_id": asset_id,
        "component_id": component_id,
        "subject_version": subject_version,
        "kind": kind,
        "manifest_sha256": manifest_sha256,
        "dependency_hashes": dict(sorted(dependency_hashes.items())),
        "upstream_approval_ids": list(upstream_approval_ids),
        "approved_by": approved_by,
        "created_at": created_at or _utc_now(),
        "evidence": list(evidence or []),
    }
    record_id = f"approval-{canonical_sha256(_json_payload(payload))[:24]}"
    return ApprovalRecord(record_id=record_id, **payload)


def build_invalidation_event(
    *,
    approval_id: str,
    invalidated_by: str,
    causes: list[InvalidationCause],
    created_at: datetime | None = None,
) -> InvalidationEvent:
    if not causes:
        raise ValueError("an invalidation event requires at least one cause")
    payload = {
        "schema_version": 1,
        "approval_id": approval_id,
        "created_at": created_at or _utc_now(),
        "invalidated_by": invalidated_by,
        "causes": causes,
    }
    event_id = f"invalidation-{canonical_sha256(_json_payload(payload))[:24]}"
    return InvalidationEvent(event_id=event_id, **payload)


def _json_payload(value):
    if isinstance(value, dict):
        return {
            key: _json_payload(item)
            for key, item in value.items()
        }
    if isinstance(value, list):
        return [_json_payload(item) for item in value]
    if isinstance(value, BaseModel):
        return value.model_dump(mode="json")
    if isinstance(value, datetime):
        return value.isoformat()
    return value


def _write_immutable(model: BaseModel, directory: Path, filename: str) -> Path:
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / filename
    with path.open("x", encoding="utf-8") as output:
        output.write(canonical_json_bytes(model).decode("utf-8"))
        output.write("\n")
    return path


def write_approval_record(record: ApprovalRecord, records_dir: Path) -> Path:
    return _write_immutable(record, records_dir, f"{record.record_id}.json")


def write_invalidation_event(event: InvalidationEvent, events_dir: Path) -> Path:
    return _write_immutable(event, events_dir, f"{event.event_id}.json")


def load_approval_record(path: Path) -> ApprovalRecord:
    return ApprovalRecord.model_validate_json(Path(path).read_text())


def load_invalidation_events(events_dir: Path) -> list[InvalidationEvent]:
    directory = Path(events_dir)
    if not directory.exists():
        return []
    return [
        InvalidationEvent.model_validate_json(path.read_text())
        for path in sorted(directory.glob("*.json"))
    ]


def manifest_sha256(loaded: LoadedAssetManifest) -> str:
    return canonical_sha256(loaded.manifest)


def component_dependency_hashes(
    loaded: LoadedAssetManifest,
    component_id: str,
    source_root: Path,
    *,
    allow_missing: bool = False,
) -> dict[str, str]:
    try:
        component = loaded.manifest.components[component_id]
    except KeyError as exc:
        raise KeyError(f"unknown component {component_id!r}") from exc

    hashes: dict[str, str] = {}
    if component.input_layout == "horizontal_sheet":
        assert component.sheet_source is not None
        sheet = component.sheet_source
        if sheet.is_absolute() or ".." in sheet.parts:
            raise ValueError(f"source must be a safe relative path: {sheet}")
        sheet_path = (Path(source_root).resolve() / sheet).resolve()
        if sheet_path.exists():
            hashes[f"sheet:{component_id}"] = sha256_file(sheet_path)
        elif not allow_missing:
            raise FileNotFoundError(f"missing component input: {sheet_path}")
    else:
        for resolved in resolve_named_views(component, source_root):
            if resolved.path.exists():
                hashes[f"view:{component_id}:{resolved.view.name}"] = sha256_file(
                    resolved.path
                )
            elif not allow_missing:
                raise FileNotFoundError(f"missing component input: {resolved.path}")

    for dependency in component.dependencies:
        dependency_spec = loaded.manifest.components[dependency]
        hashes[f"component:{dependency}:spec"] = canonical_sha256(dependency_spec)
    return dict(sorted(hashes.items()))


def _append_unique(
    causes: list[InvalidationCause], cause: InvalidationCause
) -> None:
    if cause not in causes:
        causes.append(cause)


def derive_approval_state(
    record: ApprovalRecord,
    *,
    events: list[InvalidationEvent],
    current_manifest_hash: str,
    current_dependency_hashes: dict[str, str],
    upstream_states: dict[str, ApprovalState],
) -> ApprovalState:
    causes: list[InvalidationCause] = []
    if record.manifest_sha256 != current_manifest_hash:
        _append_unique(
            causes,
            InvalidationCause(
                dependency="manifest",
                reason="manifest hash changed",
                expected_sha256=record.manifest_sha256,
                observed_sha256=current_manifest_hash,
            ),
        )

    keys = sorted(set(record.dependency_hashes) | set(current_dependency_hashes))
    for dependency in keys:
        expected = record.dependency_hashes.get(dependency)
        observed = current_dependency_hashes.get(dependency)
        if expected != observed:
            _append_unique(
                causes,
                InvalidationCause(
                    dependency=dependency,
                    reason="dependency hash changed",
                    expected_sha256=expected,
                    observed_sha256=observed,
                ),
            )

    for approval_id in record.upstream_approval_ids:
        upstream = upstream_states.get(approval_id)
        if upstream is None or not upstream.active:
            _append_unique(
                causes,
                InvalidationCause(
                    dependency=f"approval:{approval_id}",
                    reason="upstream approval is not active",
                    expected_state="active",
                    observed_state="missing" if upstream is None else "inactive",
                ),
            )

    for event in events:
        if event.approval_id == record.record_id:
            for cause in event.causes:
                _append_unique(causes, cause)

    return ApprovalState(
        approval_id=record.record_id,
        active=not causes,
        causes=causes,
    )


def reconcile_approval(
    record: ApprovalRecord,
    *,
    events_dir: Path,
    current_manifest_hash: str,
    current_dependency_hashes: dict[str, str],
    upstream_states: dict[str, ApprovalState],
    invalidated_by: str,
    created_at: datetime | None = None,
) -> InvalidationEvent | None:
    current_causes = derive_approval_state(
        record,
        events=[],
        current_manifest_hash=current_manifest_hash,
        current_dependency_hashes=current_dependency_hashes,
        upstream_states=upstream_states,
    ).causes
    if not current_causes:
        return None

    existing = load_invalidation_events(events_dir)
    for event in existing:
        if event.approval_id == record.record_id and event.causes == current_causes:
            return event

    event = build_invalidation_event(
        approval_id=record.record_id,
        invalidated_by=invalidated_by,
        causes=current_causes,
        created_at=created_at,
    )
    write_invalidation_event(event, events_dir)
    return event
