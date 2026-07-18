from pathlib import Path

from PIL import Image

from pipeline.brief import SpeciesBrief
from pipeline.imagegen.base import GenRequest, GenResult
from pipeline.imagegen.fake import FakeImageGen


def _req(tmp_path, name="slime"):
    return GenRequest(
        brief=SpeciesBrief(name=name, prompt="p"),
        out_dir=tmp_path,
    )


def test_fake_writes_png(tmp_path):
    res = FakeImageGen().generate(_req(tmp_path))
    assert isinstance(res, GenResult)
    assert res.image_path == tmp_path / "turnaround.png"
    assert res.image_path.exists()
    img = Image.open(res.image_path)
    assert img.size == (300, 100)


def test_fake_is_deterministic_per_name(tmp_path):
    a = tmp_path / "a"
    b = tmp_path / "b"
    a.mkdir(); b.mkdir()
    r1 = FakeImageGen().generate(_req(a, "bat"))
    r2 = FakeImageGen().generate(_req(b, "bat"))
    assert r1.image_path.read_bytes() == r2.image_path.read_bytes()
