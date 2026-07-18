import json

import pytest

from pipeline.artbible import ArtBible, Palette, load_art_bible


def test_palette_rejects_bad_hex():
    with pytest.raises(ValueError):
        Palette(colors=["#123456", "not-a-color"])


def test_palette_accepts_hex():
    p = Palette(colors=["#AABBCC", "#001122"])
    assert p.colors[0] == "#AABBCC"


def _write_bible(dir):
    dir.mkdir(parents=True, exist_ok=True)
    (dir / "art-bible.yaml").write_text(
        "style: cute low-poly\n"
        "proportions: two heads tall\n"
        "shading: flat toon\n"
        "pose: neutral A-pose facing forward\n"
        "background: plain neutral\n"
    )
    (dir / "palette.json").write_text(json.dumps({"colors": ["#112233", "#445566"]}))


def test_load_art_bible(tmp_path):
    _write_bible(tmp_path / "art-bible")
    bible = load_art_bible(tmp_path / "art-bible")
    assert isinstance(bible, ArtBible)
    assert bible.style == "cute low-poly"
    assert bible.views == ["front", "side", "back"]
    assert bible.palette.colors == ["#112233", "#445566"]


def test_load_art_bible_missing_raises(tmp_path):
    with pytest.raises(FileNotFoundError):
        load_art_bible(tmp_path / "nope")
