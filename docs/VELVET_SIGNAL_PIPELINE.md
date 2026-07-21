# Velvet Signal Generic Asset Pipeline

## Product target and architecture

Velvet Signal uses the parallel generic asset lane rooted at
`assets/velvet-signal/asset.yaml`. The existing species lane remains operational with
its generate → approve → convert behavior.

The primary product target is a high-quality 2D desktop companion. The experiential
benchmark is the presentation standard associated with VPet: readable character art,
many animation states, transparent compositing, tactile interaction, autonomous daily
behavior, smooth transitions, high perceived life density, low runtime cost, and
long-term visual comfort. This is a benchmark for experience, not an assertion that
Velvet Signal copies VPet assets or implementation.

Velvet Signal declares:

```yaml
delivery_mode: prerendered_2d
source_mode: blender_3d_animation
secondary_outputs: [glb_prototype]
```

These are generic manifest choices. Other assets may select `realtime_3d` or `hybrid`.
The realtime-compatible provider and Blender architecture is retained.

## Production flow

```text
approved character art
  -> optional AI-generated 3D volume
  -> Blender cleanup, rig, and actions
  -> locked fixed-camera transparent rendering
  -> non-destructive face/detail correction
  -> PNG frame sequences + sprite atlases + JSON animation manifests
  -> 2D desktop runtime
```

The Blender scene is the primary source asset. It may also produce previews,
marketing renders, and an optional archival or prototype GLB. A realtime verdict is
independent and does not block the desktop runtime verdict.

## Milestones and input gate

Milestone A is the reproducible control plane: manifest schemas, named inputs,
immutable approvals, deterministic manual provider packages, candidate ingestion and
scorecards, render profiles, runtime 2D contracts, validation reports, CLI commands,
and operator documentation. It does not claim that a provider ran or that a Blender
render exists.

Milestone B begins only after the real GPT Work production export is present, passes
input validation, and receives an active `AI3D_INPUT_APPROVED` approval bound to its
exact source and manifest hashes. Placeholder Work files, provider meshes, `.blend`
files, frames, rigs, animations, or GLBs cannot satisfy that gate.

Milestone B's primary verdict is:

```text
READY FOR 2D DESKTOP RUNTIME PROTOTYPE
```

The independent secondary verdict is:

```text
READY FOR REALTIME 3D BAKEOFF
```

## On-disk layout

```text
assets/velvet-signal/
  asset.yaml
  approvals/{records,invalidations}/
  packages/<provider>/<package-id>/
  candidates/<provider>/<candidate-id>/
    original/
    candidate.json
    scorecard.json
  work/
  runtime_2d/<animation>/
    source_frames/       # immutable high-resolution renders
    corrections/        # non-destructive layers and provenance
    frames/              # final canonical PNG frames
    atlas.png
    animation.json
    reports/
  exports/               # validated release artifacts only
```

Raw production inputs remain external and uncommitted until approved for repository
storage. Relative paths keep manifests portable; SHA-256 hashes identify content.

## Inputs, components, and views

`AssetManifest` holds a stable asset identity, `AssetBrief`, delivery/source modes,
versioned components, explicit named views, dependencies, approvals, optional
prerendered-2D specifications, and secondary outputs.

Named views are authoritative. A filename number never establishes meaning or order.
A generic sheet may be split only when its component explicitly declares:

```yaml
input_layout: horizontal_sheet
```

Source sheets default to audit/reference material and are never split implicitly.

## Proportion and identity lock

`B — 3.0 heads` remains historical provenance, not a mandatory geometry rule. Until
the final production reference explicitly locks a measurable target, Velvet declares:

```yaml
proportions:
  status: pending_art_lock
  provenance_label: "B — 3.0 heads"
  target_head_ratio: null
  allowed_range: null
  measurement_method: total_height_divided_by_crown_to_chin
  maturity_constraint: adult
  approved_reference: null
  auto_rescale_on_conflict: false
```

