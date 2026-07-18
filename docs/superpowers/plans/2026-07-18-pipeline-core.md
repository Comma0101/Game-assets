# Pipeline Core Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build the config-driven orchestration core of the 3D asset pipeline — art-bible loading, per-species brief generation, batch image generation, the approval gate, and image→3D conversion — all against swappable adapters with deterministic *fake* implementations, so the whole flow is testable today with no API keys or Godot project.

**Architecture:** A small Python package (`pipeline/`) with two adapter seams — image generation (`imagegen/`) and image→3D (`engines/`) — each with a `base` interface and a deterministic `fake` adapter. A registry maps config names to adapters. An orchestration module drives the gated-batch flow (generate → human approves → convert), enforcing that only `APPROVED` species get (expensively) converted. A Typer CLI exposes the flow for the agent to drive.

**Tech Stack:** Python 3.12+, `uv` (env + deps), `pydantic` v2 (models/config), `PyYAML`, `Pillow` (image split/synthesis), `typer` (CLI), `pytest` (tests).

## Global Constraints

- Python **3.12+**.
- No network calls anywhere in this plan — only the `fake` adapters exist here. Real providers are a separate plan.
- Adapters are added **additively** behind the two `base` interfaces; do not build a shared base class beyond these two interfaces (YAGNI).
- The **approval gate is mandatory**: `convert_batch` MUST skip any species without an `APPROVED` marker.
- Default `config.yaml` selects `imagegen_engine: fake` and `mesh_engine: fake`.
- All on-disk paths are relative to a configurable project root; never hard-code absolute paths.
- Every task ends green (`pytest` passing) and is committed.

---

### Task 1: Project scaffold

**Files:**
- Create: `pyproject.toml`
- Create: `pipeline/__init__.py`
- Create: `tests/__init__.py`
- Create: `tests/test_smoke.py`

**Interfaces:**
- Consumes: nothing.
- Produces: importable package `pipeline` with `pipeline.__version__: str`.

- [ ] **Step 1: Write the failing test**

`tests/test_smoke.py`:
```python
import pipeline


def test_package_has_version():
    assert isinstance(pipeline.__version__, str)
    assert pipeline.__version__
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest tests/test_smoke.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'pipeline'` (or collection error).

- [ ] **Step 3: Create the package and project config**

`pyproject.toml`:
```toml
[project]
name = "asset-pipeline"
version = "0.1.0"
requires-python = ">=3.12"
dependencies = [
    "pydantic>=2.7",
    "pyyaml>=6.0",
    "pillow>=10.3",
    "typer>=0.12",
]

[dependency-groups]
dev = ["pytest>=8.2"]

[tool.pytest.ini_options]
testpaths = ["tests"]
```

`pipeline/__init__.py`:
```python
__version__ = "0.1.0"
```

`tests/__init__.py`: (empty file)

- [ ] **Step 4: Run test to verify it passes**

Run: `uv run pytest tests/test_smoke.py -v`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add pyproject.toml pipeline/__init__.py tests/__init__.py tests/test_smoke.py uv.lock
git commit -m "chore: scaffold asset-pipeline package"
```

---

### Task 2: Config model

**Files:**
- Create: `pipeline/config.py`
- Create: `tests/test_config.py`

**Interfaces:**
- Consumes: nothing.
- Produces:
  - `class Config(BaseModel)` with fields: `root: Path`, `imagegen_engine: str = "fake"`, `mesh_engine: str = "fake"`, `art_bible_dir: Path = Path("art-bible")`, `species_dir: Path = Path("species")`, `views: int = 3`.
  - `def load_config(path: Path) -> Config` — reads YAML; missing file returns defaults with `root` = the file's parent.
  - Properties `art_bible_path` and `species_path` returning `root / art_bible_dir` and `root / species_dir`.

- [ ] **Step 1: Write the failing test**

`tests/test_config.py`:
```python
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
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest tests/test_config.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'pipeline.config'`.

- [ ] **Step 3: Write minimal implementation**

`pipeline/config.py`:
```python
from pathlib import Path

import yaml
from pydantic import BaseModel


class Config(BaseModel):
    root: Path
    imagegen_engine: str = "fake"
    mesh_engine: str = "fake"
    art_bible_dir: Path = Path("art-bible")
    species_dir: Path = Path("species")
    views: int = 3

    @property
    def art_bible_path(self) -> Path:
        return self.root / self.art_bible_dir

    @property
    def species_path(self) -> Path:
        return self.root / self.species_dir


