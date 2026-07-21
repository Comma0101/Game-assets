from datetime import datetime, timezone
import json
from pathlib import Path

import typer

from pipeline.artbible import load_art_bible
from pipeline.assets.manifest import load_asset_manifest
from pipeline.assets.candidates import (
    CandidateIngestRequest,
    ingest_candidate,
    load_candidate_record,
)
from pipeline.assets.approvals import (
    InvalidationCause,
    asset_dependency_hashes,
    build_approval_record,
    build_invalidation_event,
    component_dependency_hashes,
    derive_approval_state,
    load_approval_record,
    load_invalidation_events,
    manifest_sha256,
    reconcile_approval,
    write_approval_record,
    write_invalidation_event,
)
from pipeline.assets.views import authoritative_views
from pipeline.assets.validation import (
    ProportionEvidence,
    initialize_scorecard,
    load_scorecard,
    validate_candidate,
    validate_reference_set,
    write_reference_set_report,
    write_scorecard,
)
from pipeline.config import load_config
from pipeline.pipeline import convert_batch, generate_batch
from pipeline.providers.base import PackageRequest
from pipeline.render2d.frame_validation import (
    FrameValidationMetrics,
    validate_frame_metrics,
)
from pipeline.render2d.manifests import load_animation_manifest
from pipeline.render2d.reporting import (
    AnimationPerformanceInput,
    build_performance_report,
    write_performance_report,
)
from pipeline.registry import get_provider_preparer
from pipeline.species import mark_approved

app = typer.Typer(help="Generic art-to-asset pipeline")
asset_app = typer.Typer(help="Manifest-driven generic asset operations")
render2d_app = typer.Typer(help="Prerendered 2D validation and reporting")
app.add_typer(asset_app, name="asset")
asset_app.add_typer(render2d_app, name="render2d")

_CONFIG_OPT = typer.Option(Path("config.yaml"), "--config", help="Path to config.yaml")
_MANIFEST_OPT = typer.Option(
    Path("assets/velvet-signal/asset.yaml"),
    "--manifest",
    help="Path to an asset.yaml manifest",
)


@app.command()
def generate(species: list[str], config: Path = _CONFIG_OPT) -> None:
    cfg = load_config(config)
    bible = load_art_bible(cfg.art_bible_path)
    for p in generate_batch(cfg, bible, species):
        typer.echo(str(p))


@app.command()
def approve(name: str, config: Path = _CONFIG_OPT) -> None:
    cfg = load_config(config)
    mark_approved(cfg.species_path, name)
    typer.echo(f"approved {name}")


@app.command()
def convert(config: Path = _CONFIG_OPT) -> None:
    cfg = load_config(config)
    for p in convert_batch(cfg):
        typer.echo(str(p))


@asset_app.command("validate")
def validate_asset(manifest: Path = _MANIFEST_OPT) -> None:
    loaded = load_asset_manifest(manifest)
    typer.echo(f"valid {loaded.manifest.asset_id} {loaded.manifest.version}")


@asset_app.command("views")
def list_asset_views(component: str, manifest: Path = _MANIFEST_OPT) -> None:
    loaded = load_asset_manifest(manifest)
    try:
        spec = loaded.manifest.components[component]
    except KeyError as exc:
        available = ", ".join(sorted(loaded.manifest.components))
        raise typer.BadParameter(
            f"unknown component {component!r}; available: {available}"
        ) from exc
    for view in authoritative_views(spec):
        typer.echo(f"{view.name}\t{view.role}\t{view.source.as_posix()}")


def _approval_dirs(manifest_root: Path) -> tuple[Path, Path]:
    root = manifest_root / "approvals"
    return root / "records", root / "invalidations"


