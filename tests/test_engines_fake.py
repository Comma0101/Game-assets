import pytest

from pipeline.engines.base import MeshArtifact, MeshInputView, MeshRequest, MeshResult
from pipeline.engines.fake import FakeMeshEngine


def test_fake_writes_glb(tmp_path):
    out = tmp_path / "model.glb"
    res = FakeMeshEngine().image_to_mesh(
        MeshRequest(views=[tmp_path / "front.png"], out_path=out)
    )
    assert isinstance(res, MeshResult)
    assert res.mesh_path == out
    assert out.exists()
    assert out.read_bytes().startswith(b"glTF")


def test_legacy_mesh_request_contract_remains_operational(tmp_path):
    request = MeshRequest(views=[tmp_path / "front.png"], out_path=tmp_path / "out.glb")

    assert request.effective_views == [tmp_path / "front.png"]
    assert request.named_views == []
    assert request.provenance == {}


def test_generic_mesh_request_prefers_ordered_named_views(tmp_path):
    request = MeshRequest(
        views=[tmp_path / "legacy.png"],
        named_views=[
            MeshInputView(name="back", path=tmp_path / "back.png"),
            MeshInputView(name="front", path=tmp_path / "front.png"),
        ],
        out_path=tmp_path / "out.glb",
        provenance={"package_id": "package-test"},
    )

    assert request.effective_views == [tmp_path / "back.png", tmp_path / "front.png"]
    assert [view.name for view in request.named_views] == ["back", "front"]
    assert request.provenance["package_id"] == "package-test"


def test_generic_mesh_request_rejects_duplicate_named_views(tmp_path):
    with pytest.raises(ValueError, match="named mesh view names must be unique"):
        MeshRequest(
            named_views=[
                MeshInputView(name="front", path=tmp_path / "one.png"),
                MeshInputView(name="front", path=tmp_path / "two.png"),
            ],
            out_path=tmp_path / "out.glb",
        )


def test_mesh_result_can_record_multiple_provenance_artifacts(tmp_path):
    result = MeshResult(
        mesh_path=tmp_path / "selected.glb",
        artifacts=[
            MeshArtifact(
                kind="provider_original",
                path=tmp_path / "original.zip",
                sha256="a" * 64,
            ),
            MeshArtifact(
                kind="working_mesh",
                path=tmp_path / "selected.glb",
                sha256="b" * 64,
            ),
        ],
        provider_metadata={"provider": "meshy"},
    )

    assert [artifact.kind for artifact in result.artifacts] == [
        "provider_original",
        "working_mesh",
    ]
    assert result.provider_metadata == {"provider": "meshy"}
