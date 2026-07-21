# Velvet Signal Generic Asset Pipeline

## Purpose and milestone gate

Velvet Signal uses a parallel generic asset lane rooted at
`assets/velvet-signal/asset.yaml`. The existing species lane remains operational and
keeps its current generate → approve → convert behavior.

Milestone A builds the reproducible control plane: schemas, named inputs, immutable
approvals, deterministic manual provider packages, candidate ingestion, scorecards,
validation, CLI commands, and templates. Milestone A does not claim that a provider
ran or that Blender work exists.

Milestone B begins only after the real GPT Work production export is present, passes
input validation, and receives an active `AI3D_INPUT_APPROVED` approval whose source
hashes still match. No placeholder Work export, provider mesh, `.blend`, render, rig,
animation, or GLB can satisfy that gate.

## On-disk layout

```text
assets/velvet-signal/
  asset.yaml                         # AssetManifest source of truth
  approvals/
    records/                         # immutable approval records
    invalidations/                   # immutable invalidation events
  packages/<provider>/<package-id>/  # deterministic manual-upload inputs
  candidates/<provider>/<id>/
    original/                        # unchanged downloaded provider files
    candidate.json                   # hashes, parameters, provenance
    scorecard.json                   # validation and human scores
  work/                              # approved derived work only
  exports/                           # validated release artifacts only
```

Raw production inputs remain external and uncommitted until explicitly approved for
repository storage. Manifest paths are relative and portable; hashes identify file
content.

## Core manifest contracts

`AssetManifest` describes one versioned asset and contains:

- a stable `asset_id`, display name, manifest schema version, and asset version;
- an `AssetBrief` with identity, intended use, production constraints, and rejection
  criteria;
- components such as base, hair, coat, accessories, and communicator;
- explicit named `views` for each component, including a semantic name, role,
  relative source path, SHA-256 hash when materialized, and upload eligibility;
- source sheets classified as audit/reference inputs;
- measurable proportion and maturity constraints;
- dependency edges between sources, packages, candidates, selections, and production
  artifacts; and
- required approval gates.

Named views are authoritative. A number in a filename never establishes meaning or
order. A generic component may be split only when it explicitly declares:

```yaml
input_layout: horizontal_sheet
```

Source sheets default to `reference_only` and are never split implicitly.

## Proportion and maturity validation

The selected production label is `B — 3.0 heads`. It is both provenance and a
machine-readable constraint:

```yaml
proportions:
  provenance_label: "B — 3.0 heads"
  target_head_ratio: 3.0
  allowed_range: [2.95, 3.10]
  measurement_method: total_height_divided_by_crown_to_chin
  maturity_constraint: adult
  approved_reference: "external://VelvetSignal_AI3D_Input/00_SourceSheets/approved_proportion_comparison.png"
```

There is a documented source discrepancy: the approved painted silhouette visually
reads taller than a literal three-skull-height mannequin. The approved mature adult
silhouette remains the visual source of truth, but `3.0` is not discarded as mere
text. Reference-set and candidate scorecards record the measured ratio, method,
measurement evidence, maturity assessment, and drift.

Validation rules are deliberately conservative:

1. A measured value outside `[2.95, 3.10]` is flagged.
2. Any visibly juvenile identity is rejected regardless of numeric ratio.
3. A disagreement between the numeric constraint and the approved adult silhouette
   becomes `review_required`; the pipeline never rescales or compresses the body
   automatically.
4. A human adjudication must cite the approved reference and creates a new immutable
   approval for the adjudicated version.

This makes drift testable without allowing an ambiguous label to damage the approved
silhouette.

## Immutable approvals and invalidation

Generic approvals are append-only records. Each record includes:

- a stable record ID and creation timestamp;
- asset, component, subject type, and exact subject version;
- approval kind, including `AI3D_INPUT_APPROVED`;
- the manifest hash and all dependency/source hashes used for the decision;
- the approver identity or declared authority; and
- optional evidence paths and notes.

Approval files are never edited or deleted. When a source, manifest version,
candidate selection, or dependent artifact changes, the pipeline writes a separate
invalidation event naming the prior record, dependency, expected hash, observed hash,
and reason.

Active state is derived, never stored by mutating the approval:

```text
active = no invalidation event targets the record
         AND recorded manifest/dependency hashes match current hashes
         AND every required upstream approval is active
```

A hash mismatch makes a record inactive even before reconciliation writes the
corresponding event. Reconciliation is responsible for materializing missing
invalidation events so the audit trail captures the exact cause. A changed version
requires a new approval record.

## Manual provider packages

Milestone A prepares upload packages for Meshy, Tripo, Rodin, and Trellis. Each
provider preparer consumes the same semantic named views but emits provider-specific
slot/order metadata. A package contains only real source files, a canonical package
manifest, SHA-256 hashes, provider settings, excluded-reference declarations, and
human upload instructions.

Package creation is deterministic for the same manifest and source bytes. It performs
no network request and contains no credentials. The words `result`, `output`, and
`candidate` are reserved for files downloaded from an actual provider run.

The base, coat, and communicator primary sets use four explicit structural views.
Clay, final-appearance, source-sheet, exploded-construction, emissive, and hand-scale
images retain their diagnostic/reference roles and are not silently promoted into an
upload set.

## Candidate ingestion and scorecards

Candidate ingestion requires an existing provider download. It copies the original
bytes unchanged, computes hashes, and records provider, provider model/version,
generation mode, parameters, seed when known, timestamps, source package ID/hash,
license evidence, and original filename. Missing information is recorded as unknown,
never invented.

Validation has two layers:

- normal Python validation: manifest and hash integrity, package linkage, declared
  file types, required metadata, scorecard ranges, proportion/maturity decisions, and
  dependency/approval state;
- Blender validation in Milestone B: geometry, transforms, topology, materials, rig,
  facial controls, animations, and export behavior.

The scorecard schema captures runtime/cost when known, polygon count, watertight
status, silhouette, identity, hidden-surface errors, cleanup estimate, proportion
measurement, maturity, rejection criteria, and evidence. Unknown values remain
explicitly unknown and do not become zero or pass.

## CLI surface

The generic lane is added under an `asset` command group while the legacy top-level
commands remain unchanged. Milestone A commands cover:

- manifest validation and named-view inspection;
- immutable approval creation, invalidation, reconciliation, and status;
- deterministic provider package preparation;
- candidate ingestion and candidate validation; and
- scorecard initialization/validation.

Every mutating command reports the files it created. Approval and candidate commands
refuse to overwrite an existing immutable record or original file.

## Blender boundary and Milestone B

Blender code will live behind a separate entry point or deferred import. Normal
`pytest` and ordinary manifest/package commands must not import `bpy`.

After the real Work package passes validation and the hash-bound
`AI3D_INPUT_APPROVED` gate is active, Milestone B may perform multiview validation,
the real provider bakeoff, candidate selection, Blender reconstruction, topology,
UVs/materials, rigging, facial controls, three animation stress tests, and validated
GLB export. Every derived artifact participates in the same dependency and
invalidation graph.
