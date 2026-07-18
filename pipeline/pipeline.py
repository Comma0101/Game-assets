from pathlib import Path

from PIL import Image

from pipeline.artbible import ArtBible
from pipeline.brief import build_brief
from pipeline.config import Config
from pipeline.engines.base import MeshRequest
from pipeline.imagegen.base import GenRequest
from pipeline.registry import get_imagegen, get_mesh_engine
from pipeline.species import (
    is_approved,
    list_species,
    mesh_path,
    species_dir,
    turnaround_path,
    views_dir,
)


def generate_batch(
    cfg: Config, bible: ArtBible, names: list[str], refs: list[Path] = []
) -> list[Path]:
    adapter = get_imagegen(cfg.imagegen_engine)
    out_paths: list[Path] = []
    for name in names:
        d = species_dir(cfg.species_path, name)
        d.mkdir(parents=True, exist_ok=True)
        brief = build_brief(bible, name)
        (d / "brief.txt").write_text(brief.prompt)
        res = adapter.generate(GenRequest(brief=brief, refs=refs, out_dir=d))
        out_paths.append(res.image_path)
    return out_paths


def split_views(image_path: Path, out_dir: Path, n: int) -> list[Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    img = Image.open(image_path)
    w, h = img.size
    step = w // n
    paths: list[Path] = []
    for i in range(n):
        box = (i * step, 0, (i + 1) * step if i < n - 1 else w, h)
        p = out_dir / f"view_{i}.png"
        img.crop(box).save(p)
        paths.append(p)
    return paths


def convert_batch(cfg: Config) -> list[Path]:
    engine = get_mesh_engine(cfg.mesh_engine)
    meshes: list[Path] = []
    for name in list_species(cfg.species_path):
        if not is_approved(cfg.species_path, name):
            continue
        views = split_views(
            turnaround_path(cfg.species_path, name),
            views_dir(cfg.species_path, name),
            cfg.views,
        )
        out = mesh_path(cfg.species_path, name)
        res = engine.image_to_mesh(MeshRequest(views=views, out_path=out))
        meshes.append(res.mesh_path)
    return meshes
