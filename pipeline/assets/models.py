import re
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

_SLUG = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")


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


class ComponentSpec(BaseModel):
    """A versioned component and its component-level dependencies."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    version: str
    dependencies: list[str] = Field(default_factory=list)

    @field_validator("dependencies")
    @classmethod
    def _unique_dependencies(cls, value: list[str]) -> list[str]:
        if len(value) != len(set(value)):
            raise ValueError("component dependencies must be unique")
        return value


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
        return self
