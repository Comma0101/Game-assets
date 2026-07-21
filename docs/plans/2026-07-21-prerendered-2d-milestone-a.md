# Prerendered 2D Delivery Milestone A Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Extend the generic asset control plane so a Blender 3D source can deliver canonical prerendered-2D runtime assets and optional realtime-3D artifacts without fabricating any production frames.

**Architecture:** Add validated source/delivery, camera, render-profile, face-strategy, animation-plan, and output models to `AssetManifest`; add a Blender-independent `pipeline/render2d/` package for runtime manifests, frame evidence, atlas planning, trimming, and reporting; extend the existing `asset` CLI with read-only/render-report validation commands. Keep all legacy species, provider, approval, and candidate paths operational.

**Tech Stack:** Python 3.12+, Pydantic v2, Typer, Pillow only when real image inspection is explicitly invoked later, pytest, Git LFS for generated visual/binary artifacts.

---

### Task 1: Delivery, face, and pending-art-lock schemas

**Files:**

- Modify: `pipeline/assets/models.py`
- Modify: `pipeline/assets/validation.py`
- Modify: `pipeline/engines/base.py`
- Modify: `tests/test_asset_manifest.py`
- Modify: `tests/test_candidate_validation.py`
- Modify: `tests/test_engines_fake.py`

**Red:** Add tests for the three delivery modes, required 2D spec on
`prerendered_2d`/`hybrid`, optional GLB output, fixed camera/profile uniqueness,
combined face methods, and `pending_art_lock` proportions that record but do not
enforce 3.0. Add candidate-disposition tests proving a fixed-view source may be
accepted while realtime-3D is not.

Run: `uv run pytest tests/test_asset_manifest.py tests/test_candidate_validation.py tests/test_engines_fake.py -q`

**Green:** Add frozen Pydantic models and backward-compatible defaults. An `approved`
proportion constraint requires a numeric target/range/reference; a pending constraint
does not. Preserve existing construction where possible while migrating the Velvet
template in Task 4.

**Verify:** Run the focused tests, then the full suite.

**Commit:** `feat: add generic prerendered delivery schemas`

### Task 2: Runtime animation manifests and render profiles

**Files:**

- Create: `pipeline/render2d/__init__.py`
- Create: `pipeline/render2d/manifests.py`
- Create: `pipeline/render2d/profiles.py`
- Create: `tests/test_render2d_manifests.py`
- Create: `tests/test_render2d_profiles.py`

**Red:** Test normalized anchors, 12–24 fps defaults, held/per-frame timing, straight
alpha, frame-count consistency, source-height calculation, required downsampling for
small targets, and deterministic JSON serialization.

**Green:** Implement `AnimationManifest`, `FrameTiming`, `RenderProfile`, and camera
helpers. Do not generate image files.

**Verify:** Focused tests plus full suite.

### Task 3: Frame gates, trimming, atlas planning, and reports

**Files:**

- Create: `pipeline/render2d/frame_validation.py`
- Create: `pipeline/render2d/trimming.py`
- Create: `pipeline/render2d/atlas.py`
- Create: `pipeline/render2d/reporting.py`
- Create: `tests/test_render2d_validation.py`
- Create: `tests/test_render2d_reporting.py`

**Red:** Cover every required 2D gate, status precedence, target readability at
160/200 px, alpha on light/dark backgrounds, anchor/size stability, loop/transition
seams, atlas padding, occupancy, unique-frame count, decoded RGBA memory, duration,
and duplicate-frame savings.

**Green:** Implement evidence schemas and deterministic calculations over supplied
metrics. Unknown evidence is review-required; it is never treated as pass.

**Verify:** Focused tests plus full suite.

**Commit Tasks 2–3:** `feat: add prerendered 2D runtime contracts`

### Task 4: Velvet manifest/config and CLI

**Files:**

- Modify: `assets/velvet-signal/asset.yaml`
- Modify: `config/velvet-signal.yaml`
- Modify: `pipeline/cli.py`
- Modify: `tests/test_asset_cli.py`
- Create: `assets/velvet-signal/runtime_2d/README.md`

**Red:** Assert Velvet selects `prerendered_2d`, uses
`blender_3d_animation`, includes `glb_prototype` only as secondary, has the five
target profiles plus high-resolution sources, carries all three face strategies, and
plans the first eight actions in the required milestone order. Assert CLI validation
of animation manifests and frame reports.

**Green:** Update templates and add a nested `asset render2d` CLI group. Do not add
frames, atlases, previews, or Blender outputs.

**Verify:** Manifest/CLI tests plus full suite.

**Commit:** `feat: configure Velvet Signal for prerendered 2D`

### Task 5: Operator docs and revised Milestone B plan

**Files:**

- Modify: `docs/VELVET_SIGNAL_PIPELINE.md`
- Create: `docs/PRERENDERED_2D_LANE.md`
- Create: `docs/BLENDER_TO_SPRITES.md`
- Create: `docs/FACE_OVERLAY_WORKFLOW.md`
- Create: `docs/RUNTIME_2D_ASSET_FORMAT.md`
- Create: `docs/WHY_NOT_REALTIME_3D_FIRST.md`
- Modify: `docs/MIGRATION_FROM_SPECIES_PIPELINE.md`
- Modify: `README.md`
- Create: `docs/plans/2026-07-21-velvet-signal-milestone-b-prerendered-2d.md`
- Modify: `reports/milestone_a_test_report.md`

Document the VPet-derived experiential benchmark without claiming code/content from
VPet, fixed-camera/render policy, face strategies, non-destructive corrections,
runtime format, validation gates, performance reports, independent readiness verdicts,
and reduced Blender scope.

The Milestone B plan must create the requested Blender scripts only after validated
real inputs are present. It must require viewport evidence plus high-resolution,
280/200/160 px, light/dark, atlas, manifest, and seam evidence for the first three
actions before adding the next five.

**Verify:** `git diff --check`, full pytest, CLI help, YAML load, and LFS attributes.

**Commit:** `docs: retarget Velvet Signal delivery to prerendered 2D`
