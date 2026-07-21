# Face Overlay Workflow

## Acceptance target

The face must preserve recognizable Velvet Signal identity, adult maturity, readable
eyes, blink, gaze, and subtle emotion at 160–280 px. Arbitrary-angle realism is not
the acceptance target for the first desktop prototype.

## Combined production methods

The pipeline may combine:

1. Minimal 3D controls: separate eyeballs, basic eyelids, gaze, limited brows, faint
   smile, mild annoyance, tiredness, and focus.
2. Texture/material states: neutral, blink, half blink, tired, faint smile, concerned,
   annoyed, focused, and sleeping.
3. Post-render overlays: eye/iris/pupil identity, eyelids, brows, mouth, and subtle
   expression cleanup.

ARKit shapes, speech visemes, complete facial mocap, and cinematic facial topology are
not prerequisites.

## Non-destructive artifact set

For every corrected frame preserve:

```text
source_frames/000042.png
corrections/000042/<layer files>
corrections/000042/correction.json
frames/000042.png
```

The correction record identifies the source-frame hash, each layer hash and order,
operation/tool/version, operator, timestamp, color space, alpha handling, reason,
output hash, and any upstream face-state/action/camera hashes. Never paint over or
replace the only source render.

## Permitted corrections

- face, eye, iris, pupil, eyelid, eyebrow, and mouth repair;
- emissive signal effects;
- edge and silhouette cleanup;
- selective frame repair;
- controlled color correction.

A repair must not silently change character identity, age, anchor, scale, or action
timing. Material changes require review and invalidate dependent approvals through
their hashes.

## Review procedure

Review the source and final result at native source resolution, 280 px, 200 px, and
160 px on transparent, bright, and dark backgrounds. Check mature identity, blink and
gaze readability, facial flicker, alpha halos, color consistency, and loop/transition
continuity. Store evidence alongside the clip report; do not encode a visual judgment
as an automatic pass when no measurement or human review exists.
