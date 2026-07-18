import json

from typer.testing import CliRunner

from pipeline.cli import app

runner = CliRunner()


def _setup(tmp_path):
    (tmp_path / "config.yaml").write_text("imagegen_engine: fake\nmesh_engine: fake\n")
    ab = tmp_path / "art-bible"
    ab.mkdir()
    (ab / "art-bible.yaml").write_text(
        "style: cute low-poly\nproportions: two heads\nshading: flat\n"
        "pose: A-pose\nbackground: plain\n"
    )
    (ab / "palette.json").write_text(json.dumps({"colors": ["#112233"]}))
    return tmp_path / "config.yaml"


def test_generate_then_approve_then_convert(tmp_path):
    cfg = _setup(tmp_path)

    r = runner.invoke(app, ["generate", "slime", "bat", "--config", str(cfg)])
    assert r.exit_code == 0, r.output
    assert "turnaround.png" in r.output

    r = runner.invoke(app, ["approve", "slime", "--config", str(cfg)])
    assert r.exit_code == 0, r.output

    r = runner.invoke(app, ["convert", "--config", str(cfg)])
    assert r.exit_code == 0, r.output
    assert "model.glb" in r.output
    # bat was never approved -> not converted
    assert "bat/model.glb" not in r.output.replace("\\", "/")
