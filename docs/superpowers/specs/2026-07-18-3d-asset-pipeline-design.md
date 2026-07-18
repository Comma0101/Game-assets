# 3D Asset Pipeline — Design Spec

**Date:** 2026-07-18
**Project:** Agent-orchestrated 3D asset factory for a 2.5D Brotato-like game (Godot)
**Status:** Approved design — ready for implementation planning

---

## 1. Goal

Build a repeatable, agent-driven pipeline that produces cohesive, game-ready 3D
assets (main character, enemy species, weapons) for a Godot game, operated by a
coding agent (Claude/Codex) as the "brain." The developer is not a 3D artist and
wants to avoid manual modeling. The pipeline turns a locked art direction into
batches of concept images, then into 3D meshes, then into engine-ready assets.

This replaces the failed "LLM writes Blender Python" approach, which assembles
primitives into blobby geometry and cannot produce good character art.

**Scope note:** the first (and only) implemented target is 3D models for a Godot
game — currently consumed by a 2.5D Brotato-like. The assets are standard 3D
models, so nothing here is "2.5D-only"; only a couple of animation/orientation
conventions are tuned to that game. The pipeline is intended to **generalize to
other games later** (see §13) — that generalization is deliberately *not* built
now, but the design avoids hard-coding assumptions that would block it.

## 2. Context & Constraints

- **Game:** 2.5D Brotato-like, MVP already built in Godot. Fixed/angled camera.
- **Render target:** real 3D meshes in the scene (not sprites/billboards).
- **On-screen size:** small — detail is wasted, silhouette and color matter most.
- **Developer:** solo, not an artist, wants to avoid modeling.
- **Machine:** primary dev on Apple Silicon Mac (no CUDA). Home rig has an
  **NVIDIA RTX 4070 Super (12GB)** available for later self-hosting.

## 3. Locked Decisions

| Decision | Choice | Rationale |
|---|---|---|
| Art style | **Cute / clean low-poly** | Easiest for AI-to-3D and asset packs; reads well small; forgiving of jank; cheap to keep cohesive. |
| Animation | **Minimal (Brotato-style)** | Bob / tilt / squash-stretch / death-pop done **procedurally in Godot** on static meshes. **No rigging / skeletal animation.** This is the key simplifier. |
| Sourcing approach | **Hybrid (C), AI-generation-led** | Primary path is the AI generation pipeline below. Asset packs (Kenney/Quaternius/Synty) remain an optional cohesion fallback. |
| Image generator | **Nano Banana Pro** (Gemini 3 Pro Image) — default, swappable | Best-in-class character consistency + native multi-view turnarounds, good API, cheap, zero setup. **FLUX.2** kept as swappable backup (self-hostable → eventual all-local free stack with local Trellis). Midjourney excluded from the automated loop (weak API). |
| Orchestrator | **Claude / Codex agent** | Drives image gen, 3D conversion, and Godot import steps. |
| Operating model | **Gated batches** | Human review on the cheap step (images) before spending on 3D conversion. |
| Image→3D engine | **Trellis (default), swappable** | Free/open-source. Meshy + Tripo kept as drop-in backups via an adapter. |
| Trellis hosting | **Replicate (interim) → self-host on 4070 Super (later)** | Mac can't run CUDA locally; home rig can, as the eventual free path. |

## 4. Art Direction Principles

The **Art Bible** (locked in Stage 0) is the source of cohesion. It defines:

- **Palette:** a small locked set (~12–16 hex colors) used both in image prompts and
  in Godot materials.
- **Proportions:** consistent chibi-ish ratio (e.g. ~2 heads tall) across all species.
- **Shading:** flat / toon, no PBR realism.
- **Silhouette-first:** designs must be readable as small silhouettes.
- **Generation constraints (critical for good 3D):**
  - **Plain, neutral background** → clean subject segmentation.
  - **Neutral A-pose, facing forward, arms slightly out** → good geometry for
    image→3D and no baked-in action poses.
  - **Multi-view turnaround** (front / side / back) per subject → the 3D engine
    sees real back/side info instead of hallucinating it.
  - Consistent, even lighting.

## 5. The Cohesion System (the 70% that matters)

Professional cohesion comes mostly from Godot-side treatment, not the models:

1. **Locked palette** enforced in prompts *and* in a Godot toon shader color ramp.
2. **Shared toon shader + outline shader** applied to every asset regardless of
   source (AI-generated, asset pack, recolored prop).
3. **Uniform import scale + pivot conventions.**
4. **Same scene lighting / environment** for everything.

Result: mixed-source models read as one art style.

## 6. Pipeline Stages

Claude/Codex is the brain for the agent steps. Human gates marked **[YOU]**.

| Stage | Actor | Output |
|---|---|---|
| 0 · Lock Art Bible | you + agent | `art-bible/art-bible.md` + `palette.json`. The locked "version." |
| 1 · Style Anchor | agent → **[YOU]** approve | One hero turnaround that defines the look; becomes the reference image passed into all later generations for consistency. |
| 2 · Batch Generate | agent | Per species in the user's list: a multi-view turnaround via Nano Banana, conditioned on the anchor. "10 species" = one packet. |
| 3 · Review Gate | **[YOU]** | Approve / regen per species. Human eye on the cheap step. Approved items marked. |
| 4 · Image→3D | agent | Approved turnarounds → `.glb` via the selected engine (Trellis default). Optional light mesh check. |
| 5 · Godot Unify & Import | agent | Apply shared toon + outline shader, locked palette, uniform scale/pivot/orientation, attach `ProceduralAnim.gd`. Copy into the Godot project. |

