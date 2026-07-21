import json

import pytest

from pipeline.render2d.manifests import (
    AnimationManifest,
    FrameTiming,
    write_animation_manifest,
)


def _manifest(**overrides):
    values = {
        "name": "idle_observing",
        "fps": 18,
        "loop": True,
        "frame_count": 144,
        "unique_frame_count": 120,
        "anchor": (0.5, 1.0),
        "interruptible": True,
        "attention_level": "low",
        "atlas": "atlas.png",
        "frames_directory": "frames",
        "alpha_mode": "straight",
        "source_action": "VEL_IDLE_Observing",
    }
    values.update(overrides)
    return AnimationManifest(**values)


def test_animation_manifest_matches_desktop_runtime_contract():
    manifest = _manifest()

    assert manifest.fps == 18
    assert manifest.anchor == (0.5, 1.0)
    assert manifest.alpha_mode == "straight"
    assert manifest.duration_seconds == pytest.approx(8.0)


def test_per_frame_durations_support_held_and_stepped_timing():
    manifest = _manifest(
        fps=12,
        frame_count=3,
        unique_frame_count=2,
        frame_timings=[
            FrameTiming(frame="frames/0001.png", duration_ms=100),
            FrameTiming(frame="frames/0002.png", duration_ms=300),
            FrameTiming(frame="frames/0002.png", duration_ms=600),
        ],
    )

    assert manifest.duration_seconds == pytest.approx(1.0)
    assert manifest.unique_frame_count == 2


def test_frame_timing_count_must_match_frame_count():
    with pytest.raises(ValueError, match="frame_timings length"):
        _manifest(
            frame_count=2,
            unique_frame_count=1,
            frame_timings=[FrameTiming(frame="frames/0001.png", duration_ms=100)],
        )


def test_anchor_must_be_normalized():
    with pytest.raises(ValueError, match="anchor"):
        _manifest(anchor=(0.5, 1.2))


def test_manifest_requires_frames_or_atlas():
    with pytest.raises(ValueError, match="frames_directory or atlas"):
        _manifest(frames_directory=None, atlas=None)


def test_animation_manifest_serialization_is_deterministic(tmp_path):
    manifest = _manifest()
    one = write_animation_manifest(manifest, tmp_path / "one.json")
    two = write_animation_manifest(manifest, tmp_path / "two.json")

    assert one.read_bytes() == two.read_bytes()
    payload = json.loads(one.read_text())
    assert payload["name"] == "idle_observing"
    assert payload["frame_count"] == 144
