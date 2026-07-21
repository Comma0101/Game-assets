import re
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

_SLUG = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
_VIEW_NAME = re.compile(r"^[a-z0-9]+(?:[_-][a-z0-9]+)*$")
_SHA256 = re.compile(r"^[0-9a-f]{64}$")

InputLayout = Literal["named_views", "horizontal_sheet", "reference_only"]
ViewRole = Literal[
    "primary", "supplementary", "diagnostic", "style_reference", "audit"
]


class AssetBrief(BaseModel):
    """Production intent for a generic asset, separate from SpeciesBrief."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    identity: str
    intended_use: str = ""
    production_constraints: list[str] = Field(default_factory=list)
    rejection_criteria: list[str] = Field(default_factory=list)


class ProportionConstraint(BaseModel):
    """Machine-readable ratio and maturity constraints for a character asset."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    provenance_label: str
    target_head_ratio: float
    allowed_range: tuple[float, float]
    measurement_method: str
    maturity_constraint: Literal["adult"]
    approved_reference: str
    discrepancy: str = ""
    conflict_result: Literal["review_required"] = "review_required"
    auto_rescale_on_conflict: Literal[False] = False

    @model_validator(mode="after")
    def _validate_range(self) -> "ProportionConstraint":
        lower, upper = self.allowed_range
        if lower <= 0 or upper <= 0 or lower >= upper:
            raise ValueError("allowed_range must contain ascending positive values")
        if not lower <= self.target_head_ratio <= upper:
            raise ValueError("target_head_ratio must be inside allowed_range")
        return self


class NamedView(BaseModel):
    """A semantically named input whose list position is authoritative."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    name: str
    source: Path
    role: ViewRole
    provider_tag: str | None = None
    sha256: str | None = None

    @field_validator("name")
    @classmethod
    def _valid_name(cls, value: str) -> str:
        if not _VIEW_NAME.fullmatch(value):
            raise ValueError("view name must be lowercase snake_case or kebab-case")
        return value

    @field_validator("sha256")
    @classmethod
    def _valid_sha256(cls, value: str | None) -> str | None:
        if value is not None and not _SHA256.fullmatch(value):
            raise ValueError("sha256 must be 64 lowercase hexadecimal characters")
        return value


class SheetSlice(BaseModel):
    """Semantic name for one equal-width horizontal sheet segment."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    name: str
    index: int = Field(ge=0)
    role: ViewRole = "primary"

    @field_validator("name")
    @classmethod
    def _valid_name(cls, value: str) -> str:
        if not _VIEW_NAME.fullmatch(value):
            raise ValueError("sheet slice name must be lowercase and semantic")
        return value


class ComponentSpec(BaseModel):
    """A versioned component and its component-level dependencies."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    version: str
    dependencies: list[str] = Field(default_factory=list)
    input_layout: InputLayout = "named_views"
    views: list[NamedView] = Field(default_factory=list)
    sheet_source: Path | None = None
    sheet_slices: list[SheetSlice] = Field(default_factory=list)

    @field_validator("dependencies")
    @classmethod
    def _unique_dependencies(cls, value: list[str]) -> list[str]:
        if len(value) != len(set(value)):
            raise ValueError("component dependencies must be unique")
        return value

    @model_validator(mode="after")
    def _validate_input_layout(self) -> "ComponentSpec":
        if self.input_layout == "named_views":
            if self.sheet_source is not None or self.sheet_slices:
                raise ValueError("named_views cannot declare sheet fields")
        elif self.input_layout == "horizontal_sheet":
            if self.sheet_source is None or not self.sheet_slices:
                raise ValueError(
                    "horizontal_sheet requires sheet_source and named sheet_slices"
                )
            if self.views:
                raise ValueError("horizontal_sheet cannot also declare named views")
            indexes = [item.index for item in self.sheet_slices]
            if sorted(indexes) != list(range(len(indexes))):
                raise ValueError("horizontal_sheet slice indexes must be contiguous")

        names = [view.name for view in self.views]
        if len(names) != len(set(names)):
            raise ValueError("view names must be unique within a component")
        slice_names = [item.name for item in self.sheet_slices]
        if len(slice_names) != len(set(slice_names)):
            raise ValueError("sheet slice names must be unique within a component")
        return self


class AssetManifest(BaseModel):
    """Versioned source of truth for one generic production asset."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: Literal[1] = 1
    asset_id: str
    display_name: str
    version: str
    source_state: Literal[
        "awaiting_real_gpt_work_export",
        "materialized_unapproved",
        "validated",
        "approved",
    ] = "awaiting_real_gpt_work_export"
    milestone_b_gate: str = "AI3D_INPUT_APPROVED"
    brief: AssetBrief
    proportions: ProportionConstraint
    components: dict[str, ComponentSpec]
    references: list[NamedView] = Field(default_factory=list)

    @field_validator("asset_id")
    @classmethod
    def _valid_asset_id(cls, value: str) -> str:
        if not _SLUG.fullmatch(value):
            raise ValueError("asset_id must be a lowercase kebab-case slug")
        return value

    @field_validator("components")
    @classmethod
    def _valid_component_ids(
        cls, value: dict[str, ComponentSpec]
    ) -> dict[str, ComponentSpec]:
        invalid = [name for name in value if not _SLUG.fullmatch(name)]
        if invalid:
            raise ValueError(f"component IDs must be slugs: {invalid}")
        return value

    @model_validator(mode="after")
    def _dependencies_exist(self) -> "AssetManifest":
        known = set(self.components)
        for component_id, component in self.components.items():
            for dependency in component.dependencies:
                if dependency not in known:
                    raise ValueError(
                        f"component {component_id!r} has unknown component "
                        f"dependency {dependency!r}"
                    )
                if dependency == component_id:
                    raise ValueError(
                        f"component {component_id!r} cannot depend on itself"
                    )

        visiting: set[str] = set()
        visited: set[str] = set()

        def visit(component_id: str) -> None:
            if component_id in visiting:
                raise ValueError(
                    f"component dependency cycle includes {component_id!r}"
                )
            if component_id in visited:
                return
            visiting.add(component_id)
            for dependency in self.components[component_id].dependencies:
                visit(dependency)
            visiting.remove(component_id)
            visited.add(component_id)

        for component_id in self.components:
            visit(component_id)

        reference_names = [reference.name for reference in self.references]
        if len(reference_names) != len(set(reference_names)):
            raise ValueError("top-level reference names must be unique")
        return self