def load_config(path: Path) -> Config:
    path = Path(path)
    data = {}
    if path.exists():
        data = yaml.safe_load(path.read_text()) or {}
    data["root"] = path.parent
    return Config(**data)
```

- [ ] **Step 4: Run test to verify it passes**

Run: `uv run pytest tests/test_config.py -v`
Expected: PASS (both tests).

- [ ] **Step 5: Commit**

```bash
git add pipeline/config.py tests/test_config.py
git commit -m "feat: config model with YAML loading and path helpers"
```

---

### Task 3: Art bible + palette model

**Files:**
- Create: `pipeline/artbible.py`
- Create: `tests/test_artbible.py`

**Interfaces:**
- Consumes: nothing.
- Produces:
  - `class Palette(BaseModel)` — field `colors: list[str]`; validator rejects any value not matching `^#[0-9a-fA-F]{6}$`.
  - `class ArtBible(BaseModel)` — fields `style: str`, `proportions: str`, `shading: str`, `pose: str`, `background: str`, `views: list[str] = ["front", "side", "back"]`, `palette: Palette`.
  - `def load_art_bible(dir: Path) -> ArtBible` — reads `dir/art-bible.yaml` (structured fields) and `dir/palette.json` (`{"colors": [...]}`) and merges. Raises `FileNotFoundError` with a clear message if either is missing.

- [ ] **Step 1: Write the failing test**

`tests/test_artbible.py`:
```python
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
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest tests/test_artbible.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'pipeline.artbible'`.

- [ ] **Step 3: Write minimal implementation**

`pipeline/artbible.py`:
```python
import json
import re
from pathlib import Path

import yaml
from pydantic import BaseModel, field_validator

_HEX = re.compile(r"^#[0-9a-fA-F]{6}$")


class Palette(BaseModel):
    colors: list[str]

    @field_validator("colors")
    @classmethod
    def _valid_hex(cls, v: list[str]) -> list[str]:
        for c in v:
            if not _HEX.match(c):
                raise ValueError(f"invalid hex color: {c!r}")
        return v


class ArtBible(BaseModel):
    style: str
    proportions: str
    shading: str
    pose: str
    background: str
    views: list[str] = ["front", "side", "back"]
    palette: Palette


def load_art_bible(dir: Path) -> ArtBible:
    dir = Path(dir)
    bible_file = dir / "art-bible.yaml"
    palette_file = dir / "palette.json"
    if not bible_file.exists():
        raise FileNotFoundError(f"missing art bible: {bible_file}")
    if not palette_file.exists():
        raise FileNotFoundError(f"missing palette: {palette_file}")
    data = yaml.safe_load(bible_file.read_text()) or {}
    data["palette"] = json.loads(palette_file.read_text())
    return ArtBible(**data)
```

- [ ] **Step 4: Run test to verify it passes**

Run: `uv run pytest tests/test_artbible.py -v`
Expected: PASS (all four tests).

- [ ] **Step 5: Commit**

```bash
git add pipeline/artbible.py tests/test_artbible.py
git commit -m "feat: art bible and palette models with hex validation"
```

---

### Task 4: Species brief builder

**Files:**
- Create: `pipeline/brief.py`
- Create: `tests/test_brief.py`

**Interfaces:**
- Consumes: `pipeline.artbible.ArtBible`.
- Produces:
  - `class SpeciesBrief(BaseModel)` — fields `name: str`, `prompt: str`.
  - `def build_brief(bible: ArtBible, species: str, extra: str = "") -> SpeciesBrief` — deterministically composes a prompt string embedding style, proportions, shading, pose, background, the comma-joined views as a turnaround instruction, the palette colors, the species name, and any `extra`.

- [ ] **Step 1: Write the failing test**

`tests/test_brief.py`:
```python
from pipeline.artbible import ArtBible, Palette
from pipeline.brief import SpeciesBrief, build_brief


def _bible():
    return ArtBible(
        style="cute low-poly",
        proportions="two heads tall",
        shading="flat toon",
        pose="neutral A-pose facing forward",
        background="plain neutral",
        palette=Palette(colors=["#112233", "#445566"]),
    )


def test_build_brief_is_deterministic():
    b1 = build_brief(_bible(), "slime")
    b2 = build_brief(_bible(), "slime")
    assert b1 == b2
    assert isinstance(b1, SpeciesBrief)


def test_build_brief_contains_key_fields():
    brief = build_brief(_bible(), "bat", extra="with big ears")
    p = brief.prompt
    assert brief.name == "bat"
    assert "cute low-poly" in p
    assert "flat toon" in p
    assert "plain neutral" in p
    assert "front, side, back" in p
    assert "#112233" in p
    assert "bat" in p
    assert "with big ears" in p
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest tests/test_brief.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'pipeline.brief'`.