@asset_app.command("approve")
def approve_asset_component(
    component: str,
    kind: str = typer.Option(..., "--kind"),
    approved_by: str = typer.Option(..., "--approved-by"),
    manifest: Path = _MANIFEST_OPT,
    source_root: Path = typer.Option(..., "--source-root"),
    upstream_approval: list[Path] = typer.Option([], "--upstream-approval"),
) -> None:
    loaded = load_asset_manifest(manifest)
    if loaded.manifest.source_state not in {"validated", "approved"}:
        raise typer.BadParameter(
            "asset source_state must be validated or approved before approval"
        )
    try:
        spec = loaded.manifest.components[component]
    except KeyError as exc:
        raise typer.BadParameter(f"unknown component {component!r}") from exc
    upstream_records = [load_approval_record(path) for path in upstream_approval]
    by_component = {record.component_id: record for record in upstream_records}
    required_components = set(spec.dependencies)
    supplied_components = set(by_component) - {None}
    if supplied_components != required_components:
        missing = ", ".join(sorted(required_components - supplied_components))
        extra = ", ".join(sorted(supplied_components - required_components))
        details = []
        if missing:
            details.append(f"requires active approvals for dependencies: {missing}")
        if extra:
            details.append(f"unexpected dependency approvals: {extra}")
        raise typer.BadParameter("; ".join(details))

    records_dir, events_dir = _approval_dirs(loaded.root)
    events = load_invalidation_events(events_dir)
    cache = {}
    for dependency, upstream in by_component.items():
        assert dependency is not None
        expected_version = loaded.manifest.components[dependency].version
        if upstream.subject_version != expected_version:
            raise typer.BadParameter(
                f"approval for {dependency!r} targets version "
                f"{upstream.subject_version!r}, expected {expected_version!r}"
            )
        state = _derive_current_state(
            upstream,
            loaded=loaded,
            source_root=source_root,
            records_dir=records_dir,
            events=events,
            cache=cache,
            visiting=set(),
        )
        if not state.active:
            raise typer.BadParameter(
                f"dependency approval {upstream.record_id!r} is inactive"
            )

    upstream_ids = [record.record_id for record in upstream_records]
    record = build_approval_record(
        asset_id=loaded.manifest.asset_id,
        component_id=component,
        subject_version=spec.version,
        kind=kind,
        manifest_sha256=manifest_sha256(loaded),
        dependency_hashes=component_dependency_hashes(
            loaded, component, source_root
        ),
        upstream_approval_ids=upstream_ids,
        approved_by=approved_by,
        evidence=[],
    )
    typer.echo(str(write_approval_record(record, records_dir)))


@asset_app.command("approve-inputs")
def approve_asset_inputs(
    approved_by: str = typer.Option(..., "--approved-by"),
    manifest: Path = _MANIFEST_OPT,
    source_root: Path = typer.Option(..., "--source-root"),
    evidence: list[str] = typer.Option([], "--evidence"),
) -> None:
    """Approve an exact, validated asset-wide production input set."""
    loaded = load_asset_manifest(manifest)
    if loaded.manifest.source_state not in {"validated", "approved"}:
        raise typer.BadParameter(
            "asset source_state must be validated or approved before approval"
        )
    record = build_approval_record(
        asset_id=loaded.manifest.asset_id,
        component_id=None,
        subject_version=loaded.manifest.version,
        kind=loaded.manifest.milestone_b_gate,
        manifest_sha256=manifest_sha256(loaded),
        dependency_hashes=asset_dependency_hashes(loaded, source_root),
        upstream_approval_ids=[],
        approved_by=approved_by,
        evidence=evidence,
    )
    records_dir, _ = _approval_dirs(loaded.root)
    typer.echo(str(write_approval_record(record, records_dir)))


def _current_approval_dependency_hashes(
    record,
    *,
    loaded,
    source_root: Path,
    allow_missing: bool,
) -> dict[str, str]:
    if record.component_id is None:
        return asset_dependency_hashes(
            loaded, source_root, allow_missing=allow_missing
        )
    return component_dependency_hashes(
        loaded,
        record.component_id,
        source_root,
        allow_missing=allow_missing,
    )


def _derive_current_state(
    record,
    *,
    loaded,
    source_root: Path,
    records_dir: Path,
    events,
    cache: dict,
    visiting: set[str],
):
    if record.record_id in cache:
        return cache[record.record_id]
    if record.record_id in visiting:
        raise typer.BadParameter("approval dependency cycle detected")

    visiting.add(record.record_id)
    upstream_states = {}
    for approval_id in record.upstream_approval_ids:
        upstream_path = records_dir / f"{approval_id}.json"
        if upstream_path.exists():
            upstream_record = load_approval_record(upstream_path)
            upstream_states[approval_id] = _derive_current_state(
                upstream_record,
                loaded=loaded,
                source_root=source_root,
                records_dir=records_dir,
                events=events,
                cache=cache,
                visiting=visiting,
            )
    state = derive_approval_state(
        record,
        events=events,
        current_manifest_hash=manifest_sha256(loaded),
        current_dependency_hashes=_current_approval_dependency_hashes(
            record,
            loaded=loaded,
            source_root=source_root,
            allow_missing=True,
        ),
        upstream_states=upstream_states,
    )
    visiting.remove(record.record_id)
    cache[record.record_id] = state
    return state


