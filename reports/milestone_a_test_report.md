# Velvet Signal Milestone A Test Report

Date: 2026-07-21

Branch: `feat/velvet-signal-pipeline`

## Result

The manifest-driven generic asset lane, including the prerendered-2D delivery
contracts, passes the deterministic suite while retaining the original species lane.

```bash
PYTHONHASHSEED=0 uv run pytest -q
```

```text
........................................................................ [ 44%]
........................................................................ [ 89%]
.................                                                        [100%]
161 passed in 0.35s
```

Exit status: `0`. The original 23 tests remain present. Added coverage includes
generic manifests and named views, immutable approvals/invalidation, offline provider
packages, real-file candidate ingestion, candidate dispositions, pending proportion
art lock, fixed camera/render profiles, face strategies, animation manifests,
per-frame timing, frame gates, trimming, atlas planning, performance reports, CLI,
and the Blender import boundary.

`git diff --check` exited `0` with no output before the implementation commit.

## Environment

| Tool | Verified version |
|---|---|
| Python selected by uv | 3.13.1 |
| Project virtualenv Python | 3.13.1 |
| uv | 0.5.9 |
| Git LFS | 3.7.1 |

## CLI verification

Top-level help still shows `generate`, `approve`, and `convert`, plus the additive
`asset` group. Generic help includes manifest/views, approval/invalidation,
provider-package, candidate/scorecard, reference validation, and `render2d` commands.
`approve-inputs` creates the hash-bound asset-wide Milestone B gate; it does not alter
component approval behavior.

`asset render2d --help` exposes `validate-manifest`, `validate-frames`, and
`performance-report`. These validate supplied evidence and never import Blender or
generate image output.

## Git LFS policy

The requested `.blend`, `.glb`, `.fbx`, asset texture/preview image, and provider
archive patterns resolve to the `lfs` filter. No production binary or rendered asset
was added during Milestone A.

## Behavioral evidence

The suite verifies that:

- legacy commands, `SpeciesBrief`, `APPROVED`, fake adapters, and equal-width splitting
  retain their behavior;
- generic sheets split only under explicit `input_layout: horizontal_sheet`;
- named views and exact source hashes are authoritative;
- approval and invalidation records are immutable and content-verified;
- current hashes and upstream state derive approval validity;
- the asset-wide input gate binds all component/reference bytes and reconciles a
  changed input into a separate cause-specific invalidation event;
- provider packages are deterministic, provider-specific, offline, and contain no
  claimed provider output;
- candidate ingestion preserves actual original bytes and unknown metadata;
- candidates may pass for fixed-view/animation/reference roles independently of a
  realtime-3D disposition;
- pending `B — 3.0 heads` provenance is recorded without numeric rejection or body
  deformation, while juvenile identity still fails;
- runtime manifests support held timing, straight alpha, stable anchors, frame
  sequences, and atlases;
- supplied frame evidence covers readability, alpha, stability, flicker, seams,
  contamination, cropping, comfort, and padding;
- reports calculate frame counts, atlas memory, duration, occupancy, bounds, disk
  size, and duplicate savings; and
- importing normal `pipeline` modules does not import `bpy`.

## Milestone B gate

Milestone B has not started. There is no fabricated GPT Work export, provider
candidate, Blender scene, visual evidence, rig, animation, rendered frame, atlas, or
GLB. The gate remains a validated real Work export plus an active hash-bound
`AI3D_INPUT_APPROVED` approval.

The primary future verdict is `READY FOR 2D DESKTOP RUNTIME PROTOTYPE`; the optional
`READY FOR REALTIME 3D BAKEOFF` verdict is independent.