- [ ] **Step 3: Write minimal implementation**

`pipeline/brief.py`:
```python
from pydantic import BaseModel

from pipeline.artbible import ArtBible


class SpeciesBrief(BaseModel):
    name: str
    prompt: str


def build_brief(bible: ArtBible, species: str, extra: str = "") -> SpeciesBrief:
    views = ", ".join(bible.views)
    colors = ", ".join(bible.palette.colors)
    prompt = (
        f"A {bible.style} game character: a {species}. "
        f"Proportions: {bible.proportions}. Shading: {bible.shading}. "
        f"Pose: {bible.pose}. Background: {bible.background}. "
        f"Full turnaround sheet showing {views} views of the same character, "
        f"consistent across all views. "
        f"Restrict colors to this palette: {colors}."
    )
    if extra:
        prompt += f" Extra direction: {extra}."
    return SpeciesBrief(name=species, prompt=prompt)
```

- [ ] **Step 4: Run test to verify it passes**

Run: `uv run pytest tests/test_brief.py -v`
Expected: PASS (both tests).

- [ ] **Step 5: Commit**

```bash
git add pipeline/brief.py tests/test_brief.py
git commit -m "feat: deterministic species brief builder"
```

---

### Task 5: Image-generation adapter interface + fake

**Files:**
- Create: `pipeline/imagegen/__init__.py`
- Create: `pipeline/imagegen/base.py`
- Create: `pipeline/imagegen/fake.py`
- Create: `tests/test_imagegen_fake.py`

**Interfaces:**
- Consumes: `pipeline.brief.SpeciesBrief`.
- Produces:
  - `class GenRequest(BaseModel)` — `brief: SpeciesBrief`, `refs: list[Path] = []`, `out_dir: Path`, `options: dict = {}`.
  - `class GenResult(BaseModel)` — `image_path: Path`.
  - `class ImageGenAdapter(ABC)` — attr `name: str`; `def generate(self, req: GenRequest) -> GenResult` (abstract).
  - `class FakeImageGen(ImageGenAdapter)` — `name = "fake"`; writes a deterministic PNG to `req.out_dir/turnaround.png` (size 300x100, background color derived from `hash` of `brief.name`), returns `GenResult`.

- [ ] **Step 1: Write the failing test**

`tests/test_imagegen_fake.py`:
```python
from pathlib import Path

from PIL import Image

from pipeline.brief import SpeciesBrief
from pipeline.imagegen.base import GenRequest, GenResult
from pipeline.imagegen.fake import FakeImageGen


def _req(tmp_path, name="slime"):
    return GenRequest(
        brief=SpeciesBrief(name=name, prompt="p"),
        out_dir=tmp_path,
    )


def test_fake_writes_png(tmp_path):
    res = FakeImageGen().generate(_req(tmp_path))
    assert isinstance(res, GenResult)
    assert res.image_path == tmp_path / "turnaround.png"
    assert res.image_path.exists()
    img = Image.open(res.image_path)
    assert img.size == (300, 100)


def test_fake_is_deterministic_per_name(tmp_path):
    a = tmp_path / "a"
    b = tmp_path / "b"
    a.mkdir(); b.mkdir()
    r1 = FakeImageGen().generate(_req(a, "bat"))
    r2 = FakeImageGen().generate(_req(b, "bat"))
    assert r1.image_path.read_bytes() == r2.image_path.read_bytes()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest tests/test_imagegen_fake.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'pipeline.imagegen'`.

- [ ] **Step 3: Write minimal implementation**

`pipeline/imagegen/__init__.py`: (empty file)

`pipeline/imagegen/base.py`:
```python
from abc import ABC, abstractmethod
from pathlib import Path

from pydantic import BaseModel

from pipeline.brief import SpeciesBrief


class GenRequest(BaseModel):
    brief: SpeciesBrief
    refs: list[Path] = []
    out_dir: Path
    options: dict = {}


class GenResult(BaseModel):
    image_path: Path


class ImageGenAdapter(ABC):
    name: str

    @abstractmethod
    def generate(self, req: GenRequest) -> GenResult: ...
```

