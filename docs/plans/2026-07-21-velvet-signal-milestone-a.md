# Velvet Signal Milestone A Implementation Plan

> Historical executed plan: the generic-lane tasks remain valid, but proportion and
> delivery-target details are superseded by
> `docs/adr/0001-prerendered-2d-primary-delivery.md` and
> `2026-07-21-prerendered-2d-milestone-a.md`. The current manifest uses
> `pending_art_lock`; examples below showing an approved 3.0 target must not be reused
> as current production policy.

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Build a manifest-driven generic asset control plane for Velvet Signal while preserving every legacy species behavior and blocking all Blender/provider claims until real validated inputs exist.

**Architecture:** Add `pipeline/assets/` beside the species modules. YAML manifests describe generic assets and semantic views; append-only JSON records capture approvals and invalidations; provider preparers create offline deterministic upload directories; candidate ingestion preserves real downloads and their provenance. Extend the Typer app with a nested `asset` group, leaving `generate`, `approve`, and `convert` unchanged.

**Tech Stack:** Python 3.12+, Pydantic v2, PyYAML, Pillow, Typer, hashlib/json/shutil from the standard library, pytest, Git LFS.

---

## Global constraints

- Work only on `feat/velvet-signal-pipeline` in the existing repository.
- Follow red-green-refactor for every behavioral change and preserve the original 23 tests.
- Do not import `bpy` from normal pipeline modules or tests.
- Do not read filename order as view semantics.
- Do not split a generic sheet unless `input_layout` is `horizontal_sheet`.
- Do not edit or delete approval/invalidation records after creation.
- Do not create provider results. Candidate ingestion requires a real existing file.
- Do not ingest the external Velvet input package or begin Milestone B in this plan.
- Keep unknown provider/licensing/runtime facts explicitly unknown.

## Completed prerequisite

Commit `19eeae6` contains the repository audit, baseline report, approved design,
migration guide, pipeline guide, and Velvet profile. Do not squash it into later
implementation commits.

### Task 1: Generic AssetManifest and AssetBrief — stage 2

**Files:**

- Create: `pipeline/assets/__init__.py`
- Create: `pipeline/assets/models.py`
- Create: `pipeline/assets/manifest.py`
- Create: `tests/test_asset_manifest.py`
- Create: `assets/velvet-signal/asset.yaml`

**Step 1: Write failing model tests**

Add tests that express the public schema before implementation:

```python
from pipeline.assets.models import AssetBrief, AssetManifest, ProportionConstraint


def test_proportion_target_must_be_inside_range():
    with pytest.raises(ValueError, match="target_head_ratio"):
        ProportionConstraint(
            provenance_label="B — 3.0 heads",
            target_head_ratio=3.0,
            allowed_range=(3.1, 3.2),
            measurement_method="total_height_divided_by_crown_to_chin",
            maturity_constraint="adult",
            approved_reference="external://approved.png",
        )


def test_manifest_rejects_non_slug_asset_id():
    with pytest.raises(ValueError, match="asset_id"):
        AssetManifest(
            asset_id="Velvet Signal",
            display_name="Velvet Signal",
            version="1.0.0",
            brief=AssetBrief(identity="adult signal operative"),
            proportions=_proportions(),
            components={},
        )
```

Also test that `load_asset_manifest(path)` roots relative source paths at the manifest
directory and that the future repository template loads.

**Step 2: Verify RED**

Run: `uv run pytest tests/test_asset_manifest.py -q`

Expected: collection fails because `pipeline.assets` does not exist.

**Step 3: Implement the minimal schema and loader**

Implement frozen or validated Pydantic models with these exact concepts:

