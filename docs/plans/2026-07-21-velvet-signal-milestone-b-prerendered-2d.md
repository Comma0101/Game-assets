# Velvet Signal Milestone B: Prerendered 2D Production Plan

Date: 2026-07-21

Status: blocked on real production input

## Entry criteria

Do not execute this plan until all conditions are true:

1. The real GPT Work production export is available; no placeholder is acceptable.
2. Explicit named views, hashes, dimensions, color space, and component coverage pass
   input validation and multiview consistency review.
3. The adult identity and current pending proportion status are recorded without
   applying a fabricated 3.0-head deformation.
4. A hash-bound `AI3D_INPUT_APPROVED` record is active.
5. Provider/license terms needed for the planned use are known or explicitly marked
   for review.

## Production sequence

### 1. Validate and approve real input

Materialize the Work package outside committed asset storage first. Verify every
declared named view and source hash, produce the consistency report, create the actual
provider upload packages, and approve the exact input version. Any byte or manifest
change invalidates the approval and returns this phase to review.

### 2. Run the real provider bakeoff

Upload deterministic packages to selected providers by hand or through separately
approved credentialed adapters. Download actual output; never create stand-in meshes.
Ingest originals unchanged with parameters, provider/model version, package link,
hashes, and license evidence.

Score each candidate for body volume, silhouette, clothing/hair mass, poseability,
fixed-camera render quality, and cleanup cost. Assign one or more supported
dispositions. Realtime-3D failure does not preclude animation-source acceptance.

### 3. Select production sources

Select the real candidate(s) or reference combination for fixed-view animation.
Record exact selected hashes and immutable approval. Keep all rejected/original files
and scorecards. A selection change invalidates every dependent Blender/render asset.

### 4. Build the Blender source

Create the master scene, reconstruct the visible body and component masses, clean
topology needed for deformation, establish UVs/materials, attach the Communicator,
and add a basic humanoid rig plus coat/hair secondary controls. Add only the facial
control needed for readable adult identity, eyes, blink, gaze, and subtle expressions.

Optimize for the approved fixed camera without concealing catastrophic geometry.
Normal pytest remains Blender-free; Blender/version checks run in a separate suite.

### 5. Lock sprite rendering

Implement and validate:

```text
blender/scripts/setup_sprite_camera.py
blender/scripts/setup_transparent_render.py
blender/scripts/render_action_frames.py
blender/scripts/render_face_variants.py
blender/scripts/validate_frame_alignment.py
blender/scripts/export_sprite_atlas.py
```

Lock orthographic camera, scale, ground anchor, transparent world, lighting, and no
camera motion/DOF/permanent bloom. Version and hash the camera/profile state.

### 6. Produce the first three actions

Create:

1. `idle_observing`
2. `signal_reading`
3. `picked_up_and_released`

For each, retain Blender viewport evidence, immutable high-resolution transparent
source frames, 280/200/160 px previews, bright/dark composites, atlas, animation
manifest, and loop/transition report. Use 12–24 fps and held-frame timing where it
improves subtlety or resource use.

### 7. Apply non-destructive face/detail correction

Combine minimal 3D, material state, and 2D overlay methods as needed. Preserve source
frame, correction layers/record, and final composite. Bind output to all upstream
hashes. Review adult identity and facial flicker at each required target height.

### 8. Pack and validate runtime artifacts

Use stable bounds and adequate padding. Report source/unique frames, atlas dimensions,
decoded memory, disk size, duration, occupancy, alpha bounds, and target preview
quality. Validate every required alpha, stability, flicker, seam, crop, comfort, and
readability gate.

### 9. Expand behavior library

Only after the first three pass, add `edge_sitting`, `focus_loop`, `sleep_loop`,
`welcome_back`, and `completion_ritual` using the same evidence contract.

### 10. Handoff and optional GLB

Deliver canonical PNG sequences, practical atlases, JSON animation manifests, source
actions, reports, and provenance to the desktop runtime. Optionally export and test a
GLB for archive/prototype use.

## Verdicts

`READY FOR 2D DESKTOP RUNTIME PROTOTYPE` requires the first three actions, canonical
runtime artifacts, target-size visual gates, alpha/stability/seam checks, performance
reports, and active approvals.

`READY FOR REALTIME 3D BAKEOFF` separately requires a suitable realtime candidate and
its own geometry/material/rig/export evidence. Neither verdict implies the other.

## Explicitly prohibited shortcuts

Do not fabricate Work files, provider candidates, Blender screenshots, frames,
atlases, preview composites, score results, license evidence, or readiness verdicts.
Do not make optional GLB success block an otherwise valid 2D handoff.