`pipeline/imagegen/fake.py`:
```python
from PIL import Image

from pipeline.imagegen.base import GenRequest, GenResult, ImageGenAdapter


class FakeImageGen(ImageGenAdapter):
    name = "fake"

    def generate(self, req: GenRequest) -> GenResult:
        req.out_dir.mkdir(parents=True, exist_ok=True)
        h = abs(hash(req.brief.name))
        color = (h % 256, (h // 256) % 256, (h // 65536) % 256)
        img = Image.new("RGB", (300, 100), color)
        out = req.out_dir / "turnaround.png"
        img.save(out)
        return GenResult(image_path=out)
```

Note: `hash()` of a `str` is randomized per-process by default. Both generations
in `test_fake_is_deterministic_per_name` run in the same process, so the test
passes regardless. For cross-run reproducibility of fake output, run the suite
with `PYTHONHASHSEED=0` (documented in the Task 11 README); no `pyproject.toml`
change is needed here.

- [ ] **Step 4: Run test to verify it passes**

Run: `uv run pytest tests/test_imagegen_fake.py -v`
Expected: PASS (both tests).

- [ ] **Step 5: Commit**

```bash
git add pipeline/imagegen tests/test_imagegen_fake.py
git commit -m "feat: image-gen adapter interface with deterministic fake"
```

---

### Task 6: Image→3D engine interface + fake

**Files:**
- Create: `pipeline/engines/__init__.py`
- Create: `pipeline/engines/base.py`
- Create: `pipeline/engines/fake.py`
- Create: `tests/test_engines_fake.py`

**Interfaces:**
- Consumes: nothing from other tasks.
- Produces:
  - `class MeshRequest(BaseModel)` — `views: list[Path]`, `out_path: Path`, `options: dict = {}`.
  - `class MeshResult(BaseModel)` — `mesh_path: Path`.
  - `class MeshEngineAdapter(ABC)` — attr `name: str`; `def image_to_mesh(self, req: MeshRequest) -> MeshResult` (abstract).
  - `class FakeMeshEngine(MeshEngineAdapter)` — `name = "fake"`; writes a minimal placeholder `.glb` (a small deterministic byte payload) to `req.out_path`, returns `MeshResult`.

- [ ] **Step 1: Write the failing test**

`tests/test_engines_fake.py`:
```python
from pipeline.engines.base import MeshRequest, MeshResult
from pipeline.engines.fake import FakeMeshEngine


def test_fake_writes_glb(tmp_path):
    out = tmp_path / "model.glb"
    res = FakeMeshEngine().image_to_mesh(
        MeshRequest(views=[tmp_path / "front.png"], out_path=out)
    )
    assert isinstance(res, MeshResult)
    assert res.mesh_path == out
    assert out.exists()
    assert out.read_bytes().startswith(b"glTF")
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest tests/test_engines_fake.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'pipeline.engines'`.

- [ ] **Step 3: Write minimal implementation**

`pipeline/engines/__init__.py`: (empty file)

`pipeline/engines/base.py`:
```python
from abc import ABC, abstractmethod
from pathlib import Path

from pydantic import BaseModel


class MeshRequest(BaseModel):
    views: list[Path]
    out_path: Path
    options: dict = {}


class MeshResult(BaseModel):
    mesh_path: Path


class MeshEngineAdapter(ABC):
    name: str

    @abstractmethod
    def image_to_mesh(self, req: MeshRequest) -> MeshResult: ...
```

`pipeline/engines/fake.py`:
```python
from pipeline.engines.base import MeshEngineAdapter, MeshRequest, MeshResult


class FakeMeshEngine(MeshEngineAdapter):
    name = "fake"

    def image_to_mesh(self, req: MeshRequest) -> MeshResult:
        req.out_path.parent.mkdir(parents=True, exist_ok=True)
        # Minimal placeholder starting with the glTF magic so downstream
        # tooling recognizes the container type. Not a valid mesh; a stand-in.
        req.out_path.write_bytes(b"glTF\x02\x00\x00\x00FAKE-PLACEHOLDER")
        return MeshResult(mesh_path=req.out_path)
```

- [ ] **Step 4: Run test to verify it passes**