```python
class AssetBrief(BaseModel):
    identity: str
    intended_use: str = ""
    production_constraints: list[str] = Field(default_factory=list)
    rejection_criteria: list[str] = Field(default_factory=list)


class ProportionConstraint(BaseModel):
    provenance_label: str
    target_head_ratio: float
    allowed_range: tuple[float, float]
    measurement_method: str
    maturity_constraint: Literal["adult"]
    approved_reference: str
    discrepancy: str = ""
    conflict_result: Literal["review_required"] = "review_required"
    auto_rescale_on_conflict: Literal[False] = False


class ComponentSpec(BaseModel):
    version: str
    dependencies: list[str] = Field(default_factory=list)


class AssetManifest(BaseModel):
    schema_version: Literal[1] = 1
    asset_id: str
    display_name: str
    version: str
    brief: AssetBrief
    proportions: ProportionConstraint
    components: dict[str, ComponentSpec]
```

`load_asset_manifest()` must reject an empty file and return a small wrapper containing
the validated manifest plus its path/root. Use safe YAML loading.

**Step 4: Verify GREEN**

Run: `uv run pytest tests/test_asset_manifest.py -q`

Expected: all new manifest tests pass.

**Step 5: Add the Velvet template and its test**

The template must declare base, hair, coat, accessories, and communicator components;
the proportion block must carry the approved 3.0/range/adult constraint and discrepancy
without claiming that the external package has been ingested.

Run the template-loading test and then:

`PYTHONHASHSEED=0 uv run pytest -q`

Expected: the original 23 tests plus manifest tests pass.

**Step 6: Commit stage 2**

```bash
git add pipeline/assets tests/test_asset_manifest.py assets/velvet-signal/asset.yaml
git commit -m "feat: add generic asset manifest models"
```

### Task 2: Explicit semantic multiview inputs — stage 3

**Files:**

- Modify: `pipeline/assets/models.py`
- Create: `pipeline/assets/views.py`
- Modify: `pipeline/assets/manifest.py`
- Modify: `pipeline/cli.py`
- Modify: `assets/velvet-signal/asset.yaml`
- Create: `tests/test_asset_views.py`
- Create: `tests/test_asset_cli.py`

**Step 1: Write failing named-view tests**

Cover these behaviors independently:

```python
def test_named_view_order_is_manifest_order():
    component = ComponentSpec(
        version="1",
        input_layout="named_views",
        views=[
            NamedView(name="back", source="03.png", role="primary"),
            NamedView(name="front", source="01.png", role="primary"),
        ],
    )
    assert [view.name for view in authoritative_views(component)] == ["back", "front"]


def test_duplicate_view_names_are_rejected(): ...


def test_named_view_layout_cannot_declare_sheet_slices(): ...


def test_horizontal_sheet_requires_named_slices(): ...


def test_reference_only_component_has_no_upload_views(): ...
```

Add a regression test importing and calling legacy `split_views()` unchanged.

**Step 2: Verify RED**

Run: `uv run pytest tests/test_asset_views.py -q`

Expected: imports fail for missing `NamedView`/`authoritative_views`.

**Step 3: Implement named views and opt-in splitting**

Use explicit enums/literals:

```python
InputLayout = Literal["named_views", "horizontal_sheet", "reference_only"]
ViewRole = Literal["primary", "supplementary", "diagnostic", "style_reference", "audit"]


class NamedView(BaseModel):
    name: str
    source: Path
    role: ViewRole
    provider_tag: str | None = None
    sha256: str | None = None


class SheetSlice(BaseModel):
    name: str
    index: int
    role: ViewRole = "primary"
```

`resolve_named_views()` returns view records and resolved paths in manifest order.
`split_component_sheet()` must raise unless the layout is `horizontal_sheet`; it may
delegate cropping to a new generic helper but must not change legacy
`pipeline.pipeline.split_views()`.

**Step 4: Verify GREEN and add CLI inspection**

Add `asset` as a nested Typer group and implement read-only commands:

```text
asset validate --manifest PATH
asset views COMPONENT --manifest PATH
```

Test that `generate`, `approve`, and `convert` still appear at the top level and that
`asset views` prints semantic names in manifest order.

