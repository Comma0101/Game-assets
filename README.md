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
