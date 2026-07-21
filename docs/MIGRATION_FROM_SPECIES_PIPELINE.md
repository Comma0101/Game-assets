# Migration from the Species Pipeline

## Compatibility promise

The generic asset lane is additive. Existing users continue to run:

```bash
uv run python -m pipeline.cli generate slime bat
uv run python -m pipeline.cli approve slime
uv run python -m pipeline.cli convert
```

`SpeciesBrief`, the `species/<name>/` layout, the `APPROVED` marker, deterministic
fake adapters, and legacy horizontal-sheet splitting retain their current behavior.
No existing species must be migrated to an asset manifest.

## Model mapping

| Species lane | Generic asset lane | Migration rule |
|---|---|---|
| `SpeciesBrief(name, prompt)` | `AssetBrief` | Add a separate model; do not widen `SpeciesBrief` into an unrelated production schema. |
| `species/<name>/` | `assets/<asset-id>/` | Parallel roots. Existing species paths remain unchanged. |
| One `turnaround.png` | Explicit named view records | Named views and their roles are authoritative. |
| Global `views: int` | Per-component named views | No generic ordering from filenames or directory iteration. |
| `split_views(..., n)` | Direct named inputs; opt-in sheet splitter | Generic splitting requires `input_layout: horizontal_sheet`. |
| `APPROVED` marker | Immutable approval records + invalidation events | Do not reinterpret or delete legacy markers. |
| One `model.glb` | Provider candidates, selected candidate, derived work, exports | Preserve originals and provenance. |
| `convert_batch()` | Manifest-driven package/ingest/validate flow | Keep the old loop and add new orchestration beside it. |

## Configuration

`config.yaml` remains the default species configuration. Velvet uses
`config/velvet-signal.yaml`, which points to `assets/velvet-signal/asset.yaml` and
declares provider package and validation policy. Loading a generic profile must not
change the defaults of `pipeline.config.Config` used by existing tests and commands.

## Adapter evolution

The current mesh adapter accepts `MeshRequest(views: list[Path], out_path: Path)` and
returns one `mesh_path`. Existing adapters and tests keep that contract.

Generic provider work needs named inputs and multiple provenance-bearing artifacts.
The implementation may add optional backward-compatible fields or adjacent generic
request/result models. It must not force legacy fake adapters to fabricate provider
metadata and must not label their test placeholder as a real candidate.

## Approval migration

There is no automatic conversion from `APPROVED` to generic approval. A marker only
means that a legacy species turnaround may enter `convert_batch()`. A generic approval
is valid only for the exact manifest, subject version, source hashes, and dependency
hashes recorded at creation.

Invalidation never edits an approval record. An event plus hash comparison determines
that the old approval is inactive, after which the new version needs its own approval.

## Horizontal sheets

Legacy generated turnarounds remain horizontally split into equal-width views using
the configured integer. For a generic asset:

- explicit named image files are used directly;
- source sheets remain audit/reference material by default; and
- splitting is legal only when the component explicitly declares
  `input_layout: horizontal_sheet` and the manifest supplies the semantic output view
  names.

## Rollout sequence

1. Keep the 23-test baseline green.
2. Add generic models and manifest loading without changing legacy models.
3. Add named views and explicit-layout checks.
4. Add append-only approvals, invalidation events, and derived validity.
5. Add offline provider package preparation.
6. Add real-file candidate ingestion and normal-Python validation.
7. Gate all Blender/rig/export work behind validated production input and an active
   `AI3D_INPUT_APPROVED` record.

The legacy lane can be deprecated only in a future, separately approved migration.
Nothing in the Velvet work schedules its removal.