def _state_for_record(
    record_path: Path,
    manifest: Path,
    source_root: Path,
):
    record = load_approval_record(record_path)
    loaded = load_asset_manifest(manifest)
    current_hashes = _current_approval_dependency_hashes(
        record,
        loaded=loaded,
        source_root=source_root,
        allow_missing=True,
    )
    records_dir, events_dir = _approval_dirs(loaded.root)
    events = load_invalidation_events(events_dir)
    cache = {}
    state = _derive_current_state(
        record,
        loaded=loaded,
        source_root=source_root,
        records_dir=records_dir,
        events=events,
        cache=cache,
        visiting=set(),
    )
    upstream_states = {
        approval_id: cache[approval_id]
        for approval_id in record.upstream_approval_ids
        if approval_id in cache
    }
    return record, loaded, current_hashes, events_dir, upstream_states, state


@asset_app.command("approval-status")
def asset_approval_status(
    record: Path,
    manifest: Path = _MANIFEST_OPT,
    source_root: Path = typer.Option(..., "--source-root"),
) -> None:
    _, _, _, _, _, state = _state_for_record(record, manifest, source_root)
    typer.echo("active" if state.active else "inactive")
    for cause in state.causes:
        typer.echo(f"{cause.dependency}\t{cause.reason}")


@asset_app.command("invalidate")
def invalidate_asset_approval(
    record: Path,
    reason: str = typer.Option(..., "--reason"),
    invalidated_by: str = typer.Option(..., "--invalidated-by"),
) -> None:
    approval = load_approval_record(record)
    event = build_invalidation_event(
        approval_id=approval.record_id,
        invalidated_by=invalidated_by,
        causes=[InvalidationCause(dependency="manual", reason=reason)],
    )
    events_dir = Path(record).resolve().parent.parent / "invalidations"
    typer.echo(str(write_invalidation_event(event, events_dir)))


@asset_app.command("reconcile")
def reconcile_asset_approval(
    record: Path,
    manifest: Path = _MANIFEST_OPT,
    source_root: Path = typer.Option(..., "--source-root"),
    invalidated_by: str = typer.Option(..., "--invalidated-by"),
) -> None:
    (
        approval,
        loaded,
        current_hashes,
        events_dir,
        upstream_states,
        derived_state,
    ) = _state_for_record(record, manifest, source_root)
    event = reconcile_approval(
        approval,
        events_dir=events_dir,
        current_manifest_hash=manifest_sha256(loaded),
        current_dependency_hashes=current_hashes,
        upstream_states=upstream_states,
        invalidated_by=invalidated_by,
        created_at=datetime.now(timezone.utc),
    )
    if event is None:
        typer.echo("active" if derived_state.active else "inactive")
        for cause in derived_state.causes:
            typer.echo(f"{cause.dependency}\t{cause.reason}")
    else:
        typer.echo(str(events_dir / f"{event.event_id}.json"))


@asset_app.command("package")
def package_asset_component(
    component: str,
    provider: str = typer.Option(..., "--provider"),
    manifest: Path = _MANIFEST_OPT,
    source_root: Path = typer.Option(..., "--source-root"),
    output: Path = typer.Option(..., "--output"),
) -> None:
    loaded = load_asset_manifest(manifest)
    try:
        preparer = get_provider_preparer(provider)
    except KeyError as exc:
        raise typer.BadParameter(str(exc)) from exc
    result = preparer.prepare(
        PackageRequest(
            manifest=loaded,
            component_id=component,
            source_root=source_root,
            output_root=output,
        )
    )
    typer.echo(str(result.manifest_path))


