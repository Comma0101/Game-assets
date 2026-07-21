from pipeline.engines.base import MeshEngineAdapter
from pipeline.engines.fake import FakeMeshEngine
from pipeline.imagegen.base import ImageGenAdapter
from pipeline.imagegen.fake import FakeImageGen
from pipeline.providers.base import ProviderPackagePreparer
from pipeline.providers.manual import (
    MeshyManualPreparer,
    RodinManualPreparer,
    TrellisManualPreparer,
    TripoManualPreparer,
)

_IMAGEGEN = {"fake": FakeImageGen}
_MESH = {"fake": FakeMeshEngine}
_PROVIDER_PREPARERS = {
    "meshy": MeshyManualPreparer,
    "tripo": TripoManualPreparer,
    "rodin": RodinManualPreparer,
    "trellis": TrellisManualPreparer,
}


def get_imagegen(name: str) -> ImageGenAdapter:
    if name not in _IMAGEGEN:
        raise KeyError(f"unknown imagegen {name!r}; available: {sorted(_IMAGEGEN)}")
    return _IMAGEGEN[name]()


def get_mesh_engine(name: str) -> MeshEngineAdapter:
    if name not in _MESH:
        raise KeyError(f"unknown mesh engine {name!r}; available: {sorted(_MESH)}")
    return _MESH[name]()


def get_provider_preparer(name: str) -> ProviderPackagePreparer:
    if name not in _PROVIDER_PREPARERS:
        raise KeyError(
            f"unknown provider {name!r}; available: "
            f"{sorted(_PROVIDER_PREPARERS)}"
        )
    return _PROVIDER_PREPARERS[name]()