Run: `uv run pytest tests/test_engines_fake.py -v`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add pipeline/engines tests/test_engines_fake.py
git commit -m "feat: image-to-3D engine interface with fake placeholder"
```

---

### Task 7: Adapter registry

**Files:**
- Create: `pipeline/registry.py`
- Create: `tests/test_registry.py`

**Interfaces:**
- Consumes: `FakeImageGen`, `FakeMeshEngine`.
- Produces:
  - `def get_imagegen(name: str) -> ImageGenAdapter` — returns an instance; raises `KeyError` with available names on unknown.
  - `def get_mesh_engine(name: str) -> MeshEngineAdapter` — same contract.

- [ ] **Step 1: Write the failing test**

`tests/test_registry.py`:
```python
import pytest

from pipeline.engines.base import MeshEngineAdapter
from pipeline.imagegen.base import ImageGenAdapter
from pipeline.registry import get_imagegen, get_mesh_engine


def test_get_fake_imagegen():
    a = get_imagegen("fake")
    assert isinstance(a, ImageGenAdapter)
    assert a.name == "fake"


def test_get_fake_mesh_engine():
    e = get_mesh_engine("fake")
    assert isinstance(e, MeshEngineAdapter)
    assert e.name == "fake"


def test_unknown_raises():
    with pytest.raises(KeyError):
        get_imagegen("does-not-exist")
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest tests/test_registry.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'pipeline.registry'`.

- [ ] **Step 3: Write minimal implementation**

`pipeline/registry.py`:
```python
from pipeline.engines.base import MeshEngineAdapter
from pipeline.engines.fake import FakeMeshEngine
from pipeline.imagegen.base import ImageGenAdapter
from pipeline.imagegen.fake import FakeImageGen

_IMAGEGEN = {"fake": FakeImageGen}
_MESH = {"fake": FakeMeshEngine}


def get_imagegen(name: str) -> ImageGenAdapter:
    if name not in _IMAGEGEN:
        raise KeyError(f"unknown imagegen {name!r}; available: {sorted(_IMAGEGEN)}")
    return _IMAGEGEN[name]()


def get_mesh_engine(name: str) -> MeshEngineAdapter:
    if name not in _MESH:
        raise KeyError(f"unknown mesh engine {name!r}; available: {sorted(_MESH)}")
    return _MESH[name]()
```

- [ ] **Step 4: Run test to verify it passes**

Run: `uv run pytest tests/test_registry.py -v`
Expected: PASS (all three).

- [ ] **Step 5: Commit**

```bash
git add pipeline/registry.py tests/test_registry.py
git commit -m "feat: adapter registry for imagegen and mesh engines"
```

---

### Task 8: Species layout + approval gate

**Files:**
- Create: `pipeline/species.py`
- Create: `tests/test_species.py`

**Interfaces:**
- Consumes: nothing from other tasks.
- Produces:
  - `def species_dir(root: Path, name: str) -> Path` — `root / name` (name slugified: lowercased, spaces→hyphens).
  - `def turnaround_path(root: Path, name: str) -> Path` — `species_dir/turnaround.png`.
  - `def views_dir(root: Path, name: str) -> Path` — `species_dir/views`.
  - `def mesh_path(root: Path, name: str) -> Path` — `species_dir/model.glb`.
  - `def approved_marker(root: Path, name: str) -> Path` — `species_dir/APPROVED`.
  - `def mark_approved(root: Path, name: str) -> None` — creates the marker.
  - `def is_approved(root: Path, name: str) -> bool`.
  - `def list_species(root: Path) -> list[str]` — sorted names of immediate subdirectories.

- [ ] **Step 1: Write the failing test**

`tests/test_species.py`:
```python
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
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest tests/test_species.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'pipeline.species'`.

- [ ] **Step 3: Write minimal implementation**

`pipeline/species.py`:
```python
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
```

- [ ] **Step 4: Run test to verify it passes**

Run: `uv run pytest tests/test_species.py -v`
Expected: PASS (all four).

- [ ] **Step 5: Commit**

```bash
git add pipeline/species.py tests/test_species.py
git commit -m "feat: species on-disk layout and approval gate helpers"
```

---

### Task 9: Orchestration — generate, split, gated convert

**Files:**
- Create: `pipeline/pipeline.py`
- Create: `tests/test_pipeline.py`

**Interfaces:**
- Consumes: `Config`, `ArtBible`, `build_brief`, `get_imagegen`, `get_mesh_engine`, all `pipeline.species` helpers, `GenRequest`, `MeshRequest`.
- Produces:
  - `def generate_batch(cfg: Config, bible: ArtBible, names: list[str], refs: list[Path] = []) -> list[Path]` — for each name: build brief, write `species_dir/brief.txt` (the prompt), call the configured imagegen adapter writing to `species_dir`, return list of turnaround image paths.
  - `def split_views(image_path: Path, out_dir: Path, n: int) -> list[Path]` — split the image into `n` equal-width vertical slices saved as `view_0.png`..`view_{n-1}.png`; return their paths.
  - `def convert_batch(cfg: Config) -> list[Path]` — for each species under `cfg.species_path` that `is_approved`: split its turnaround into `cfg.views` views, call the configured mesh engine to `species_dir/model.glb`, return list of mesh paths. Unapproved species are skipped.

- [ ] **Step 1: Write the failing test**

`tests/test_pipeline.py`:
```python
from pathlib import Path

