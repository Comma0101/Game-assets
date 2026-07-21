# Velvet Signal Generic Lane Design

> Historical decision record: the parallel generic lane remains accepted, but its
> realtime-first delivery and mandatory 3.0-head assumptions are superseded by
> `docs/adr/0001-prerendered-2d-primary-delivery.md`. Do not use this document to
> enforce a numeric proportion or make GLB the primary Velvet deliverable.

Date: 2026-07-21

Status: approved with proportion, immutable-approval, and milestone amendments

## Decision

Use Approach 1: add a manifest-driven generic asset lane beside the existing species
lane. The alternatives—forcing Velvet into `SpeciesBrief` or replacing the species
architecture—were rejected because they would either erase production semantics or
put the verified legacy flow at unnecessary risk.

## Architecture

`AssetManifest` is the durable source of truth at `assets/<asset-id>/asset.yaml`.
`AssetBrief` describes production intent without changing `SpeciesBrief`. Components
own ordered semantic named views, approval requirements, provider inputs, candidates,
and dependencies. The existing registry/orchestration style is reused through
additive modules and CLI commands.

Approval records and invalidation events are separate immutable documents. Derived
validity combines event history, exact source/dependency hashes, and upstream active
approvals. This prevents a marker or stale record from authorizing changed bytes.

Provider integrations in Milestone A stop at deterministic manual-upload packages.
Only an actual downloaded provider file can enter candidate ingestion. The original
is retained unchanged and all derived work points back to its hash and package.

## Proportion decision

The manifest stores `B — 3.0 heads`, target `3.0`, allowed range `2.95–3.10`, an
explicit measurement method, the adult constraint, and the approved reference. The
input documentation says that the painted adult silhouette visually reads taller
than a literal three-head mannequin. Validation therefore flags numeric drift and
juvenile appearance independently; conflicting evidence requires human review and
never causes automatic compression. The mature approved silhouette remains the final
visual authority.

## Data and error flow

Manifest loading rejects duplicate view names, unsafe paths, undeclared sheet
splitting, invalid hash formats, broken component dependencies, and malformed
proportion ranges. Package preparation fails before writing a complete package if a
required real input is absent or its hash differs. Candidate ingestion refuses a
missing file, records unknown metadata explicitly, and will not overwrite immutable
originals. Approval reconciliation creates cause-specific invalidation events.

All writes use deterministic serialization where reproducibility matters. Commands
return actionable validation errors and do not silently repair source data.

## Testing boundary

Behavioral changes follow red-green-refactor. Tests cover the models, named-view
ordering, horizontal-sheet opt-in, hash-bound derived approvals, deterministic
packages, unchanged candidate originals, scorecards, and CLI behavior while retaining
the original 23 tests. Blender tests are a separately invoked Milestone B suite;
normal pytest cannot require or import `bpy`.

## Delivery boundary

Milestone A delivers the generic control plane and Velvet templates. Milestone B is
blocked until a real GPT Work production export validates and has an active,
hash-bound `AI3D_INPUT_APPROVED` record. No fabricated asset can cross that gate.

The operational details are specified in `docs/VELVET_SIGNAL_PIPELINE.md`; legacy
mapping is specified in `docs/MIGRATION_FROM_SPECIES_PIPELINE.md`.
