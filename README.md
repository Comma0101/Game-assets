# 3D Asset Pipeline

Agent-driven pipeline that turns a locked art bible into consistent turnaround
images and then 3D meshes. It now has two compatible lanes:

- the original species generate → approve → convert flow; and
- a manifest-driven generic asset control plane for Velvet Signal.

See `docs/VELVET_SIGNAL_PIPELINE.md` for the generic lane and
`docs/MIGRATION_FROM_SPECIES_PIPELINE.md` for the compatibility contract.

## Setup
```bash
uv sync
```

## Legacy species usage (fake adapters — no keys needed)
```bash
# 1. Generate a batch of species turnaround images
uv run python -m pipeline.cli generate slime bat skeleton

# 2. Review the images under species/<name>/turnaround.png, then approve
uv run python -m pipeline.cli approve slime

# 3. Convert only APPROVED species to meshes
uv run python -m pipeline.cli convert
```

These commands, `SpeciesBrief`, the `APPROVED` marker, and legacy horizontal-sheet
splitting retain their original behavior.

## Generic asset usage

Velvet Signal is described by `assets/velvet-signal/asset.yaml`. Named views are
authoritative; source sheets are reference-only unless a component explicitly sets
`input_layout: horizontal_sheet`.

```bash
# Validate and inspect a manifest without materializing external inputs
uv run python -m pipeline.cli asset validate \
  --manifest assets/velvet-signal/asset.yaml
uv run python -m pipeline.cli asset views base \
  --manifest assets/velvet-signal/asset.yaml

# After a real production export is validated, prepare an offline upload package
uv run python -m pipeline.cli asset package base \
  --provider meshy \
  --manifest /path/to/validated/asset.yaml \
  --source-root /path/to/validated/input \
  --output /path/to/packages

# Ingest an actual provider download; this command never creates provider output
uv run python -m pipeline.cli asset ingest-candidate /path/to/download.glb \
  --provider meshy \
  --package /path/to/packages/meshy/package-id/package.json \
  --output /path/to/candidates
```

Use `uv run python -m pipeline.cli asset --help` for approval, invalidation,
reconciliation, scorecard, and validation commands.

Generic approvals are immutable, hash-bound JSON records. Source or dependency
changes make them inactive through derived state and produce separate invalidation
events; approval files are never edited in place.

## Milestone boundary

Milestone A provides manifests, named views, approvals, manual provider packages,
candidate ingestion, and normal-Python validation. The repository does not contain a
fabricated Work export, provider result, Blender scene, rig, animation, or final GLB.

Milestone B remains blocked until the real GPT Work production export passes input
validation and receives an active, hash-bound `AI3D_INPUT_APPROVED` record. Normal
pytest does not import or require `bpy`.

## Configuration
Edit `config.yaml` to select legacy adapters. `fake` adapters are the default and
require no API keys. Real providers (Nano Banana Pro, FLUX, Trellis, Meshy,
Tripo) are not called by the generic Milestone A lane. Its Meshy, Tripo, Rodin, and
Trellis preparers create deterministic manual-upload inputs with no network access or
credentials.

## Tests
```bash
PYTHONHASHSEED=0 uv run pytest -q
```
