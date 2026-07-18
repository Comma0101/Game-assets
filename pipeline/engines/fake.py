from pipeline.engines.base import MeshEngineAdapter, MeshRequest, MeshResult


class FakeMeshEngine(MeshEngineAdapter):
    name = "fake"

    def image_to_mesh(self, req: MeshRequest) -> MeshResult:
        req.out_path.parent.mkdir(parents=True, exist_ok=True)
        # Minimal placeholder starting with the glTF magic so downstream
        # tooling recognizes the container type. Not a valid mesh; a stand-in.
        req.out_path.write_bytes(b"glTF\x02\x00\x00\x00FAKE-PLACEHOLDER")
        return MeshResult(mesh_path=req.out_path)
