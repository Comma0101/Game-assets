# Velvet Signal Milestone A Test Report

Date: 2026-07-21

Branch: `feat/velvet-signal-pipeline`

## Result

Milestone A verification completed against the manifest-driven generic asset lane
while retaining the original species pipeline.

```bash
PYTHONHASHSEED=0 uv run pytest -q
```

```text
........................................................................ [ 62%]
...........................................                              [100%]
115 passed in 0.28s
```

Exit status: `0`. The original 23-test suite remains present; 92 tests cover the
generic manifest, named views, immutable approvals/invalidation, provider packages,
candidate ingestion, validation/scorecards, CLI, and Blender import boundary.

`git diff --check` also exited `0` with no output before this report was written.

## Environment

| Tool | Verified version |
|---|---|
| Python selected by uv | 3.13.1 |
| Project virtualenv Python | 3.13.1 |
| uv | 0.5.9 |
| Git LFS | 3.7.1 |

## CLI verification

`uv run python -m pipeline.cli --help` exited `0` and showed the unchanged legacy
commands `generate`, `approve`, and `convert`, plus the new `asset` group.

`uv run python -m pipeline.cli asset --help` exited `0` and showed:

- `validate` and `views`;
- `approve`, `approval-status`, `invalidate`, and `reconcile`;
- `package`;
- `ingest-candidate`;
- `init-scorecard`; and
- `validate-candidate`; and
- `validate-references`.

## Git LFS policy verification

`git check-attr filter` reported `lfs` for all requested examples:

```text
*.blend: filter: lfs
*.glb: filter: lfs
*.fbx: filter: lfs
assets/example/textures/a.png: filter: lfs
assets/example/previews/a.webp: filter: lfs
assets/example/provider.zip: filter: lfs
```

No production binaries were added during Milestone A.

## Behavioral evidence

The suite verifies that:

- `AssetManifest` and `AssetBrief` reject invalid proportions, dependency gaps, and
  dependency cycles;
- legacy mesh adapter requests/results remain valid while generic requests can carry
  ordered named inputs, provenance, and multiple artifact records;
- manifest list order, not filename order, controls semantic views;
- generic sheet splitting fails unless `input_layout: horizontal_sheet` is explicit;
- the legacy equal-width splitter remains operational;
- approvals and invalidations are append-only files;
- source, manifest, component-version, and upstream approval changes affect derived
  approval state;
- declared hashes are enforced for every named-view role, and top-level reference
  bytes participate in approval validity;
- changed or deleted sources create cause-specific invalidation evidence;
- approval/invalidation IDs are path-safe and verified against canonical record
  content when written or loaded;
- Meshy, Tripo, Rodin, and Trellis packages are offline, deterministic, hash-verified,
  and state that they contain no provider output;
- candidate ingestion requires a real existing file, preserves its original bytes,
  and records unknown metadata rather than inventing it;
- an out-of-range adult proportion is flagged for review, a juvenile assessment
  fails, and an unknown reference/candidate measurement remains unresolved;
- reference-set validation records the exact source hashes associated with its
  proportion and maturity evidence;
- a GLB-like header is not accepted as proof of geometry, topology, rig, animation,
  material, or runtime export quality; and
- importing every normal `pipeline` module does not import `bpy`.

## Milestone B gate

Milestone B has not started. The repository contains no fabricated GPT Work export,
provider candidate, Blender scene, visual evidence, rig, animation, or final GLB.

The gate remains: obtain the real GPT Work production export, validate its named
inputs and hashes, then create an active hash-bound `AI3D_INPUT_APPROVED` record. Only
after that gate may the actual provider bakeoff and Blender production work begin.