Run:

```bash
uv run pytest tests/test_asset_views.py tests/test_asset_cli.py tests/test_cli.py -q
PYTHONHASHSEED=0 uv run pytest -q
```

**Step 5: Expand the Velvet template**

Declare the explicit primary/supplementary/diagnostic/reference paths from the input
package report. Keep every source hash `null` until real source bytes are validated.
Do not declare source sheets as splittable.

**Step 6: Commit stage 3**

```bash
git add pipeline/assets pipeline/cli.py assets/velvet-signal/asset.yaml tests
git commit -m "feat: add authoritative named asset views"
```

### Task 3: Immutable component approval system — stage 4

**Files:**

- Create: `pipeline/assets/hashing.py`
- Create: `pipeline/assets/approvals.py`
- Modify: `pipeline/cli.py`
- Create: `tests/test_asset_approvals.py`
- Modify: `tests/test_asset_cli.py`

**Step 1: Write failing append-only tests**

Test:

- canonical SHA-256 hashing of files and manifests;
- content-addressed approval IDs;
- exclusive creation and refusal to overwrite the same record path;
- a source-hash mismatch makes an approval inactive without editing it;
- an invalidation event names exact expected and observed hashes;
- an upstream inactive approval makes a dependent approval inactive; and
- a changed version requires a distinct new approval.

The key state test must resemble:

```python
state = derive_approval_state(
    record,
    events=[],
    current_manifest_hash="b" * 64,
    current_dependency_hashes={"view:front": "c" * 64},
    upstream_states={},
)
assert state.active is False
assert state.causes[0].dependency == "manifest"
assert state.causes[0].expected_sha256 == "a" * 64
assert state.causes[0].observed_sha256 == "b" * 64
```

**Step 2: Verify RED**

Run: `uv run pytest tests/test_asset_approvals.py -q`

Expected: import failure for `pipeline.assets.approvals`.

**Step 3: Implement immutable records and derived state**

Use frozen Pydantic models and canonical JSON. Required records:

```python
class ApprovalRecord(BaseModel):
    record_id: str
    asset_id: str
    component_id: str | None
    subject_version: str
    kind: str
    manifest_sha256: str
    dependency_hashes: dict[str, str]
    upstream_approval_ids: list[str]
    approved_by: str
    created_at: datetime
    evidence: list[str]


class InvalidationEvent(BaseModel):
    event_id: str
    approval_id: str
    created_at: datetime
    invalidated_by: str
    causes: list[InvalidationCause]
```

Write with exclusive creation (`x`) after creating the containing directory. Never
offer update/delete helpers. `derive_approval_state()` compares hashes and events.
`reconcile_approval()` materializes a separate invalidation event for unresolved hash
causes and is idempotent for the same cause set.

**Step 4: Add and test CLI commands**

Add:

```text
asset approve COMPONENT --kind KIND --approved-by ID --manifest PATH --source-root DIR
asset approval-status RECORD --manifest PATH --source-root DIR
asset invalidate RECORD --reason TEXT --invalidated-by ID
asset reconcile RECORD --manifest PATH --source-root DIR --invalidated-by ID
```

Tests supply fixed timestamps through library functions; CLI tests assert files are
created and no original approval is modified.

**Step 5: Verify and commit stage 4**

Run:

```bash
uv run pytest tests/test_asset_approvals.py tests/test_asset_cli.py -q
PYTHONHASHSEED=0 uv run pytest -q
```

Commit:

```bash
git add pipeline/assets pipeline/cli.py tests
git commit -m "feat: add immutable component approvals"
```

### Task 4: Deterministic provider upload packages — stage 5

**Files:**

- Create: `pipeline/providers/__init__.py`
- Create: `pipeline/providers/base.py`
- Create: `pipeline/providers/manual.py`
- Modify: `pipeline/registry.py`
- Modify: `pipeline/cli.py`
- Create: `tests/test_provider_packages.py`
- Modify: `tests/test_registry.py`
- Modify: `tests/test_asset_cli.py`

