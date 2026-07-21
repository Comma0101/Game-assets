from dataclasses import dataclass
from pathlib import Path

from PIL import Image

from pipeline.assets.models import ComponentSpec, NamedView


@dataclass(frozen=True)
class ResolvedNamedView:
    view: NamedView
    path: Path


def authoritative_views(component: ComponentSpec) -> list[NamedView]:
    """Return semantic views in manifest order without filename inference."""

    return list(component.views)


def upload_views(component: ComponentSpec) -> list[NamedView]:
    """Return the component's eligible primary upload inputs in manifest order."""

    if component.input_layout == "reference_only":
        return []
    return [view for view in component.views if view.role == "primary"]


def _safe_source_path(source: Path, root: Path) -> Path:
    if source.is_absolute() or ".." in source.parts:
        raise ValueError(f"source must be a safe relative path: {source}")
    resolved_root = Path(root).resolve()
    resolved = (resolved_root / source).resolve()
    if not resolved.is_relative_to(resolved_root):
        raise ValueError(f"source must be a safe relative path: {source}")
    return resolved


def resolve_named_views(
    component: ComponentSpec, source_root: Path
) -> list[ResolvedNamedView]:
    return resolve_view_records(component.views, source_root)


def resolve_view_records(
    views: list[NamedView], source_root: Path
) -> list[ResolvedNamedView]:
    return [
        ResolvedNamedView(view=view, path=_safe_source_path(view.source, source_root))
        for view in views
    ]


def split_component_sheet(
    component: ComponentSpec, image_path: Path, out_dir: Path
) -> list[Path]:
    """Split only a manifest-declared horizontal sheet into semantic files."""

    if component.input_layout != "horizontal_sheet":
        raise ValueError(
            "generic sheet splitting requires input_layout: horizontal_sheet"
        )
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    with Image.open(image_path) as image:
        width, height = image.size
        count = len(component.sheet_slices)
        step = width // count
        paths: list[Path] = []
        for sheet_slice in component.sheet_slices:
            left = sheet_slice.index * step
            right = (
                width if sheet_slice.index == count - 1 else (sheet_slice.index + 1) * step
            )
            path = out_dir / f"{sheet_slice.name}.png"
            image.crop((left, 0, right, height)).save(path)
            paths.append(path)
    return paths