from PIL import Image

from pipeline.artbible import ArtBible, Palette
from pipeline.config import Config
from pipeline.pipeline import convert_batch, generate_batch, split_views
from pipeline.species import mark_approved, mesh_path


def _cfg(tmp_path):
    return Config(root=tmp_path)


def _bible():
    return ArtBible(
        style="cute low-poly", proportions="two heads", shading="flat",
        pose="A-pose", background="plain",
        palette=Palette(colors=["#112233"]),
    )


def test_generate_batch_writes_images_and_briefs(tmp_path):
    cfg = _cfg(tmp_path)
    paths = generate_batch(cfg, _bible(), ["slime", "bat"])
    assert len(paths) == 2
    for p in paths:
        assert p.exists()
        assert (p.parent / "brief.txt").exists()


def test_split_views(tmp_path):
    img = Image.new("RGB", (300, 100), (10, 20, 30))
    src = tmp_path / "t.png"
    img.save(src)
    out = split_views(src, tmp_path / "views", 3)
    assert [p.name for p in out] == ["view_0.png", "view_1.png", "view_2.png"]
    assert Image.open(out[0]).size == (100, 100)


def test_convert_batch_only_converts_approved(tmp_path):
    cfg = _cfg(tmp_path)
    generate_batch(cfg, _bible(), ["slime", "bat"])
    mark_approved(cfg.species_path, "slime")  # only slime approved

    meshes = convert_batch(cfg)

    assert meshes == [mesh_path(cfg.species_path, "slime")]
    assert mesh_path(cfg.species_path, "slime").exists()
    assert not mesh_path(cfg.species_path, "bat").exists()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest tests/test_pipeline.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'pipeline.pipeline'`.

- [ ] **Step 3: Write minimal implementation**

`pipeline/pipeline.py`:
```python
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
```

- [ ] **Step 4: Run test to verify it passes**

Run: `uv run pytest tests/test_pipeline.py -v`
Expected: PASS (all three).

- [ ] **Step 5: Commit**

```bash
git add pipeline/pipeline.py tests/test_pipeline.py
git commit -m "feat: gated-batch orchestration (generate, split, convert)"
```

---

### Task 10: Typer CLI

**Files:**
- Create: `pipeline/cli.py`
- Create: `tests/test_cli.py`

**Interfaces:**
- Consumes: `load_config`, `load_art_bible`, `generate_batch`, `convert_batch`, `mark_approved`.
- Produces: a Typer app `app` with commands:
  - `generate SPECIES... [--config PATH]` — loads config + art bible, runs `generate_batch`, prints each image path.
  - `approve NAME [--config PATH]` — marks a species approved.
  - `convert [--config PATH]` — runs `convert_batch`, prints each mesh path.
  - Default `--config` is `config.yaml` in the current directory.

- [ ] **Step 1: Write the failing test**

`tests/test_cli.py`:
```python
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
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest tests/test_cli.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'pipeline.cli'`.

- [ ] **Step 3: Write minimal implementation**

`pipeline/cli.py`:
```python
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
```

- [ ] **Step 4: Run test to verify it passes**

Run: `uv run pytest tests/test_cli.py -v`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add pipeline/cli.py tests/test_cli.py
git commit -m "feat: Typer CLI for generate/approve/convert flow"
```

---

### Task 11: Defaults, templates, README, full-suite green

**Files:**
- Create: `config.yaml`
- Create: `art-bible/art-bible.yaml`
- Create: `art-bible/palette.json`
- Create: `README.md`
- Create: `.gitignore`

