# Generic Prerendered 2D Delivery Lane Design

Date: 2026-07-21

Status: approved production-target correction

## Decision

Keep the manifest-driven generic asset architecture and add delivery modes rather
than replacing the realtime-3D-compatible lane. A generic asset can declare
`realtime_3d`, `prerendered_2d`, or `hybrid`. Velvet Signal declares
`prerendered_2d`; its production source is Blender 3D animation, and an archival GLB
prototype is optional.

The experiential benchmark is VPet's high-quality, low-cost 2D desktop presentation:
many readable animation states, transparent compositing, tactile interaction, smooth
transitions, strong perceived life density, and long-term visual comfort. Arbitrary-
camera realtime 3D fidelity is not the primary acceptance standard.

## Production flow

```text
approved character art
  -> optional AI-generated 3D volume
  -> Blender cleanup, basic rig, and animation source
  -> locked fixed-camera transparent rendering
  -> non-destructive face/detail correction
  -> PNG frame sequences and sprite atlases
  -> JSON animation manifests
  -> 2D desktop runtime
```

The same 3D source may also produce previews, marketing renders, and optional
realtime/archival GLB artifacts. Provider candidates are scored independently for
animation-source, fixed-view, body-volume, hair-mass, material-reference, and
realtime-3D dispositions.

## Generic schema

`AssetManifest` gains top-level source/delivery declarations and an optional
prerendered-2D specification. The 2D specification contains:

- a versioned orthographic camera with configurable approval status and angle;
- transparent-background, fixed-scale, fixed-anchor, lighting, depth-of-field, and
  bloom policies;
- target-height render profiles for 120, 160, 200, 240, and 280 px plus 2x/4x source
  resolution and a controlled downsampling filter;
- canonical and optional outputs;
- face production methods and required states;
- planned animation actions and their milestone/evidence requirements; and
- configurable frame, duration, atlas, and memory budgets.

Runtime animation manifests support straight alpha, normalized anchors, per-frame
durations, loop/interruptibility/attention metadata, source actions, frame sequences,
and optional atlases. PNG sequences and JSON manifests are canonical; animated WebP
or video remains preview-only.

## Proportion correction

The `B — 3.0 heads` text remains provenance, not an approved deformation target.
`ProportionConstraint.status` is `pending_art_lock`; target/range may be absent until
the final production reference explicitly approves them. Validators continue to
record measurements and always enforce adult identity, but they do not reject or
rescale a candidate for missing a pending numeric target.

Readability is evaluated at the intended fixed camera and 160–280 px through framing,
silhouette, eyes/face shapes, overlays, posing, and controlled rendering. Numeric
proportion enforcement begins only after an immutable art-lock approval identifies
the target, range, method, and exact reference hashes.

## Face production

The generic 2D lane supports any combination of minimal 3D controls, texture/material
face states, and post-render 2D overlays. The first desktop prototype needs readable
adult identity, eyes, blink, gaze, and subtle emotion at target size; it does not need
ARKit blendshapes, speech visemes, cinematic topology, or arbitrary-angle realism.

Post-render work is non-destructive. Every corrected frame retains the original
render, correction layer, final composite, and provenance.

## Validation and evidence

Milestone A adds normal-Python schemas and deterministic calculations only. It does
not fabricate frames. Frame reports accept measured evidence and evaluate alpha
fringe, anchor/size stability, silhouette/face/hair flicker, texture crawling, seams,
background contamination, cropping, foot placement, empty canvas, atlas padding,
memory, and target-size readability.

Normal pytest never imports `bpy`. Blender scripts and visual evidence remain
Milestone B work after real input and candidate gates are active.

## Milestone B correction

The primary sequence is input validation, candidate ingestion, fixed-view source
selection, Blender reconstruction/basic rig, the first three actions, transparent
rendering, face correction, atlas packing, 160–280 px validation, and runtime handoff.

The independent primary verdict is `READY FOR 2D DESKTOP RUNTIME PROTOTYPE`. The
secondary `READY FOR REALTIME 3D BAKEOFF` verdict may be reached separately and does
not block the desktop prototype.
