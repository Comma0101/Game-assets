# Generic Prerendered 2D Lane

## Scope

This lane converts an approved animation source into efficient, transparent 2D
runtime assets. It is generic: any `AssetManifest` using `prerendered_2d` or `hybrid`
may use it. Velvet Signal is the first configured asset.

Milestone A provides data contracts and evidence validation only. It never fabricates
frames. Image inspection, Blender execution, and release artifact creation begin only
after their real input and approval gates.

## Modules

`pipeline/render2d/` intentionally has no `bpy` dependency:

- `manifests.py`: runtime animation manifests and per-frame timing;
- `profiles.py`: source-resolution and controlled downsampling plans;
- `frame_validation.py`: supplied visual/measurement evidence gates;
- `atlas.py`: deterministic atlas dimension and decoded-memory planning;
- `trimming.py`: stable union bounds across a clip;
- `reporting.py`: frame, occupancy, duration, disk, and memory reporting.

Future Blender scripts live behind the Milestone B boundary and use these contracts;
normal pytest does not import them.

## Fixed-camera policy

The locked camera specification records approval status, projection, semantic view,
angle, scale, normalized ground anchor, lighting profile, transparency, depth of
field, and bloom policy. The initial policy is:

- orthographic front or slight three-quarter view;
- transparent world background;
- fixed scale and ground anchor;
- consistent lighting and no camera motion;
- no cinematic depth of field;
- no permanent bloom dependency.

The precise angle and scale remain configurable and require an art lock. A camera
change creates a new source dependency and invalidates affected render approvals.

## Render profiles

Velvet's configured target character heights are 120, 160, 200, 240, and 280 px.
Render 120/160/200 profiles at 4x source height and 240/280 at 2x, then downsample with
the declared filter. A different asset may choose other validated profiles.

Source-frame dimensions and runtime canvas dimensions are separate concepts. Stable
union trimming retains a consistent clip canvas so breathing, hair, and accessories
do not shift the anchor frame to frame.

## Required frame gates

Measured evidence covers:

- alpha fringe on bright and dark backgrounds;
- frame-to-frame anchor and character-size stability;
- silhouette, face, hair, and texture flicker;
- loop and transition seams;
- background contamination and cropped accessories;
- foot placement and empty-canvas ratio;
- atlas padding and decoded memory;
- face, blink, gaze, mature identity, and silhouette readability; and
- whether the motion demands constant attention.

Missing evidence produces `review_required`; it is never treated as pass. A failed
required visual/comfort gate produces `fail`.

## Frame and performance budgets

Initial configurable targets are 12–24 fps, 6–15 second idle loops, 1–8 second
actions, and at least four pixels of atlas padding. Held timing and duplicate-frame
deduplication are allowed. Unnecessary 60 fps output is discouraged.

Reports capture source and unique frame counts, atlas dimensions, decoded RGBA memory,
disk size, duration, average occupancy, alpha bounds, and duplicate savings. Visual
quality evidence at target sizes remains separate from numeric resource reporting.

## CLI

```bash
uv run python -m pipeline.cli asset render2d validate-manifest animation.json
uv run python -m pipeline.cli asset render2d validate-frames frame-metrics.json
uv run python -m pipeline.cli asset render2d performance-report metrics.json \
  --output performance-report.json
```

These commands validate supplied contracts or evidence. They do not render, repair,
or invent image files.

They also do not grant the Blender gate. That requires a separate, human-authorized
`asset approve-inputs` record created only after the real source validation evidence
exists.
