from datetime import datetime, timezone

import pytest

from pipeline.assets.approvals import (
    ApprovalState,
    InvalidationCause,
    build_approval_record,
    build_invalidation_event,
    derive_approval_state,
    load_approval_record,
    load_invalidation_events,
    reconcile_approval,
    write_approval_record,
    write_invalidation_event,
)
from pipeline.assets.hashing import canonical_sha256, sha256_file

NOW = datetime(2026, 7, 21, 12, 0, tzinfo=timezone.utc)


def _record(**overrides):
    values = {
        "asset_id": "velvet-signal",
        "component_id": "base",
        "subject_version": "1.0.0",
        "kind": "AI3D_INPUT_APPROVED",
        "manifest_sha256": "a" * 64,
        "dependency_hashes": {"view:base:front": "b" * 64},
        "upstream_approval_ids": [],
        "approved_by": "human:comma",
        "created_at": NOW,
        "evidence": ["external://approved.png"],
    }
    values.update(overrides)
    return build_approval_record(**values)


def test_hash_helpers_are_deterministic(tmp_path):
    source = tmp_path / "source.bin"
    source.write_bytes(b"velvet-signal")

    assert sha256_file(source) == sha256_file(source)
    assert canonical_sha256({"b": 2, "a": 1}) == canonical_sha256({"a": 1, "b": 2})


def test_approval_record_is_content_addressed_and_append_only(tmp_path):
    record = _record()
    path = write_approval_record(record, tmp_path / "records")
    original = path.read_bytes()

    assert path.name == f"{record.record_id}.json"
    assert load_approval_record(path) == record
    with pytest.raises(FileExistsError):
        write_approval_record(record, tmp_path / "records")
    assert path.read_bytes() == original


def test_manifest_hash_mismatch_makes_record_inactive_without_editing_it():
    record = _record()

    state = derive_approval_state(
        record,
        events=[],
        current_manifest_hash="c" * 64,
        current_dependency_hashes=record.dependency_hashes,
        upstream_states={},
    )

    assert state.active is False
    assert state.causes[0].dependency == "manifest"
    assert state.causes[0].expected_sha256 == "a" * 64
    assert state.causes[0].observed_sha256 == "c" * 64


def test_source_hash_mismatch_identifies_exact_dependency():
    record = _record()

    state = derive_approval_state(
        record,
        events=[],
        current_manifest_hash=record.manifest_sha256,
        current_dependency_hashes={"view:base:front": "d" * 64},
        upstream_states={},
    )

    assert state.active is False
    assert state.causes == [
        InvalidationCause(
            dependency="view:base:front",
            reason="dependency hash changed",
            expected_sha256="b" * 64,
            observed_sha256="d" * 64,
        )
    ]


def test_inactive_upstream_approval_invalidates_dependent_record():
    record = _record(upstream_approval_ids=["approval-upstream"])
    upstream = ApprovalState(
        approval_id="approval-upstream",
        active=False,
        causes=[InvalidationCause(dependency="manifest", reason="changed")],
    )

    state = derive_approval_state(
        record,
        events=[],
        current_manifest_hash=record.manifest_sha256,
        current_dependency_hashes=record.dependency_hashes,
        upstream_states={"approval-upstream": upstream},
    )

    assert state.active is False
    assert state.causes[0].dependency == "approval:approval-upstream"
    assert state.causes[0].expected_state == "active"
    assert state.causes[0].observed_state == "inactive"


def test_invalidation_event_is_separate_and_append_only(tmp_path):
    record = _record()
    cause = InvalidationCause(dependency="manual", reason="source selection changed")
    event = build_invalidation_event(
        approval_id=record.record_id,
        invalidated_by="human:comma",
        causes=[cause],
        created_at=NOW,
    )

    path = write_invalidation_event(event, tmp_path / "invalidations")

    assert load_invalidation_events(tmp_path / "invalidations") == [event]
    with pytest.raises(FileExistsError):
        write_invalidation_event(event, tmp_path / "invalidations")
    assert path.exists()


def test_reconcile_materializes_hash_invalidation_once(tmp_path):
    record = _record()

    first = reconcile_approval(
        record,
        events_dir=tmp_path / "invalidations",
        current_manifest_hash=record.manifest_sha256,
        current_dependency_hashes={"view:base:front": "e" * 64},
        upstream_states={},
        invalidated_by="pipeline:reconcile",
        created_at=NOW,
    )
    second = reconcile_approval(
        record,
        events_dir=tmp_path / "invalidations",
        current_manifest_hash=record.manifest_sha256,
        current_dependency_hashes={"view:base:front": "e" * 64},
        upstream_states={},
        invalidated_by="pipeline:reconcile",
        created_at=NOW,
    )

    assert first is not None
    assert second == first
    assert len(load_invalidation_events(tmp_path / "invalidations")) == 1


def test_changed_subject_version_requires_distinct_approval_record():
    old = _record(subject_version="1.0.0")
    new = _record(subject_version="1.0.1")

    assert old.record_id != new.record_id
