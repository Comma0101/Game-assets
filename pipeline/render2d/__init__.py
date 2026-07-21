"""Blender-independent contracts for prerendered 2D asset delivery."""

from pipeline.render2d.manifests import AnimationManifest, FrameTiming
from pipeline.render2d.profiles import DownsamplePlan

__all__ = ["AnimationManifest", "DownsamplePlan", "FrameTiming"]
