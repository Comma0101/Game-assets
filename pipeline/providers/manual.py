import shutil
import tempfile
from pathlib import Path

from pipeline.assets.approvals import manifest_sha256
from pipeline.assets.hashing import canonical_json_bytes, canonical_sha256, sha256_file
from pipeline.assets.views import resolve_named_views, upload_views
from pipeline.providers.base import (
    PackageRequest,
    PackageResult,
    ProviderPackagePreparer,
)


class ManualProviderPreparer(ProviderPackagePreparer):
    name: str
    slot_prefix: str
    max_primary_views = 4
    requires_direction_tags = False

    def prepare(self, request: PackageRequest) -> PackageResult:
        loaded = request.manifest
        if loaded.manifest.source_state not in {"validated", "approved"}:
            raise ValueError(
                "provider packages require validated or approved real source inputs"
            )
        try:
            component = loaded.manifest.components[request.component_id]
        except KeyError as exc:
            raise KeyError(f"unknown component {request.component_id!r}") from exc

        primary = upload_views(component)
        if not primary:
            raise ValueError(
                f"component {request.component_id!r} has no primary named views"
            )
        if len(primary) > self.max_primary_views:
            raise ValueError(
                f"provider {self.name!r} accepts at most "
                f"{self.max_primary_views} primary views"
            )

        resolved_by_name = {
            item.view.name: item
            for item in resolve_named_views(component, request.source_root)
        }
        inputs = []
        source_paths: list[tuple[Path, str]] = []
        for index, view in enumerate(primary, start=1):
            resolved = resolved_by_name[view.name].path
            if not resolved.exists():
                raise FileNotFoundError(f"missing provider package input: {resolved}")
            digest = sha256_file(resolved)
            if view.sha256 is not None and view.sha256 != digest:
                raise ValueError(
                    f"declared sha256 mismatch for {view.name!r}: "
                    f"expected {view.sha256}, observed {digest}"
                )
            if self.requires_direction_tags and not view.provider_tag:
                raise ValueError(
                    f"provider {self.name!r} requires provider_tag for {view.name!r}"
                )
            suffix = view.source.suffix.lower() or ".bin"
            packaged_filename = f"{index:02d}_{view.name}{suffix}"
            inputs.append(
                {
                    "slot": f"{self.slot_prefix}_{index}",
                    "semantic_name": view.name,
                    "provider_tag": view.provider_tag,
                    "source": view.source.as_posix(),
                    "packaged_filename": packaged_filename,
                    "sha256": digest,
                }
            )
            source_paths.append((resolved, packaged_filename))

        excluded = [
            {
                "semantic_name": view.name,
                "role": view.role,
                "source": view.source.as_posix(),
            }
            for view in component.views
            if view.role != "primary"
        ]
        basis = {
            "schema_version": 1,
            "mode": "manual_upload",
            "provider": self.name,
            "asset_id": loaded.manifest.asset_id,
            "asset_version": loaded.manifest.version,
            "component_id": request.component_id,
            "component_version": component.version,
            "asset_manifest_sha256": manifest_sha256(loaded),
            "contains_provider_output": False,
            "network_access": False,
            "inputs": inputs,
            "excluded_views": excluded,
        }
        package_id = f"package-{canonical_sha256(basis)[:24]}"
        package = {"package_id": package_id, **basis}
        package_bytes = canonical_json_bytes(package) + b"\n"
        instructions_bytes = self._instructions(package).encode("utf-8")
        provider_dir = Path(request.output_root).resolve() / self.name
        final_dir = provider_dir / package_id

        if final_dir.exists():
            self._verify_existing(
                final_dir, package_bytes, instructions_bytes, inputs
            )
            return PackageResult(
                package_id=package_id,
                package_dir=final_dir,
                manifest_path=final_dir / "package.json",
            )

        provider_dir.mkdir(parents=True, exist_ok=True)
        temp_dir = Path(tempfile.mkdtemp(prefix=f".{package_id}-", dir=provider_dir))
        try:
            for source, packaged_filename in source_paths:
                shutil.copyfile(source, temp_dir / packaged_filename)
            (temp_dir / "package.json").write_bytes(package_bytes)
            (temp_dir / "UPLOAD_INSTRUCTIONS.md").write_bytes(instructions_bytes)
            temp_dir.replace(final_dir)
        finally:
            if temp_dir.exists():
                shutil.rmtree(temp_dir)

        return PackageResult(
            package_id=package_id,
            package_dir=final_dir,
            manifest_path=final_dir / "package.json",
        )

    def _verify_existing(
        self,
        directory: Path,
        package_bytes: bytes,
        instructions_bytes: bytes,
        inputs: list[dict],
    ) -> None:
        expected_names = {
            "package.json",
            "UPLOAD_INSTRUCTIONS.md",
            *(item["packaged_filename"] for item in inputs),
        }
        actual_names = {path.name for path in directory.iterdir()}
        if actual_names != expected_names:
            raise FileExistsError(
                f"existing package directory has missing or unexpected files: {directory}"
            )
        manifest_path = directory / "package.json"
        if not manifest_path.exists() or manifest_path.read_bytes() != package_bytes:
            raise FileExistsError(
                f"existing package directory conflicts with expected manifest: {directory}"
            )
        instructions_path = directory / "UPLOAD_INSTRUCTIONS.md"
        if instructions_path.read_bytes() != instructions_bytes:
            raise FileExistsError(
                f"existing package instructions conflict with expected content: "
                f"{instructions_path}"
            )
        for item in inputs:
            packaged = directory / item["packaged_filename"]
            if not packaged.exists() or sha256_file(packaged) != item["sha256"]:
                raise FileExistsError(
                    f"existing package input conflicts with expected hash: {packaged}"
                )

    def _instructions(self, package: dict) -> str:
        lines = [
            f"# {self.name.title()} Manual Upload Package",
            "",
            "This directory contains real upload inputs only. It contains no provider output.",
            "Upload the files in this exact order:",
            "",
        ]
        for item in package["inputs"]:
            tag = f" ({item['provider_tag']})" if item["provider_tag"] else ""
            lines.append(
                f"{item['slot']}: `{item['packaged_filename']}` — "
                f"{item['semantic_name']}{tag}"
            )
        lines.extend(
            [
                "",
                "Record the actual provider model/version, parameters, and download during candidate ingestion.",
                "",
            ]
        )
        return "\n".join(lines)


class MeshyManualPreparer(ManualProviderPreparer):
    name = "meshy"
    slot_prefix = "image"


class TripoManualPreparer(ManualProviderPreparer):
    name = "tripo"
    slot_prefix = "reference"


class RodinManualPreparer(ManualProviderPreparer):
    name = "rodin"
    slot_prefix = "view"
    requires_direction_tags = True


class TrellisManualPreparer(ManualProviderPreparer):
    name = "trellis"
    slot_prefix = "view"
