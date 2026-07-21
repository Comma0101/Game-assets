# Repository Reuse Audit

Date: 2026-07-21

Branch: `feat/velvet-signal-pipeline`

Scope: the existing species pipeline and the approved parallel generic asset lane

## Executive finding

The repository already has a small, tested orchestration spine that should remain
intact. Velvet Signal does not fit the species-only data model, but it does fit the
existing adapter and orchestration patterns. The migration will add a generic asset
lane rooted at `assets/<asset-id>/asset.yaml`; it will not replace the legacy species
lane.

No existing module is wholly unusable. Several current data shapes are incompatible
with Velvet Signal when treated as generic defaults, so those shapes will remain the
legacy contract while additive generic contracts are introduced.

## Classification definitions

- **REUSE UNCHANGED**: keep the current public behavior and call sites operational.
- **EXTEND**: preserve current behavior while adding fields, entry points, or adjacent
  modules.
- **DEPRECATE LATER**: keep operational now, but stop presenting it as the generic
  default.
- **INCOMPATIBLE**: do not use this shape for Velvet Signal; retain it only where
  legacy compatibility requires it.
- **UNKNOWN UNTIL TESTED**: an external or runtime assumption that cannot be certified
  from this repository.

## Code and contract inventory

| Area | Classification | Evidence and migration action |
|---|---|---|
| `pipeline/species.py` path helpers | REUSE UNCHANGED | The slugged `species/<name>/` layout is deterministic and covered by tests. It remains the legacy lane. |
| `pipeline/species.py` `APPROVED` marker | REUSE UNCHANGED | `mark_approved()` and `is_approved()` remain the species gate. Generic assets use immutable approval records instead of changing this marker. |
| `pipeline/brief.py` `SpeciesBrief` and `build_brief()` | REUSE UNCHANGED | Deterministic species prompting remains valid for generated species. Velvet receives a separate `AssetBrief`. |
| `pipeline/artbible.py` | REUSE UNCHANGED | The art-bible loader remains the source for the species lane and may be referenced by generic briefs without changing its contract. |
| `pipeline/imagegen/fake.py` | REUSE UNCHANGED | The deterministic fake image adapter protects offline tests and the existing flow. |
| `pipeline/engines/fake.py` | REUSE UNCHANGED | The fake mesh adapter remains a legacy test double. Its placeholder output must never be represented as provider evidence. |
| `pipeline/registry.py` registry pattern | REUSE UNCHANGED | Name-to-adapter construction is a useful seam; additive provider/package registries can follow the pattern. |
| Existing `generate`, `approve`, and `convert` CLI commands | REUSE UNCHANGED | Their command names, arguments, outputs, and species semantics stay operational. |
| `pipeline/config.py` `Config` | EXTEND | Keep all current defaults. Add generic asset-root/profile settings only with backward-compatible defaults or a separate profile loader. |
| `pipeline/cli.py` Typer application | EXTEND | Add generic asset commands without renaming or reinterpreting the existing commands. |
| `pipeline/pipeline.py` orchestration | EXTEND | Keep `generate_batch()` and `convert_batch()`. Add manifest-driven orchestration beside them. |
| `pipeline/registry.py` | EXTEND | Add provider package-preparer registration without disturbing fake adapter lookup. |
| `pipeline/engines/base.py` `MeshRequest`/`MeshResult` | EXTEND | Add optional named views, metadata, multiple artifacts, and provenance in a backward-compatible form or adjacent v2 request/result models. |
| Test suite | EXTEND | Preserve all 23 tests and add manifest, named-view, approval, packaging, ingestion, validation, and CLI tests. Normal tests must not import `bpy`. |
| `.gitignore` and Git LFS policy | EXTEND | Ignore credentials, caches, temporary renders, and unapproved raw data; track production binary patterns through LFS. |
| `split_views()` as a generic default | DEPRECATE LATER | Equal-width horizontal splitting remains supported for species and for manifests explicitly declaring `input_layout: horizontal_sheet`. |
| Species-wide coarse approval as a universal gate | DEPRECATE LATER | Keep `APPROVED` for species; use component/version approvals with immutable events for generic assets. |
| Unordered `list[Path]` views | INCOMPATIBLE | Velvet reconstruction depends on semantic view names. Generic requests use an ordered mapping/list of named view records. |
| Global `views: int` | INCOMPATIBLE | Velvet components have different authoritative and supplementary views. Each component declares its own named set. |
| A single output `model.glb` path | INCOMPATIBLE | A bakeoff produces provider candidates, unchanged originals, derived working copies, scorecards, and eventually selected artifacts. |
| Species-centric conversion loop | INCOMPATIBLE | Velvet has components and dependency-aware approvals; generic conversion/package preparation is manifest-driven. |
| Static-mesh/no-rig assumption | INCOMPATIBLE | The legacy game profile remains static, while Velvet's Milestone B contract includes rig, facial controls, and animation stress tests. |
| Provider API request/response contracts | UNKNOWN UNTIL TESTED | Provider documentation and services can change. Milestone A prepares deterministic manual packages and does not pretend to call providers. |
| AI-to-3D geometry and texture quality | UNKNOWN UNTIL TESTED | Only real downloaded candidates can be evaluated. No fake mesh can satisfy the bakeoff gate. |
| Blender integration and supported Blender version | UNKNOWN UNTIL TESTED | `bpy` work is isolated from normal pytest and remains gated on validated real input. |
| Commercial licensing metadata | UNKNOWN UNTIL TESTED | Capture license evidence at ingestion; do not infer provider rights from filenames or service names. |
| Runtime GLB/FBX export compatibility | UNKNOWN UNTIL TESTED | Validate actual exports in the target runtime during Milestone B. |

## Reuse constraints

1. Generic code must not reinterpret a legacy `APPROVED` file as a component approval.
2. Generic named views are authoritative. Filename numbering and directory iteration
   are never view-order APIs.
3. Sheet splitting requires the explicit layout value `horizontal_sheet`; otherwise a
   sheet is reference/audit material.
4. Approval records are append-only. Invalidation is represented by a separate event,
   and active state is derived from events plus current dependency hashes.
5. A provider package is an input artifact, not provider output. Candidate output must
   be ingested from a real file while preserving its original bytes and hash.
6. Blender modules may exist later, but importing ordinary `pipeline` modules and
   running normal pytest must not import `bpy`.

## Conclusion

The additive generic lane is the lowest-risk migration. It reuses the stable seams,
keeps the full legacy surface operational, and confines the incompatible assumptions
to the existing species workflow instead of spreading them into the new manifest.
