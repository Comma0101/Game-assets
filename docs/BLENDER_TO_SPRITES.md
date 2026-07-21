# Blender to Sprites

## Gate

Do not start this workflow until the real production package passes named-view,
hash, consistency, and maturity validation and has an active hash-bound
`AI3D_INPUT_APPROVED` approval. The selected real provider candidate or reconstruction
inputs must also be present and traceable.

## Source scene scope

The Blender source needs a coherent visible body, readable hair/clothing mass, basic
humanoid rig, coat and hair secondary controls, attached Communicator, and sufficient
eye/eyelid/brow/mouth control for fixed-camera output. It must survive the required
motions without catastrophic intersections or broken geometry.

The first prototype does not require perfect hidden geometry, arbitrary-camera
presentation, cinematic facial topology, complete PBR realism, multiple LODs,
advanced realtime cloth, facial mocap, speech animation, or user-controlled rotation.

## Planned automation boundary

Milestone B will add, test, and version the following Blender entry points only after
the input gate:

```text
blender/scripts/setup_sprite_camera.py
blender/scripts/setup_transparent_render.py
blender/scripts/render_action_frames.py
blender/scripts/render_face_variants.py
blender/scripts/validate_frame_alignment.py
blender/scripts/export_sprite_atlas.py
```

The scripts must accept explicit input/output paths, camera/profile/action identifiers,
and version metadata. They must emit logs and provenance, refuse implicit overwrites,
and never execute during normal pytest. Pure-Python contract tests stay separate from
Blender-dependent integration tests.

## Render sequence

1. Validate scene units, transforms, rig, attachments, materials, action names, and
   manifest/source hashes.
2. Apply the approved orthographic camera, fixed anchor, fixed scale, lighting, and
   transparent world.
3. Render high-resolution straight-alpha source frames at the profile's 2x/4x scale.
4. Preserve those frames unchanged.
5. Render or select face variants, then apply any non-destructive correction layers.
6. Downsample final composites with the declared filter.
7. Compute stable clip bounds without per-frame anchor movement.
8. Deduplicate identical frames through timing metadata where safe.
9. Pack padded atlases and write animation JSON.
10. Validate alpha, target readability, stability, seams, occupancy, disk size, and
    decoded memory.

## First action evidence

For `idle_observing`, `signal_reading`, and `picked_up_and_released`, retain:

- Blender viewport evidence;
- transparent high-resolution source frames;
- 280, 200, and 160 px previews;
- bright- and dark-background composites;
- sprite atlas and animation manifest; and
- loop or transition report.

Only after all three pass should production add `edge_sitting`, `focus_loop`,
`sleep_loop`, `welcome_back`, and `completion_ritual`.

## Independent exports

The runtime handoff verdict concerns the 2D artifacts. A GLB may be exported for
archive, prototyping, or a realtime bakeoff, but GLB failure does not invalidate good
2D renders unless it exposes a shared source defect.
