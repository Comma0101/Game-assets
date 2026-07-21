# Migration from the Species Pipeline

## Compatibility promise

The generic asset lane is additive. Existing users continue to run:

```bash
uv run python -m pipeline.cli generate slime bat
uv run python -m pipeline.cli approve slime
uv run python -m pipeline.cli convert
```

`SpeciesBrief`, `species/<name>/`, the legacy `APPROVED` marker, deterministic fake
adapters, and legacy horizontal-sheet splitting keep their behavior. No existing
species must migrate to an asset manifest.

## Contract mapping

| Species lane | Generic asset lane | Migration rule |
|---|---|---|
| `SpeciesBrief(name, prompt)` | `AssetBrief` | Separate model; do not widen the legacy type. |
| `species/<name>/` | `assets/<asset-id>/` | Parallel roots; species paths do not move. |
| One `turnaround.png` | Explicit named views | Semantic names and manifest list order are authoritative. |
| Global `views: int` | Per-component named views | Never infer generic meaning from filenames. |
| Equal-width splitter | Direct inputs or opt-in sheet split | Generic sheets require `input_layout: horizontal_sheet`. |
| `APPROVED` marker | Immutable records + invalidation events | Do not reinterpret or delete legacy markers. |
| One `model.glb` | Multiple source, candidate, 2D, 3D, and preview artifacts | Preserve original bytes, hashes, and provenance. |
| Static mesh conversion | Source mode + delivery mode | A Blender animation source can deliver 2D, 3D, or hybrid outputs. |
| `convert_batch()` | Manifest-driven orchestration | Keep the old loop and add generic operations beside it. |

## Delivery modes

Generic assets declare one of `realtime_3d`, `prerendered_2d`, or `hybrid`. This does
not change legacy `convert`. Velvet Signal uses `prerendered_2d` with
`blender_3d_animation` as its source and `glb_prototype` as a secondary output.

The generic result model therefore permits several provenance-bearing artifacts
instead of treating one output mesh path as universal. Existing mesh adapters and
fake adapters retain their prior request/result construction and are not asked to
invent render or provider metadata.

## Approvals

There is no automatic conversion from legacy `APPROVED` to a generic approval. A
legacy marker only authorizes its existing species conversion. A generic approval is
valid for exact subject, manifest, source, and dependency hashes.

Invalidation never edits an approval. A separate event and live hash comparison make
the prior record inactive, after which the changed version needs a new approval.

## Configuration and rollout

`config.yaml` remains the default species configuration. Velvet uses
`config/velvet-signal.yaml` and `assets/velvet-signal/asset.yaml`. Loading that profile
does not alter `pipeline.config.Config` defaults.

The additive rollout is:

1. preserve the original 23 tests and legacy commands;
2. load generic manifests and named inputs;
3. add immutable approvals and dependency invalidation;
4. prepare offline provider packages and ingest real candidates;
5. model source/delivery modes and prerendered-2D runtime contracts;
6. gate Blender work on validated real production input and active approval;
7. derive canonical 2D runtime outputs and optional realtime artifacts from the same
   source graph.

Nothing in the Velvet work schedules removal of the species lane. Equal-width
`split_views` may be deprecated later as a *generic default*, but remains supported
for legacy use and explicitly declared generic sheets.
