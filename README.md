<div align="center">

# Pixel Building Pipeline (Agent Skill)

**End-to-end modular production pipeline for game-ready 2D side-scrolling pixel-art urban buildings — custom pixel scales, zero AI blur, perceptual color-harmony gating, and layered editable `.aseprite` deliverables.**

**English** | [简体中文](./README.zh-CN.md)

[![Agent Skills Standard](https://img.shields.io/badge/Standard-Agent%20Skills%20(SKILL.md)-blue)](./SKILL.md)
[![Aseprite CLI](https://img.shields.io/badge/Output-Editable%20.aseprite%20%2B%20PNG-purple)](./references/aseprite_layer_spec.md)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](./LICENSE)

![Showcase of 3 modular buildings produced with this pipeline](./docs/showcase_3_buildings.png)

</div>

---

## Why This Skill Exists

Directly generating full buildings with text-to-image AI models produces unusable game assets: inconsistent pixel grids, blurry anti-aliasing, stray gradients, baked-in 3/4 perspective distortion, and non-modular flat images that cannot be edited or recombined in an engine.

**`pixel-building-pipeline`** solves this by turning any AI coding agent (Antigravity, Claude Code, OpenAI Codex, Cursor, Gemini CLI, OpenCode, etc.) into a disciplined pixel-art technical artist that follows a battle-tested **5-stage modular workflow**:

1. **User-Defined Pixel Scale First** — Drive all story heights, walkable door clearances, railings, props, and optional tile-grid snapping (`1 / 8 / 16 / 32 px`) parametrically from *your* character's pixel height (or auto-measured directly from your character sprite PNG).
2. **Real-World Architectural Grounding + Modular Blueprints** — Break every building into `20–30` non-overlapping reusable components across 5 categories (`walls`, `windows_doors`, `awnings_roofs`, `railings_balconies`, `props`) and `z = 0..6`, validated before a single pixel is drawn.
3. **Zero-AI-Slop Code Pixel Art (+ Optional User-Configured Concept Refs)** — Generate crisp, flat-shaded, palette-locked `1:1` integer-pixel sprites in code (zero `#000000` pure black, zero anti-aliasing, zero blur). Optionally call *any* image-generation provider you configure strictly for design inspiration — never auto-pixelized into final art.
4. **Automated Pixel + Perceptual Color-Harmony Gates** — Verify exact dimensions, `100%` palette lock, `0` AA pixels, and run a **perceptual vibrancy & micro-contrast check** (Hasler–Süsstrunk Colorfulness $M$, CIELAB Chroma $C^*$, local $\Delta E_{76}$ / $|\Delta L^*|$) against your reference art without brittle color-percentage quotas.
5. **Artist-Ready Layered `.aseprite` Output** — Automatically assemble both a **9-group editable scene `.aseprite`** (toggleable chroma BG, cast shadows, and character scale check) and a **5-group modular kit `.aseprite`** with your locked palette embedded via Aseprite CLI.

---

## Quick Installation

This repository follows the open **Agent Skills (`SKILL.md`)** standard and works out of the box across major AI coding agents.

### Option 1: Install into a Project Workspace (Recommended for Teams)

```bash
git clone https://github.com/2606156052/pixel-building-pipeline.git .agents/skills/pixel-building-pipeline
```

### Option 2: Install Globally on Your Machine

```bash
# Universal ~/.agents/skills/ (Antigravity, Codex, OpenCode, etc.)
git clone https://github.com/2606156052/pixel-building-pipeline.git ~/.agents/skills/pixel-building-pipeline

# Or for Claude Code
git clone https://github.com/2606156052/pixel-building-pipeline.git ~/.claude/skills/pixel-building-pipeline
```

### Prerequisites

- **Python 3.9+** with `pillow` and `numpy`:
  ```bash
  pip install pillow numpy
  ```
- **Aseprite CLI** (`aseprite` in `PATH`, or pass `--aseprite-bin /path/to/aseprite`) for building and verifying `.aseprite` files.
- **Optional**: Any image-generation API, CLI, MCP server, or local ComfyUI workflow of your choice for Stage 2 concept inspiration (configured via your own environment variables — no vendor lock-in and no embedded keys).

---

## How to Use with an Agent

Once installed, simply prompt your agent naturally with your target pixel scale, style reference, and building theme:

> *"Use the `pixel-building-pipeline` skill to build a 3-story neighborhood bookstore + apartment. My protagonist is 48 px tall and the map uses a 16 px tile grid. Match the mood of `refs/style_ref.png` and deliver layered `.aseprite` files."*

Or pass your own character sprite directly:

> *"Follow `pixel-building-pipeline`, measure my character sprite at `assets/hero.png`, keep a free 1 px pixel grid, and produce 2 different storefront buildings (a retro bakery and a coin laundry) with modular kits."*

---

## Customizing Pixel Specifications

No canvas size or character height is hardcoded. Use [`scripts/calc_scale_spec.py`](./scripts/calc_scale_spec.py) (or edit [`resources/scale_spec.example.json`](./resources/scale_spec.example.json)) to compute a ratio-consistent specification for any game:

```bash
# Example A: Retro 32 px protagonist snapped to a 16 px tile grid (2-story)
python3 scripts/calc_scale_spec.py --char-height 32 --tile-grid 16 --stories 2 --out scale_spec.json

# Example B: Mid-res 64 px protagonist on a 16 px tile grid (3-story)
python3 scripts/calc_scale_spec.py --char-height 64 --tile-grid 16 --stories 3 --out scale_spec.json

# Example C: Auto-measure tight bounding box directly from your character PNG
python3 scripts/calc_scale_spec.py --char-sprite path/to/hero.png --tile-grid 1 --stories 3 --out scale_spec.json
```

### Built-in Scale Presets Reference

| Tier | Character Height (`H_char`) | Tile Grid | 1F Height | 2F Height | Min Walkable Door | Outline / Seam |
|---|---:|---:|---:|---:|---:|---|
| **Retro Compact** | `32 px` | `16 px` | `64 px` | `48 px` | `34 px` | `1 px / 1 px` |
| **Classic Indie** | `48 px` | `16 px` | `96 px` | `80 px` | `51 px` | `1 px / 1 px` |
| **Mid-Res Indie** | `64 px` | `16 px` | `128 px` | `112 px` | `68 px` | `1 px / 1 px` |
| **High-Detail** *(banner demo)* | `104 px` | `1 px` (free) | `194–196 px` | `172–176 px` | `112 px` | `1–2 px / 1 px` |

---

## Bundled CLI Tools & Quality Gates

Every script in [`scripts/`](./scripts/) is standalone, portable, and ready to run in CI or agent loops:

| Script | Purpose | Example Command |
|---|---|---|
| [`calc_scale_spec.py`](./scripts/calc_scale_spec.py) | Computes custom `scale_spec.json` from `--char-height` or `--char-sprite` and `--tile-grid` | `python3 scripts/calc_scale_spec.py --char-height 48 --tile-grid 16 --out scale_spec.json` |
| [`validate_blueprint.py`](./scripts/validate_blueprint.py) | Gate 1: validates canvas bounds, tile-grid alignment, palette ramps, zero same-layer overlaps, and walkable 1F door clearance | `python3 scripts/validate_blueprint.py blueprint.json --scale-spec scale_spec.json` |
| [`pixel_engine.py`](./scripts/pixel_engine.py) | Reusable Python `Palette` + `PixelCanvas` drawing engine enforcing strict palette lock, zero AA, and crisp pixel fonts | Imported by module generator scripts |
| [`build_aseprite_pack.py`](./scripts/build_aseprite_pack.py) | Assembles layered `scene_<id>.aseprite` (9 groups) & `kit_<id>_modules.aseprite` (5 groups) + exports transparent, scale-check, and optional `Nx` nearest-neighbor PNGs | `python3 scripts/build_aseprite_pack.py --blueprint blueprint.json --modules-dir modules/ --out-dir out/ --export-scales 2 4` |
| [`verify_pixel_pack.py`](./scripts/verify_pixel_pack.py) | Gate 2A: verifies exact `W×H`, `100%` palette compliance, `0` `#000000`, `0` semi-alpha AA, orphan rate, and live Aseprite CLI re-export | `python3 scripts/verify_pixel_pack.py --modules-dir modules/ --blueprint blueprint.json --aseprite out/*.aseprite` |
| [`verify_color_harmony.py`](./scripts/verify_color_harmony.py) | Gate 2B: compares perceptual colorfulness ($M$), CIELAB chroma ($C^*$), luminance spread, and local micro-contrast ($\Delta E$ / $|\Delta L^*|$) against reference art | `python3 scripts/verify_color_harmony.py --ref ref1.png ref2.png --check out/scene_*_transparent.png` |

---

## Editable Aseprite Layer Architecture

Every generated building delivers two editable `.aseprite` files with the active palette embedded:

1. **`scene_<id>.aseprite`** — 9 bottom-to-top Layer Groups:
   - `00_Ref_ChromaBG` *(toggleable reference green screen)*
   - `01_BG_Structure` *(recessed side alleys / stair backings)*
   - `02_Walls` *(1F–4F facades on individual layers)*
   - `03_Windows_Doors` *(storefront cutaways, doors, windows)*
   - `04_Cast_Shadows` *(toggleable overhang drop shadows & ground contact)*
   - `05_Awnings_Roofs` *(awnings, canopies, eaves, parapets)*
   - `06_Railings_Balconies` *(balconies, guards, exterior stairs/ladders)*
   - `07_Props_Details` *(AC units, signs, vending, meters, pipes, sidewalk props)*
   - `08_Ref_Scale_Character` *(optional toggleable character sprite layer)*
2. **`kit_<id>_modules.aseprite`** — 5 category Layer Groups (`01_Walls`, `02_Windows_Doors`, `03_Awnings_Roofs`, `04_Railings_Balconies`, `05_Props`) laid out cleanly on a non-overlapping sheet so artists can remix parts across buildings.

---

## Repository Structure

```text
pixel-building-pipeline/
├── SKILL.md                                # Agent Skills standard entrypoint (YAML frontmatter + 5-stage SOP)
├── README.md                               # English documentation
├── README.zh-CN.md                         # Simplified Chinese documentation
├── LICENSE                                 # MIT License
├── docs/
│   └── showcase_3_buildings.png            # Banner showcase of 3 modular buildings produced by this workflow
├── references/
│   ├── style_and_pixel_laws.md             # Parametric scale multipliers, presets & anti-AI-slop craft laws
│   ├── blueprint_schema.md                 # Modular JSON blueprint schema & z-layer stacking rules
│   ├── aseprite_layer_spec.md              # 9-group scene & 5-group modular kit Aseprite spec
│   ├── color_harmony_calibration.md        # Perceptual vibrancy diagnosis & semantic seam-softening strategies
│   └── palette_46.json                     # Default 46-color twilight architectural palette preset
├── scripts/
│   ├── calc_scale_spec.py                  # Parametric scale calculator (char height / sprite -> scale_spec.json)
│   ├── validate_blueprint.py               # Blueprint geometry, tile-grid & door-clearance validator
│   ├── pixel_engine.py                     # Zero-AA, palette-locked 1:1 Python pixel-art engine
│   ├── build_aseprite_pack.py              # Layered .aseprite & PNG batch assembler via Aseprite CLI
│   ├── verify_pixel_pack.py                # Automated pixel craft & Aseprite CLI QA verifier
│   └── verify_color_harmony.py             # Perceptual colorfulness & micro-contrast verifier vs references
└── resources/
    ├── scale_spec.example.json             # Editable custom pixel-spec template
    ├── example_blueprint.json              # Complete validated 28-module reference blueprint
    └── ref_character_native_103px.png      # Sample 57x104 walking silhouette for scale demos
```

---

## License

Released under the [MIT License](./LICENSE).