Measurements are still recorded, but the pending number is not enforced and never
triggers automatic deformation. The mandatory constraints are unmistakably adult
identity, a mature face, stable silhouette and identity, and readability at the
target desktop size. Readability may come from camera, framing, output resolution,
face shapes, overlays, silhouette control, and posing.

When art direction locks the ratio, a new manifest version supplies a target, range,
method, and exact approved reference. That change invalidates hash-bound dependent
approvals and requires new approval records.

## Provider candidates

Offline preparers for Meshy, Tripo, Rodin, and Trellis consume semantic named views
and emit deterministic provider-specific upload packages. They do not call provider
APIs, contain credentials, or fabricate output. Candidate ingestion accepts only a
real provider download, preserves its bytes, and records its hashes, parameters,
package provenance, model/version when known, and license evidence.

Candidates are evaluated for body volume, silhouette, clothing and hair mass,
poseability, fixed-camera render quality, and Blender cleanup cost. A candidate may
receive one or more dispositions:

- `accept_as_animation_source`
- `accept_as_fixed_view_render_source`
- `accept_as_body_volume_reference`
- `accept_as_hair_mass_reference`
- `accept_as_material_reference`
- `accept_as_realtime_3d_candidate`
- `reject`

A model can fail as a realtime hero asset and still pass as a fixed-view animation
source. Perfect arbitrary-angle identity, final facial topology, production-ready
blendshapes, and final realtime PBR geometry are not prerequisites for the primary
2D lane.

## Face strategy

The source may combine minimal 3D controls, texture/material face states, and
post-render 2D overlays. The prototype acceptance test is recognizable adult Velvet
Signal identity with readable eyes, blink, gaze, and subtle emotion at 160–280 px.
ARKit blendshapes, speech visemes, facial mocap, and a cinematic facial rig are not
required.

Post-render correction is non-destructive: retain the original render, correction
layer, final composite, and correction provenance. See `FACE_OVERLAY_WORKFLOW.md`.

## Fixed camera and runtime outputs

The initial camera policy is orthographic, transparent, fixed-scale, fixed-anchor,
consistently lit, without camera motion, cinematic depth of field, or a permanent
bloom dependency. Exact angle, scale, and elevation remain configurable and
`pending_art_lock` until visual approval.

Profiles target character heights of 120, 160, 200, 240, and 280 px. Source frames
render at 2x or 4x target height and are downsampled with a controlled filter. The
production source is never rendered directly at 120 px.

Canonical runtime outputs are transparent PNG sequences, practical sprite atlases,
and JSON animation manifests. WebP/video previews and GLB are optional; animated WebP
is never the only canonical source. See `RUNTIME_2D_ASSET_FORMAT.md`.

## Approvals and invalidation

Generic approvals are append-only. Each record binds an exact subject version,
manifest hash, source/dependency hashes, upstream approval IDs, approver, timestamp,
and evidence. Approval files are never edited or deleted.

When a source, manifest, selected candidate, or derived artifact changes, a separate
invalidation event records the affected approval and exact dependency cause. Active
state is derived from event history, current hashes, and active upstream approvals.
A changed version needs a new approval record.

## CLI and Blender boundary

The generic lane is under `asset`; legacy top-level commands stay unchanged. In
addition to manifest, approval, provider, ingestion, and scorecard commands,
`asset render2d` validates animation manifests and supplied frame evidence and writes
deterministic performance reports.

After validating the real materialized source set, create the asset-wide gate with
`asset approve-inputs`. The resulting immutable record uses the manifest's declared
gate kind (`AI3D_INPUT_APPROVED` for Velvet), the asset version, every input/reference
hash, approver, and evidence. Existing `approval-status`, `reconcile`, and `invalidate`
commands work for both asset-wide and component records.

Normal pytest and ordinary CLI commands never import `bpy`. Blender automation is a
separate Milestone B boundary after the real-input gate. The source scene needs a
coherent body, readable hair/clothing, a basic humanoid rig, coat/hair secondary
controls, Communicator attachment, and enough facial control for the required
renders. It does not initially require hidden-surface perfection, arbitrary-camera
presentation, multiple LODs, complex realtime cloth, speech animation, or user camera
rotation.
