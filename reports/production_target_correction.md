# Velvet Signal Production Target Correction

Date: 2026-07-21

Branch: `feat/velvet-signal-pipeline`

## Outcome

Velvet Signal now selects generic `prerendered_2d` delivery from a
`blender_3d_animation` source, with `glb_prototype` as an optional secondary output.
The primary target is a transparent, fixed-camera 2D desktop runtime with PNG frame
sequences, sprite atlases, and JSON animation manifests.

## Existing implementation retained unchanged in role

- legacy `generate`, `approve`, and `convert` commands;
- `SpeciesBrief`, legacy `APPROVED`, fake adapters, and horizontal-sheet splitting;
- `AssetManifest`, `AssetBrief`, explicit named views, and component orchestration;
- immutable approval/invalidation records and source/dependency hashing;
- Meshy, Tripo, Rodin, and Trellis offline package preparers;
- candidate ingestion, original-file preservation, scorecards, and provenance;
- Blender as a gated production source and optional GLB-compatible architecture;
- normal-Python/Blender import separation (`pytest` does not import `bpy`).

## Extended now

- generic delivery/source/secondary-output schemas;
- pending proportion art-lock semantics with adult identity still mandatory;
- fixed orthographic camera and five target render profiles;
- combined 3D/material/2D-overlay face strategies;
- animation planning, held timing, atlas/trimming/performance contracts;
- supplied-evidence validation for alpha, stability, flicker, seams, cropping,
  readability, comfort, and resource use;
- nested `asset render2d` validation/reporting CLI;
- asset-wide, source-hash-bound `AI3D_INPUT_APPROVED` creation and reconciliation;
- revised independent 2D desktop and realtime-3D readiness verdicts.

## Deprioritized for the first desktop prototype

- arbitrary-camera identity preservation and hero-asset hidden-surface polish;
- production realtime PBR geometry, multiple LODs, and complex realtime cloth;
- cinematic facial topology, ARKit blendshapes, speech visemes, and facial mocap;
- speech animation and user-controlled camera rotation;
- making GLB export a blocker for the primary desktop verdict.

These items are not deleted. They remain possible secondary/future work under the
independent realtime-3D evaluation.

## Not created

No GPT Work placeholder, provider mesh, Blender scene/result, frame, atlas, preview,
overlay, visual evidence, or readiness verdict was fabricated as part of the
correction.
