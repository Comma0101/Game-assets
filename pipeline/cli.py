from pathlib import Path

import typer

from pipeline.artbible import load_art_bible
from pipeline.config import load_config
from pipeline.pipeline import convert_batch, generate_batch
from pipeline.species import mark_approved

app = typer.Typer(help="3D asset pipeline")

_CONFIG_OPT = typer.Option(Path("config.yaml"), "--config", help="Path to config.yaml")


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


if __name__ == "__main__":
    app()