## 7. Proposed Project Structure

```
3D-assets/
  art-bible/
    art-bible.md            # locked style spec
    palette.json            # hex colors
    style-anchor.png        # approved hero reference
  pipeline/
    generate_images.py      # batch image generation (dispatch to selected imagegen engine)
    image_to_3d.py          # dispatch to selected 3D engine
    imagegen/               # image-generation adapters
      base.py               # adapter interface
      nano_banana.py        # default (Gemini 3 Pro Image API)
      flux.py               # backup (BFL API now; self-host on 4070 later)
    engines/                # image->3D adapters
      base.py               # adapter interface
      trellis.py            # default (Replicate now; local 4070 later)
      meshy.py              # backup
      tripo.py              # backup
    config.yaml             # engine selection, output dirs, key references
  species/
    <species-name>/
      brief.md              # agent-written, derived from art bible
      turnaround.png        # generated multi-view sheet
      views/                # split front/side/back
      model.glb             # image->3D output
      APPROVED              # gate marker
  godot/                    # staged for copy into the Godot project
    models/
    materials/
      toon.gdshader
      outline.gdshader
    ProceduralAnim.gd
  README.md                 # how to run the pipeline
  docs/superpowers/specs/   # this spec and future ones
```

## 8. Adapter Abstractions

Two swappable seams, both selected via `config.yaml`:

- **Image generation** (`imagegen/base.py`) — `generate(brief, refs, options) -> images`.
  Adapters: `nano_banana` (default, Gemini 3 Pro Image), `flux` (backup, self-hostable).
- **Image→3D** (`engines/base.py`) — `image_to_mesh(views, options) -> glb`.
  Adapters: `trellis` (default), `meshy`, `tripo`.

This makes benchmarking alternatives on the same input trivial, de-risks the Trellis
hosting question, and keeps open the **eventual all-local free stack** (FLUX + Trellis
on the 4070 Super). Adapters are added additively — no shared base is over-abstracted
beyond these two interfaces.

## 9. Godot Integration

- **Toon shader** with palette-constrained color ramp.
- **Outline shader** (inverted-hull or post) on all assets.
- **Import conventions:** uniform scale, consistent pivot at feet/center, forward
  orientation matched to the 2.5D camera.
- **`ProceduralAnim.gd`:** parameterized bob, squash-stretch, movement tilt, and a
  death-pop — no skeletal rig required.

## 10. Out of Scope

- Rigging and skeletal / keyframe animation (procedural motion only for MVP).
- Semi-realistic / PBR art.
- The Godot gameplay code itself (lives in the separate game project).
- Auto-generating the art *direction* — the human locks the art bible.

## 11. Open Items to Verify During Planning

- **Nano Banana Pro (Gemini 3 Pro Image) API** — confirm exact model id, reference-
  image conditioning, and batch/turnaround usage in the Gemini API (researched
  2026-07-18: Nano Banana Pro is current; Nano Banana 2 Lite / Gemini 3.1 Flash Image
  are lighter variants).
- **FLUX.2 backup** — confirm API access and, for the self-host path, whether it fits
  in the 4070 Super's 12GB VRAM (FLUX.1/quantized fits; FLUX.2 full may need more).
- **Trellis on Replicate** — confirm endpoint, input format (single vs multi-view),
  cost per run, and `.glb` export.
- **Trellis self-host on 4070 Super (12GB)** — confirm the model variant fits in
  12GB VRAM; this is the "later" free milestone, not needed for first build.
- **API keys / accounts / billing** the developer needs to provision (Google/Gemini,
  Replicate, and optionally Meshy/Tripo trial keys).

## 12. Future Direction — Generalization (NOT built now)

The pipeline spine — *lock art bible → generate consistent concept images →
convert/finalize → integrate into engine* — is game-agnostic. A later version can
introduce **project profiles** that configure four knobs, without rewriting the core:

- **Asset form:** 3D model / 2D sprite / isometric pre-render / pixel / UI-icon / prop
- **Target engine + export:** Godot / Unity / Unreal / web / plain glTF+PNG
- **Art style:** low-poly / painterly / realistic / pixel
- **Animation:** procedural / sprite-sheet / skeletal

"Godot 3D-model, low-poly, procedural-animation" is simply the **first profile**.
Design guidance for the current build: keep engine/output/integration concerns
behind seams (config + adapters) so a second profile is additive, but do **not**
implement any second profile, abstract base class, or unused knob now. YAGNI applies
— generalize when a real second game demands it.

## 13. Success Criteria

- From a locked art bible + a species list, the agent produces a packet of
  consistent turnaround images with one command, stopping for review.
- Approved turnarounds convert to `.glb` meshes via a swappable engine.
- Imported into Godot, mixed assets read as one cohesive low-poly game under the
  shared shader + palette + procedural animation layer.
- The pipeline is repeatable as new content is added over the project's life.
```
