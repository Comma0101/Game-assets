from pipeline.engines.base import MeshRequest, MeshResult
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