**Interfaces:**
- Consumes: the whole package.
- Produces: a runnable default project + docs; no new code interfaces.

- [ ] **Step 1: Write default config and art-bible template**

`config.yaml`:
```yaml
# Adapter selection. Real providers land in a later plan.
imagegen_engine: fake   # fake | nano_banana | flux
mesh_engine: fake       # fake | trellis | meshy | tripo
views: 3
art_bible_dir: art-bible
species_dir: species
```

`art-bible/art-bible.yaml`:
```yaml
style: cute clean low-poly
proportions: roughly two heads tall, chunky readable silhouette
shading: flat toon, no PBR
pose: neutral A-pose, facing forward, arms slightly out
background: plain neutral, single flat color
views:
  - front
  - side
  - back
```

`art-bible/palette.json`:
```json
{ "colors": ["#2b2d42", "#8d99ae", "#edf2f4", "#ef233c", "#d90429"] }
```

`.gitignore`:
```gitignore
__pycache__/
*.pyc
.venv/
species/
!species/.gitkeep
```

- [ ] **Step 2: Write the README**

`README.md`:
```markdown
# 3D Asset Pipeline

Agent-driven pipeline that turns a locked art bible into consistent turnaround
images and then 3D meshes. See `docs/superpowers/specs/` for the design.

## Setup
```bash
uv sync
```

## Usage (fake adapters — no keys needed)
```bash
# 1. Generate a batch of species turnaround images
uv run python -m pipeline.cli generate slime bat skeleton

# 2. Review the images under species/<name>/turnaround.png, then approve
uv run python -m pipeline.cli approve slime

# 3. Convert only APPROVED species to meshes
uv run python -m pipeline.cli convert
```

## Configuration
Edit `config.yaml` to select adapters. `fake` adapters are the default and
require no API keys. Real providers (Nano Banana Pro, FLUX, Trellis, Meshy,
Tripo) arrive in a later plan and need keys.

## Tests
```bash
PYTHONHASHSEED=0 uv run pytest -q
```
```

- [ ] **Step 3: Run the entire suite**

Run: `PYTHONHASHSEED=0 uv run pytest -q`
Expected: all tests PASS, no failures.

- [ ] **Step 4: Smoke-run the CLI end to end**

Run:
```bash
uv run python -m pipeline.cli generate slime bat
uv run python -m pipeline.cli approve slime
uv run python -m pipeline.cli convert
```
Expected: `generate` prints two `turnaround.png` paths; `convert` prints exactly
one `model.glb` path (slime only). Confirm `species/bat/model.glb` does NOT exist.

- [ ] **Step 5: Commit**

```bash
mkdir -p species && touch species/.gitkeep
git add config.yaml art-bible README.md .gitignore species/.gitkeep
git commit -m "docs: default config, art-bible template, and README"
```

---

## Self-Review Notes

- **Spec coverage:** Stage 0 art bible (Task 3, 11) ✓; Stage 1 style anchor = the
  `refs` argument threaded through `generate_batch`/`GenRequest` ✓; Stage 2 batch
  generate (Task 9/10) ✓; Stage 3 review gate (Task 8 approval + Task 9 gated
  convert) ✓; Stage 4 image→3D via engine adapter (Task 6/9) ✓; adapter
  abstractions §8 (Tasks 5–7) ✓. **Stage 5 Godot unify is intentionally deferred**
  to the Godot-integration plan (see below), as are the real provider adapters.
- **Placeholder scan:** no TBD/TODO; all code shown in full.
- **Type consistency:** `GenRequest/GenResult`, `MeshRequest/MeshResult`,
  `SpeciesBrief`, and the `species.py` path helpers are referenced with identical
  names/signatures across Tasks 4–10.

## Follow-on Plans (not built here)

- **Plan 2 — Real provider adapters:** `nano_banana` + `flux` (imagegen) and
  `trellis` + `meshy` + `tripo` (engines), registered alongside the fakes. Needs
  Gemini / Replicate / (optional) Meshy·Tripo keys. Contract tests skip when a key
  is absent. Trellis self-host on the 4070 Super is the eventual free path.
- **Plan 3 — Godot integration (Stage 5):** toon + outline shaders, palette ramp,
  import scale/pivot conventions, `ProceduralAnim.gd`, and staging `.glb` into the
  Godot project.
```
