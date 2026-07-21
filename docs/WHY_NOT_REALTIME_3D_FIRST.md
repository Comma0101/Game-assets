# Why Velvet Signal Is Not Realtime 3D First

## Product fit

Velvet Signal's first target is a desktop companion whose value comes from readable
expression, many behavior states, tactile interaction, smooth transitions, perceived
life, visual comfort, and low runtime cost. A locked-camera 2D presentation can meet
those goals without requiring arbitrary-angle geometry or a full realtime facial rig.

Using Blender as a production source retains volume, rig reuse, consistent lighting,
and animation iteration. Rendering that source to transparent 2D makes the runtime
small, predictable, and art-directable at 160–280 px.

## What remains valuable from 3D

- explicit multiview references and component provenance;
- AI-3D candidates for volume, silhouette, clothing, hair, and poseability;
- Blender reconstruction, rigging, secondary controls, and reusable actions;
- an optional GLB for archive, experiments, or a future true-3D mode.

This is not abandonment of 3D. It assigns 3D to the production role that best serves
the primary experience.

## Work deprioritized for the first prototype

- arbitrary-camera identity and hidden-surface polish beyond defect safety;
- film-quality facial topology, ARKit blendshapes, visemes, and facial mocap;
- final realtime PBR hero geometry, LODs, and advanced cloth;
- speech animation and user-controlled camera rotation;
- making GLB acceptance block the desktop runtime verdict.

These capabilities can be evaluated later under the independent
`READY FOR REALTIME 3D BAKEOFF` verdict.

## What is not compromised

Adult character identity, mature facial read, silhouette consistency, clean visible
geometry, animation quality, alpha quality, stable anchoring, and source provenance
remain mandatory. Fixed view is a production constraint, not permission to hide
catastrophic defects or fabricate evidence.
