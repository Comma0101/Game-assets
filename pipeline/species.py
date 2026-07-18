from pathlib import Path


def _slug(name: str) -> str:
    return name.strip().lower().replace(" ", "-")


def species_dir(root: Path, name: str) -> Path:
    return Path(root) / _slug(name)


def turnaround_path(root: Path, name: str) -> Path:
    return species_dir(root, name) / "turnaround.png"


def views_dir(root: Path, name: str) -> Path:
    return species_dir(root, name) / "views"


def mesh_path(root: Path, name: str) -> Path:
    return species_dir(root, name) / "model.glb"


def approved_marker(root: Path, name: str) -> Path:
    return species_dir(root, name) / "APPROVED"


def mark_approved(root: Path, name: str) -> None:
    d = species_dir(root, name)
    d.mkdir(parents=True, exist_ok=True)
    approved_marker(root, name).write_text("approved\n")


def is_approved(root: Path, name: str) -> bool:
    return approved_marker(root, name).exists()


def list_species(root: Path) -> list[str]:
    root = Path(root)
    if not root.exists():
        return []
    return sorted(p.name for p in root.iterdir() if p.is_dir())
