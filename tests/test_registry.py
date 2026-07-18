import pytest

from pipeline.engines.base import MeshEngineAdapter
from pipeline.imagegen.base import ImageGenAdapter
from pipeline.registry import get_imagegen, get_mesh_engine


def test_get_fake_imagegen():
    a = get_imagegen("fake")
    assert isinstance(a, ImageGenAdapter)
    assert a.name == "fake"


def test_get_fake_mesh_engine():
    e = get_mesh_engine("fake")
    assert isinstance(e, MeshEngineAdapter)
    assert e.name == "fake"


def test_unknown_raises():
    with pytest.raises(KeyError):
        get_imagegen("does-not-exist")
