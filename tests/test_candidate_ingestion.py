import json
from datetime import datetime, timezone

import pytest

from pipeline.assets.candidates import (
    CandidateIngestRequest,
    ingest_candidate,
    load_candidate_record,
)
from pipeline.assets.hashing import sha256_file

NOW = datetime(2026, 7, 21, 13, 0, tzinfo=timezone.utc)


def _package(tmp_path, provider="meshy"):
    path = tmp_path / "package.json"
    path.write_text(
        json.dumps(
            {
                "schema_version": 1,
                "package_id": "package-test",
                "mode": "manual_upload",
                "provider": provider,
                "asset_id": "velvet-signal",
                "asset_version": "1.0.0",
                "component_id": "base",
                "component_version": "1.0.0",
                "contains_provider_output": False,
                "inputs": [],
            },
            sort_keys=True,
        )
        + "\n"
    )
    return path


def _request(tmp_path, source, **overrides):
    values = {
        "source_file": source,
        "provider": "meshy",
        "output_root": tmp_path / "candidates",
        "provider_model_version": None,
        "generation_mode": None,
        "parameters": {},
        "seed": None,
        "license_status": "unknown",
        "license_evidence": None,
        "ingested_at": NOW,
    }
    if "package_manifest" in overrides:
        values["package_manifest"] = overrides.pop("package_manifest")
    else:
        values["package_manifest"] = _package(tmp_path)
    values.update(overrides)
    return CandidateIngestRequest(**values)


def test_ingestion_refuses_nonexistent_provider_download(tmp_path):
    with pytest.raises(FileNotFoundError, match="provider download"):
        ingest_candidate(_request(tmp_path, tmp_path / "missing.glb"))


def test_ingestion_preserves_original_bytes_hash_and_provenance(tmp_path):
    source = tmp_path / "provider-download.glb"
    source.write_bytes(b"glTF-real-downloaded-candidate")

    result = ingest_candidate(_request(tmp_path, source))
    record = load_candidate_record(result.record_path)

    assert result.original_path.read_bytes() == source.read_bytes()
    assert record.original_sha256 == sha256_file(source)
    assert record.source_package_sha256 == sha256_file(_package(tmp_path))
    assert record.source_package_id == "package-test"
    assert record.original_filename == "provider-download.glb"
    assert record.provider_model_version is None
    assert record.generation_mode is None
    assert record.parameters == {}
    assert record.seed is None
    assert record.license_status == "unknown"
    assert record.license_evidence is None


def test_candidate_id_is_stable_for_provider_package_and_content(tmp_path):
    source = tmp_path / "candidate.glb"
    source.write_bytes(b"same-real-content")
    first = ingest_candidate(_request(tmp_path, source, output_root=tmp_path / "one"))
    second = ingest_candidate(_request(tmp_path, source, output_root=tmp_path / "two"))

    assert first.record.candidate_id == second.record.candidate_id


def test_ingestion_refuses_to_overwrite_immutable_candidate(tmp_path):
    source = tmp_path / "candidate.glb"
    source.write_bytes(b"real-content")
    request = _request(tmp_path, source)
    first = ingest_candidate(request)
    original = first.original_path.read_bytes()

    with pytest.raises(FileExistsError, match="candidate already exists"):
        ingest_candidate(request)

    assert first.original_path.read_bytes() == original


def test_ingestion_rejects_provider_that_does_not_match_package(tmp_path):
    source = tmp_path / "candidate.glb"
    source.write_bytes(b"real-content")

    with pytest.raises(ValueError, match="package provider"):
        ingest_candidate(_request(tmp_path, source, provider="tripo"))


def test_ingestion_rejects_package_that_claims_provider_output(tmp_path):
    source = tmp_path / "candidate.glb"
    source.write_bytes(b"real-content")
    package = _package(tmp_path)
    data = json.loads(package.read_text())
    data["contains_provider_output"] = True
    package.write_text(json.dumps(data))

    with pytest.raises(ValueError, match="manual upload input package"):
        ingest_candidate(
            _request(tmp_path, source, package_manifest=package)
        )
