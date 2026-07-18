from pipeline.species import (
    is_approved,
    list_species,
    mark_approved,
    mesh_path,
    species_dir,
    turnaround_path,
)


def test_slugified_dir(tmp_path):
    d = species_dir(tmp_path, "Fire Slime")
    assert d == tmp_path / "fire-slime"


def test_paths(tmp_path):
    assert turnaround_path(tmp_path, "bat") == tmp_path / "bat" / "turnaround.png"
    assert mesh_path(tmp_path, "bat") == tmp_path / "bat" / "model.glb"


def test_approval_roundtrip(tmp_path):
    assert is_approved(tmp_path, "bat") is False
    mark_approved(tmp_path, "bat")
    assert is_approved(tmp_path, "bat") is True


def test_list_species(tmp_path):
    (tmp_path / "bat").mkdir()
    (tmp_path / "slime").mkdir()
    (tmp_path / "notes.txt").write_text("x")
    assert list_species(tmp_path) == ["bat", "slime"]
