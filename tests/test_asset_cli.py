from pathlib import Path

from typer.testing import CliRunner

from pipeline.cli import app

runner = CliRunner()


def _velvet_manifest() -> Path:
    return Path(__file__).parents[1] / "assets" / "velvet-signal" / "asset.yaml"


def test_top_level_keeps_legacy_commands_and_adds_asset_group():
    result = runner.invoke(app, ["--help"])

    assert result.exit_code == 0, result.output
    for command in ("generate", "approve", "convert", "asset"):
        assert command in result.output


def test_asset_validate_reports_manifest_identity():
    result = runner.invoke(
        app, ["asset", "validate", "--manifest", str(_velvet_manifest())]
    )

    assert result.exit_code == 0, result.output
    assert "valid velvet-signal 1.0.0" in result.output


def test_asset_views_prints_semantic_manifest_order():
    result = runner.invoke(
        app,
        ["asset", "views", "base", "--manifest", str(_velvet_manifest())],
    )

    assert result.exit_code == 0, result.output
    names = [line.split("\t", 1)[0] for line in result.output.strip().splitlines()]
    assert names[:4] == ["front", "left", "back", "front_three_quarter"]
