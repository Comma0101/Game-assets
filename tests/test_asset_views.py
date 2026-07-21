from pathlib import Path

import pytest
from PIL import Image

from pipeline.assets.models import ComponentSpec, NamedView, SheetSlice
from pipeline.assets.views import (
    authoritative_views,
    resolve_named_views,
    split_component_sheet,
    upload_views,
)
from pipeline.pipeline import split_views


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


def test_duplicate_view_names_are_rejected():
    with pytest.raises(ValueError, match="view names must be unique"):
        ComponentSpec(
            version="1",
            views=[
                NamedView(name="front", source="one.png", role="primary"),
                NamedView(name="front", source="two.png", role="primary"),
            ],
        )


def test_named_view_layout_cannot_declare_sheet_slices():
    with pytest.raises(ValueError, match="named_views cannot declare sheet"):
        ComponentSpec(
            version="1",
            input_layout="named_views",
            sheet_source="sheet.png",
            sheet_slices=[SheetSlice(name="front", index=0)],
        )


def test_horizontal_sheet_requires_named_slices():
    with pytest.raises(ValueError, match="horizontal_sheet requires"):
        ComponentSpec(
            version="1",
            input_layout="horizontal_sheet",
            sheet_source="sheet.png",
        )


def test_reference_only_component_has_no_upload_views():
    component = ComponentSpec(
        version="1",
        input_layout="reference_only",
        views=[NamedView(name="mood", source="mood.png", role="style_reference")],
    )

    assert upload_views(component) == []


def test_upload_views_include_only_primary_views_in_manifest_order():
    component = ComponentSpec(
        version="1",
        views=[
            NamedView(name="front", source="front.png", role="primary"),
            NamedView(name="clay", source="clay.png", role="diagnostic"),
            NamedView(name="back", source="back.png", role="primary"),
        ],
    )

    assert [view.name for view in upload_views(component)] == ["front", "back"]


def test_resolve_named_views_rejects_parent_traversal(tmp_path):
    component = ComponentSpec(
        version="1",
        views=[NamedView(name="front", source="../front.png", role="primary")],
    )

    with pytest.raises(ValueError, match="safe relative path"):
        resolve_named_views(component, tmp_path)


def test_split_component_sheet_requires_explicit_layout(tmp_path):
    source = tmp_path / "sheet.png"
    Image.new("RGB", (200, 100), (10, 20, 30)).save(source)
    component = ComponentSpec(
        version="1",
        views=[NamedView(name="front", source="sheet.png", role="primary")],
    )

    with pytest.raises(ValueError, match="horizontal_sheet"):
        split_component_sheet(component, source, tmp_path / "out")


def test_explicit_horizontal_sheet_uses_semantic_slice_names(tmp_path):
    source = tmp_path / "sheet.png"
    Image.new("RGB", (200, 100), (10, 20, 30)).save(source)
    component = ComponentSpec(
        version="1",
        input_layout="horizontal_sheet",
        sheet_source="sheet.png",
        sheet_slices=[
            SheetSlice(name="front", index=0),
            SheetSlice(name="back", index=1),
        ],
    )

    outputs = split_component_sheet(component, source, tmp_path / "out")

    assert [path.name for path in outputs] == ["front.png", "back.png"]
    assert Image.open(outputs[0]).size == (100, 100)


def test_legacy_equal_width_split_views_remains_operational(tmp_path):
    source = tmp_path / "legacy.png"
    Image.new("RGB", (300, 100), (10, 20, 30)).save(source)

    outputs = split_views(source, tmp_path / "views", 3)

    assert [path.name for path in outputs] == ["view_0.png", "view_1.png", "view_2.png"]
