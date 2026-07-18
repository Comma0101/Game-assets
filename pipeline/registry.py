from pipeline.engines.base import MeshEngineAdapter
from pipeline.engines.fake import FakeMeshEngine
from pipeline.imagegen.base import ImageGenAdapter
from pipeline.imagegen.fake import FakeImageGen

_IMAGEGEN = {"fake": FakeImageGen}
_MESH = {"fake": FakeMeshEngine}


def get_imagegen(name: str) -> ImageGenAdapter:
    if name not in _IMAGEGEN:
        raise KeyError(f"unknown imagegen {name!r}; available: {sorted(_IMAGEGEN)}")
    return _IMAGEGEN[name]()


def get_mesh_engine(name: str) -> MeshEngineAdapter:
    if name not in _MESH:
        raise KeyError(f"unknown mesh engine {name!r}; available: {sorted(_MESH)}")
    return _MESH[name]()
