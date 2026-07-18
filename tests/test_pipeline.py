from pathlib import Path

from PIL import Image

from pipeline.artbible import ArtBible, Palette
from pipeline.config import Config
from pipeline.pipeline import convert_batch, generate_batch, split_views
from pipeline.species import mark_approved, mesh_path


def _cfg(tmp_path):
    return Config(root=tmp_path)


def _bible():
    return ArtBible(
        style="cute low-poly", proportions="two heads", shading="flat",
        pose="A-pose", background="plain",
        palette=Palette(colors=["#112233"]),
    )


def test_generate_batch_writes_images_and_briefs(tmp_path):
    cfg = _cfg(tmp_path)
    paths = generate_batch(cfg, _bible(), ["slime", "bat"])
    assert len(paths) == 2
    for p in paths:
        assert p.exists()
        assert (p.parent / "brief.txt").exists()


def test_split_views(tmp_path):
    img = Image.new("RGB", (300, 100), (10, 20, 30))
    src = tmp_path / "t.png"
    img.save(src)
    out = split_views(src, tmp_path / "views", 3)
    assert [p.name for p in out] == ["view_0.png", "view_1.png", "view_2.png"]
    assert Image.open(out[0]).size == (100, 100)


def test_convert_batch_only_converts_approved(tmp_path):
    cfg = _cfg(tmp_path)
    generate_batch(cfg, _bible(), ["slime", "bat"])
    mark_approved(cfg.species_path, "slime")  # only slime approved

    meshes = convert_batch(cfg)

    assert meshes == [mesh_path(cfg.species_path, "slime")]
    assert mesh_path(cfg.species_path, "slime").exists()
    assert not mesh_path(cfg.species_path, "bat").exists()