**Step 1: Write failing provider tests**

Parameterize Meshy, Tripo, Rodin, and Trellis. For each provider assert:

- the same real named inputs produce the same package ID and manifest bytes;
- source bytes are copied unchanged and hashes match;
- provider slots preserve manifest order and carry provider tags where required;
- supplementary/reference views are excluded from primary uploads;
- a missing input or declared-hash mismatch fails without a complete package;
- package metadata says `manual_upload` and never claims a provider result; and
- no network function is called.

**Step 2: Verify RED**

Run: `uv run pytest tests/test_provider_packages.py -q`

Expected: import failure for `pipeline.providers`.

**Step 3: Implement provider descriptors and safe package writes**

Define a `ManualProviderPreparer` protocol/base with `name`, maximum primary views,
and `prepare(request)`. A `PackageRequest` includes the loaded manifest, component,
source root, and output root. A `PackageResult` points only to an input package.

Build in a temporary sibling directory, write canonical `package.json` plus
`UPLOAD_INSTRUCTIONS.md`, then atomically rename to the content-addressed final
directory. If the identical final directory exists, verify it and return it. Never
silently overwrite a conflicting directory.

Extend the registry additively:

```python
get_provider_preparer("meshy")
get_provider_preparer("tripo")
get_provider_preparer("rodin")
get_provider_preparer("trellis")
```

Do not change existing fake registry behavior.

**Step 4: Add CLI and verify GREEN**

Add:

```text
asset package COMPONENT --provider NAME --manifest PATH --source-root DIR --output DIR
```

Run:

```bash
uv run pytest tests/test_provider_packages.py tests/test_registry.py tests/test_asset_cli.py -q
PYTHONHASHSEED=0 uv run pytest -q
```

**Step 5: Commit stage 5**

```bash
git add pipeline/providers pipeline/registry.py pipeline/cli.py tests
git commit -m "feat: prepare deterministic provider upload packages"
```

### Task 5: Candidate ingestion, scorecards, validation, and policy — stage 6

**Files:**

- Create: `pipeline/assets/candidates.py`
- Create: `pipeline/assets/validation.py`
- Modify: `pipeline/cli.py`
- Create: `tests/test_candidate_ingestion.py`
- Create: `tests/test_candidate_validation.py`
- Modify: `tests/test_asset_cli.py`
- Create: `.gitattributes`
- Modify: `.gitignore`
- Modify: `README.md`
- Create: `reports/milestone_a_test_report.md`

**Step 1: Write failing ingestion tests**

Test that ingestion:

- refuses a nonexistent source file;
- accepts a real test file and preserves byte-for-byte content and SHA-256;
- derives a stable candidate ID from provider/package/content identity;
- records provider model/version, parameters, seed, source package hash, original
  filename, timestamps, and license status without inventing missing values;
- stores missing metadata as `null`/`unknown`; and
- refuses to overwrite an immutable candidate original or metadata record.

Verify RED with:

`uv run pytest tests/test_candidate_ingestion.py -q`

**Step 2: Implement candidate records and ingestion**

Use content-addressed directories and an `original/` child. Copy to a temporary file,
verify its hash, then atomically move it. Write canonical `candidate.json` with
exclusive creation. The API accepts only an existing local provider download and does
not expose a fake-result helper.

**Step 3: Write failing scorecard/validation tests**

Define tests for:

```python
assert assess_proportions(3.02, "adult", constraint).status == "pass"
assert assess_proportions(3.40, "adult", constraint).status == "review_required"
assert assess_proportions(3.02, "juvenile", constraint).status == "fail"
assert assess_proportions(None, "unknown", constraint).status == "review_required"
```

Also test score ranges, explicit unknown values, candidate file/hash integrity,
package linkage, rejection criteria, and that a real GLB header alone is not treated
as proof of production geometry.

