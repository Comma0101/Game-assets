# Runtime 2D Asset Format

## Canonical artifacts

Each action has transparent PNG frames, a JSON animation manifest, and a sprite atlas
when practical. PNG frames remain canonical even when an atlas exists. WebP/video are
preview formats only. Source Blender actions and optional GLB artifacts remain
production/archive inputs rather than the only runtime source.

```text
assets/<asset-id>/runtime_2d/<animation>/
  source_frames/
  corrections/
  frames/
    000000.png
    000001.png
  atlas.png
  animation.json
  reports/
    frame-validation.json
    performance-report.json
```

## Animation manifest

The version-one contract contains a lowercase snake-case name, 12–24 fps, loop flag,
source and unique frame counts, normalized anchor, interruptibility, attention level,
straight alpha, Blender source action, frames directory and/or atlas, and optional
per-frame timing.

```json
{
  "schema_version": 1,
  "name": "idle_observing",
  "fps": 18,
  "loop": true,
  "frame_count": 144,
  "unique_frame_count": 120,
  "anchor": [0.5, 1.0],
  "interruptible": true,
  "attention_level": "low",
  "atlas": "atlas.png",
  "frames_directory": "frames",
  "alpha_mode": "straight",
  "source_action": "VEL_IDLE_Observing",
  "frame_timings": []
}
```

When `frame_timings` is present, it has one entry per playback frame and each entry
names a frame plus positive `duration_ms`. This represents stepped/held timing without
duplicating identical PNG bytes.

## Coordinate and alpha rules

Anchors use normalized canvas coordinates. Velvet's initial ground anchor is
`[0.5, 1.0]`. Clip trimming uses stable union bounds; per-frame trimming must not make
the character jump. Runtime texture sampling must honor declared atlas padding.

Version one uses straight alpha. Validation includes bright- and dark-background
composites to catch halos and background contamination.

## Performance report

Report source and unique frame counts, atlas width/height, decoded RGBA bytes, disk
size, duration, average frame occupancy, alpha bounds, and duplicate savings. Decoded
memory is `atlas_width * atlas_height * 4` for one resident RGBA atlas; runtime engines
may add their own allocator/format overhead.

Performance evidence does not replace visual evidence. A small atlas still fails if
the face is unreadable, the anchor drifts, or alpha halos are severe.

## Versioning and provenance

Runtime artifacts are derived from exact source scene, action, camera, render profile,
face state/correction, and tool versions. Preserve their hashes and dependency edges.
Changing any dependency creates new artifacts and invalidates prior approvals through
derived state; do not mutate an approved runtime set in place.
