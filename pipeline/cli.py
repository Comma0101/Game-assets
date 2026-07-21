from pathlib import Path

import typer

from pipeline.artbible import load_art_bible
from pipeline.assets.manifest import load_asset_manifest
from pipeline.assets.views import authoritative_views
from pipeline.config import load_config
from pipeline.pipeline import convert_batch, generate_batch
from pipeline.species import mark_approved

app = typer.Typer(help="3D asset pipeline")
asset_app = typer.Typer(help="Manifest-driven generic asset operations")
app.add_typer(asset_app, name="asset")

_CONFIG_OPT = typer.Option(Path("config.yaml"), "--config", help="Path to config.yaml")
_MANIFEST_OPT = typer.Option(
    Path("assets/velvet-signal/asset.yaml"),
    "--manifest",
    help="Path to an asset.yaml manifest",
)


@app.command()
def generate(species: list[str], config: Path = _CONFIG_OPT) -> None:
    cfg = load_config(config)
    bible = load_art_bible(cfg.art_bible_path)
    for p in generate_batch(cfg, bible, species):
        typer.echo(str(p))


@app.command()
def approve(name: str, config: Path = _CONFIG_OPT) -> None:
    cfg = load_config(config)
    mark_approved(cfg.species_path, name)
    typer.echo(f"approved {name}")


@app.command()
def convert(config: Path = _CONFIG_OPT) -> None:
    cfg = load_config(config)
    for p in convert_batch(cfg):
        typer.echo(str(p))


@asset_app.command("validate")
def validate_asset(manifest: Path = _MANIFEST_OPT) -> None:
    loaded = load_asset_manifest(manifest)
    typer.echo(f"valid {loaded.manifest.asset_id} {loaded.manifest.version}")


@asset_app.command("views")
def list_asset_views(component: str, manifest: Path = _MANIFEST_OPT) -> None:
    loaded = load_asset_manifest(manifest)
    try:
        spec = loaded.manifest.components[component]
    except KeyError as exc:
        available = ", ".join(sorted(loaded.manifest.components))
        raise typer.BadParameter(
            f"unknown component {component!r}; available: {available}"
        ) from exc
    for view in authoritative_views(spec):
        typer.echo(f"{view.name}\t{view.role}\t{view.source.as_posix()}")


if __name__ == "__main__":
    app()
