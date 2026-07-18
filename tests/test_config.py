from pathlib import Path

from pipeline.config import Config, load_config


def test_defaults_when_file_missing(tmp_path):
    cfg = load_config(tmp_path / "config.yaml")
    assert cfg.imagegen_engine == "fake"
    assert cfg.mesh_engine == "fake"
    assert cfg.views == 3
    assert cfg.art_bible_path == tmp_path / "art-bible"
    assert cfg.species_path == tmp_path / "species"


def test_loads_overrides(tmp_path):
    (tmp_path / "config.yaml").write_text(
        "imagegen_engine: nano_banana\nmesh_engine: trellis\nviews: 4\n"
    )
    cfg = load_config(tmp_path / "config.yaml")
    assert cfg.imagegen_engine == "nano_banana"
    assert cfg.mesh_engine == "trellis"
    assert cfg.views == 4
    assert cfg.root == tmp_path