Verify RED with:

`uv run pytest tests/test_candidate_validation.py -q`

**Step 4: Implement normal-Python validation and scorecards**

Add `ProportionAssessment`, `CandidateScorecard`, `ValidationIssue`, and
`ValidationReport`. Status precedence is `fail` > `review_required` > `pass`.
A juvenile assessment or triggered rejection criterion fails. Adult evidence outside
the numeric range is flagged as review-required because it conflicts with the approved
silhouette; no rescaling is performed. Unknown evidence is review-required.

Do not inspect topology/rigging in normal Python. Report those checks as pending
Milestone B rather than passing them.

**Step 5: Add candidate CLI commands**

Add and test:

```text
asset ingest-candidate FILE --provider NAME --package PACKAGE_JSON --model-version VALUE --output DIR
asset init-scorecard CANDIDATE_JSON --manifest PATH
asset validate-candidate CANDIDATE_JSON --scorecard SCORECARD_JSON --manifest PATH
```

**Step 6: Add repository binary and ignore policy**

Create Git LFS attributes for `.blend`, `.glb`, `.fbx`, provider archives, asset
textures, and previews. Extend ignores for credentials, model weights, caches,
temporary renders, and explicitly unapproved raw directories. Do not ignore committed
manifests, approval records, candidate metadata, or validated LFS originals.

Use `git lfs check`/`git check-attr` tests at verification time; do not add external
binary assets in Milestone A.

**Step 7: Prove the Blender boundary**

Add a subprocess test that imports all normal pipeline modules with a sentinel
`bpy` module that raises if imported, or inspect `sys.modules` after imports. The test
must demonstrate ordinary pytest does not load Blender.

**Step 8: Update operator docs and verify the complete milestone**

Update `README.md` with legacy and generic CLI examples and the Milestone B gate.
Create `reports/milestone_a_test_report.md` only after running fresh commands and
record their actual outputs.

Run:

```bash
git diff --check
PYTHONHASHSEED=0 uv run pytest -q
uv run python -m pipeline.cli --help
uv run python -m pipeline.cli asset --help
git check-attr filter -- '*.blend' '*.glb' '*.fbx' 'assets/example/textures/a.png' 'assets/example/provider.zip'
```

Expected: every test passes, legacy and asset commands are present, `bpy` is not
imported, and each binary example reports `filter: lfs`.

**Step 9: Commit stage 6**

```bash
git add pipeline/assets pipeline/cli.py tests .gitattributes .gitignore README.md reports/milestone_a_test_report.md
git commit -m "feat: ingest and validate provider candidates"
```

### Task 6: Final branch audit and Milestone B handoff

**Files:** none unless verification reveals a defect.

**Step 1: Inspect staged history and worktree**

Run:

```bash
git status --short --branch
git log --oneline --decorate -7
git diff main...HEAD --stat
```

Confirm the user's untracked `AGENTS.md` was never staged or committed.

**Step 2: Run fresh full verification**

Run the complete command set from Task 5 Step 8. Do not rely on an earlier test run.

**Step 3: Check requirements line by line**

Confirm:

- all five first deliverables exist in commit `19eeae6`;
- AssetManifest/AssetBrief and Velvet template exist;
- named views are authoritative and sheet splitting is opt-in;
- approvals and invalidations are immutable and hash-derived;
- all four manual provider package preparers are registered;
- real-file candidate ingestion and scorecards exist;
- legacy commands/models/marker/splitting still pass tests;
- Git LFS/ignore policy is present;
- no `bpy`, provider output, Blender output, or unapproved raw asset was fabricated;
- Milestone B is still gated.

**Step 4: Report the handoff**

Report commits, fresh test counts, CLI verification, and the exact unresolved gate:
the real GPT Work production export must validate and receive a hash-bound
`AI3D_INPUT_APPROVED` record before any Milestone B work begins.