@asset_app.command("ingest-candidate")
def ingest_asset_candidate(
    file: Path,
    provider: str = typer.Option(..., "--provider"),
    package: Path = typer.Option(..., "--package"),
    output: Path = typer.Option(..., "--output"),
    provider_model_version: str | None = typer.Option(
        None, "--model-version"
    ),
    generation_mode: str | None = typer.Option(None, "--generation-mode"),
    parameters_json: str = typer.Option("{}", "--parameters-json"),
    seed: int | None = typer.Option(None, "--seed"),
    license_status: str = typer.Option("unknown", "--license-status"),
    license_evidence: str | None = typer.Option(None, "--license-evidence"),
) -> None:
    try:
        parameters = json.loads(parameters_json)
    except json.JSONDecodeError as exc:
        raise typer.BadParameter("--parameters-json must contain valid JSON") from exc
    if not isinstance(parameters, dict):
        raise typer.BadParameter("--parameters-json must contain a JSON object")
    result = ingest_candidate(
        CandidateIngestRequest(
            source_file=file,
            provider=provider,
            package_manifest=package,
            output_root=output,
            provider_model_version=provider_model_version,
            generation_mode=generation_mode,
            parameters=parameters,
            seed=seed,
            license_status=license_status,
            license_evidence=license_evidence,
        )
    )
    typer.echo(str(result.record_path))


@asset_app.command("init-scorecard")
def init_candidate_scorecard(
    candidate: Path,
    manifest: Path = _MANIFEST_OPT,
) -> None:
    record = load_candidate_record(candidate)
    loaded = load_asset_manifest(manifest)
    scorecard = initialize_scorecard(
        record,
        loaded.manifest.proportions,
        required_rejection_criteria=loaded.manifest.brief.rejection_criteria,
    )
    path = Path(candidate).resolve().parent / "scorecard.json"
    typer.echo(str(write_scorecard(scorecard, path)))


@asset_app.command("validate-candidate")
def validate_asset_candidate(
    candidate: Path,
    scorecard: Path = typer.Option(..., "--scorecard"),
    manifest: Path = _MANIFEST_OPT,
) -> None:
    record = load_candidate_record(candidate)
    loaded = load_asset_manifest(manifest)
    report = validate_candidate(
        record,
        Path(candidate).resolve().parent,
        load_scorecard(scorecard),
        loaded.manifest.proportions,
        manifest=loaded.manifest,
    )
    typer.echo(report.status)
    for issue in report.issues:
        typer.echo(f"{issue.severity}\t{issue.code}\t{issue.message}")


@asset_app.command("validate-references")
def validate_asset_references(
    manifest: Path = _MANIFEST_OPT,
    source_root: Path = typer.Option(..., "--source-root"),
    measured_head_ratio: float | None = typer.Option(
        None, "--measured-head-ratio"
    ),
    maturity_assessment: str = typer.Option(..., "--maturity-assessment"),
    measurement_method: str | None = typer.Option(None, "--measurement-method"),
    output: Path = typer.Option(..., "--output"),
) -> None:
    loaded = load_asset_manifest(manifest)
    evidence = ProportionEvidence(
        subject_kind="reference_set",
        measured_head_ratio=measured_head_ratio,
        measurement_method=(
            measurement_method or loaded.manifest.proportions.measurement_method
        ),
        maturity_assessment=maturity_assessment,
    )
    report = validate_reference_set(loaded, source_root, evidence)
    typer.echo(str(write_reference_set_report(report, output)))


@render2d_app.command("validate-manifest")
def validate_render2d_manifest(manifest: Path) -> None:
    animation = load_animation_manifest(manifest)
    typer.echo(f"valid {animation.name} {animation.frame_count} frames")


@render2d_app.command("validate-frames")
def validate_render2d_frames(metrics: Path) -> None:
    evidence = FrameValidationMetrics.model_validate_json(metrics.read_text())
    report = validate_frame_metrics(evidence)
    typer.echo(report.status)
    for issue in report.issues:
        typer.echo(f"{issue.severity}\t{issue.code}\t{issue.message}")
    if report.status == "fail":
        raise typer.Exit(code=1)


@render2d_app.command("performance-report")
def render2d_performance_report(
    metrics: Path,
    output: Path = typer.Option(..., "--output"),
) -> None:
    evidence = AnimationPerformanceInput.model_validate_json(metrics.read_text())
    report = build_performance_report(evidence)
    typer.echo(str(write_performance_report(report, output)))


if __name__ == "__main__":
    app()
