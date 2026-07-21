# ADR 0001: Prerendered 2D Is Velvet Signal's Primary Delivery Mode

Date: 2026-07-21

Status: accepted

## Context

The generic asset lane was designed to preserve the species workflow while enabling
component manifests, named views, provider candidates, approvals, provenance, and
Blender production. Its initial production discussion treated GLB as the likely final
Velvet Signal deliverable.

The corrected product benchmark is a low-cost, high-life-density 2D desktop
companion. Arbitrary-camera realtime 3D is not required to achieve that experience.

## Decision

Generalize generic assets with `delivery_mode`, `source_mode`, and optional secondary
outputs. Velvet Signal selects `prerendered_2d`, uses Blender 3D animation as its
production source, and treats GLB as optional.

The primary runtime artifacts are transparent PNG frame sequences, sprite atlases,
and JSON animation manifests. Fixed-camera rendering, optional non-destructive 2D
face correction, target-size validation, and performance reports form a generic 2D
delivery lane.

The `B — 3.0 heads` value is `pending_art_lock`. Adult identity remains mandatory;
the pending value is measurable provenance but is not automatically enforced.

## Consequences

- Existing manifests, named views, provider adapters, approvals, ingestion, and
  Blender-compatible contracts remain useful and unchanged in role.
- A candidate can pass as an animation/fixed-view source while failing a realtime
  hero-asset evaluation.
- Blender effort is optimized for a locked camera and required actions without
  concealing catastrophic defects.
- Realtime 3D and the 2D desktop prototype receive independent readiness verdicts.
- ARKit blendshapes, speech visemes, LODs, advanced realtime cloth, arbitrary-camera
  identity, and a production GLB are deprioritized for the first prototype.
- No real frames, provider meshes, Blender results, or visual evidence are created
  until the validated production inputs exist.

## Supersession

This decision supersedes only the realtime-first delivery assumption in earlier
Velvet planning. It does not supersede or remove the parallel generic asset
architecture or the legacy species lane.
