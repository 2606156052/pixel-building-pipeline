---
name: pixel-building-pipeline
description: >-
  End-to-end production workflow for generating game-ready, modular, side-scrolling
  pixel-art urban buildings at any user-defined pixel scale (custom character height,
  tile grid, and palette), with layered editable .aseprite scenes and modular kits.
  Use when the user asks to design, redraw, or batch-produce side-scroller pixel-art
  buildings, storefronts, walls, awnings, railings, or street props without AI blur
  or anti-aliasing artifacts.
---

# Side-Scroller Pixel-Art Building Pipeline

Produce game-ready, modular 2D side-scrolling pixel-art buildings at **any user-defined 1:1 pixel specification** (zero AI blur, zero anti-aliasing, zero pure `#000000`, 100% locked palette), delivered as layered editable `.aseprite` scenes, modular `.aseprite` component kits, and transparent engine-ready PNGs.

> **Core Lesson (Proven by Head-to-Head Benchmark)**: NEVER ship raw AI image generations or auto-downscaled/CIELAB-pixelized AI crops — they collapse 1px architectural details (venetian blinds, corrugation, signage glyphs) and leak 3/4 perspective distortion. Use **Pure Procedural Code (85%+ structural backbone)** combined with **Optional Orthographic Concept Sheets (user-configured provider, redrawn cleanly in code)** for rich storefront/signage storytelling.

---

## Prerequisites & Bundled Tools

- **Python 3.10+** with `pillow` and `numpy`.
- **Aseprite CLI** (`aseprite`) for building and verifying `.aseprite` files.
- **Optional Concept Image Generator (User-Configurable)**: Any image-generation API, CLI, MCP tool, or local workflow the user already has configured (e.g., Gemini/Imagen, OpenAI Images, Fal, Replicate, ComfyUI, or a custom CLI wrapper) — used strictly for design inspiration, NEVER auto-pixelized into final art. Can be skipped completely in favor of real-world reference photography.
- **Bundled Skill Files**:
  - Parametric pixel-spec calculator: [calc_scale_spec.py](./scripts/calc_scale_spec.py) + editable template [scale_spec.example.json](./resources/scale_spec.example.json)
  - Reusable zero-AA drawing engine: [pixel_engine.py](./scripts/pixel_engine.py)
  - Default twilight palette preset (swap with user's palette if provided): [palette_46.json](./references/palette_46.json)
  - Reference high-detail preset assets (`104 px` char example): [ref_character_native_103px.png](./resources/ref_character_native_103px.png) · [example_blueprint.json](./resources/example_blueprint.json)

---

## 5-Stage Execution Workflow

### Stage 1: Confirm Custom Pixel Spec, Real-Photo Research & Blueprint Design
1. **Lock User-Defined Pixel Specification** (NEVER assume a fixed canvas or character size!):
   - Read the user's target pixel spec — or ask if unspecified:
     * **Character height (`H_char`)** in pixels (e.g. `32 px` retro, `48 px` classic indie, `64 px` mid-res, `104 px` high-detail) **or** a user-supplied character PNG (`--char-sprite`) to auto-measure.
     * **Tile grid snap (`tile_grid_px`)**: `1` (free-pixel), `8`, `16`, or `32`.
     * **Story count & target `char / 1F` ratio** (default `0.533`, i.e., `1F ≈ 1.88 × H_char`, customizable).
     * **Palette**: extract from user's reference art, use user's custom palette JSON, or default to [palette_46.json](./references/palette_46.json).
   - Generate the exact proportional `scale_spec.json` using [calc_scale_spec.py](./scripts/calc_scale_spec.py) (see formulas & presets in [style_and_pixel_laws.md](./references/style_and_pixel_laws.md)):
     ```bash
     # From explicit pixel height & tile grid:
     python3 scripts/calc_scale_spec.py --char-height 48 --tile-grid 16 --stories 3 --out scale_spec.json

     # Or auto-measured directly from the user's character sprite PNG:
     python3 scripts/calc_scale_spec.py --char-sprite path/to/user_char.png --tile-grid 1 --out scale_spec.json
     ```
   - Users can also manually edit any field in `scale_spec.json` (`story_1f_height`, `canvas_width`, `canvas_height`, `door_1f_leaf_min_height`, `outline_thickness_px`, `qa_chroma_key_hex`).
2. **Ground in Real Photography**: Search/analyze real-world street architecture photos matching the target theme to list authentic structural parts (fascia, eaves, shutter boxes, conduits, signage, props) before writing pixels.
3. **Author & Validate Blueprint JSON**: Define `20–30` non-overlapping modular components across 5 categories (`walls`, `windows_doors`, `awnings_roofs`, `railings_balconies`, `props`) and `z = 0..6` following [blueprint_schema.md](./references/blueprint_schema.md), sized strictly to `scale_spec.json`.
4. **Gate 1 — Run Blueprint Validator** (passing the user's `--scale-spec` and `--palette`):
   ```bash
   python3 scripts/validate_blueprint.py path/to/blueprint.json \
     --scale-spec path/to/scale_spec.json \
     --palette path/to/palette.json
   ```
   Do not proceed until `0 errors` is reported.

### Stage 2: Optional Hero Concept Sheet (User-Configurable Provider, Inspiration Only)
Skip this stage if real-world photography and pure-code references suffice. For unique focal storefronts (café, ramen bar, bookstore, bar, bakery), optionally generate **1 straight-on orthographic concept sheet** using whichever image-generation tool/API the user provides or has configured in their environment:
1. **Ask or detect the user's preferred provider**: Check what image-generation tool, MCP server, local ComfyUI endpoint, or shell CLI the user wants to use (reading credentials strictly from the user's own environment variables or CLI auth — NEVER hardcode API keys into scripts or repo files).
2. **Use this standardized prompt template**:
   ```text
   Straight-on 0-degree orthographic front elevation architectural reference sheet of <theme> 1F storefront and street props on solid flat white background, muted dusk colors, no perspective, no text labels
   ```
   Example invocation patterns (adapt to the user's configured provider):
   - **Custom shell/API command**: `IMAGE_GEN_CMD --prompt "<prompt>" --out concept_hero.png` (or call your provider's REST API / SDK using `$YOUR_PROVIDER_API_KEY` from env)
   - **Built-in agent image tool / MCP server**: Pass the prompt directly to the agent's configured image-generation tool and save to `concept_hero.png`.
3. **Inspect & Redraw — NEVER Auto-Pixelize**:
   - Visually inspect `concept_hero.png`, extract motif ideas (signage framing, interior counter clutter, lantern/awning rhythm), and log any paid API usage if applicable.
   - **HARD RULE**: Never downscale or auto-pixelize the generated image into final game sprites; redraw every detail from scratch on the user's target 1:1 pixel grid in Stage 3.

### Stage 3: Modular Native 1:1 Code Pixel-Art Generation
1. Import `Palette` and `PixelCanvas` from [pixel_engine.py](./scripts/pixel_engine.py) locked to the active `palette.json`.
2. Author clean modular Python generators by category (`walls`, `openings`, `roofs_railings`, `props`) producing individual `1:1` transparent RGBA PNGs at the **exact `W × H`** specified in `blueprint.json`:
   - Anchor outlines/recesses in the palette's dark ink tone (NEVER pure `#000000` unless explicitly requested).
   - Strictly `0` semi-transparent anti-aliasing pixels on sprites (alpha is `0` or `255`).
   - Flat-shaded `2–3` tone ramps, crisp architectural expansion joints, and `45°` bevels only on protruding overhangs/eaves/brackets.
   - Author genuine native-grid micro-details suited to `H_char` (see scale density guide in [style_and_pixel_laws.md](./references/style_and_pixel_laws.md)) — NEVER blindly 2× upscale smaller sprites.
3. Generate a separate full-canvas `cast_shadows.png` (overhang drop shadows masked onto walls + crisp ground-contact shadow along `ground_y`).

### Stage 4: Layered Aseprite Assembly & Automated QA Gates
1. Assemble BOTH editable `.aseprite` files (9-group scene + 5-group modular kit, following [aseprite_layer_spec.md](./references/aseprite_layer_spec.md)) and export `1:1` transparent + scale-check PNGs directly via Aseprite CLI:
   ```bash
   python3 scripts/build_aseprite_pack.py \
     --blueprint path/to/blueprint.json \
     --modules-dir path/to/modules \
     --palette path/to/palette.json \
     --cast-shadows path/to/cast_shadows.png \
     --character path/to/user_char.png \
     --export-scales 2 4 \
     --out-dir path/to/out
   ```
   *(Omit `--character` if no character sprite is provided; the script cleanly skips the optional character reference layer.)*
2. **Gate 2A — Run Automated Pixel & Aseprite QA**:
   ```bash
   python3 scripts/verify_pixel_pack.py \
     --modules-dir path/to/modules \
     --blueprint path/to/blueprint.json \
     --palette path/to/palette.json \
     --aseprite path/to/out/scene_*.aseprite path/to/out/kit_*_modules.aseprite
   ```
   Require `PASS` (`0` off-palette colors, `0` `#000000`, `0` AA pixels, `100%` exact `W×H`, live Aseprite CLI re-export OK).
3. **Gate 2B — Run Perceptual Color-Harmony & Vibrancy Check (Against User References)**:
   Even 100% palette-compliant sprites can feel overly vivid or contrasty if high-chroma accents cover large facades or dark internal outlines are overused. Run:
   ```bash
   python3 scripts/verify_color_harmony.py \
     --ref path/to/user_ref_1.png path/to/user_ref_2.png \
     --check path/to/out/scene_*_transparent.png
   ```
   If flagged `TOO_VIBRANT` or `TOO_CONTRASTY`, follow [color_harmony_calibration.md](./references/color_harmony_calibration.md) to compare palette-level & material-aware adjustment strategies (preferring **Semantic Exterior Muting + Internal Seam Softening + Preserved Focal Glow** over flat global desaturation), rebuild the `.aseprite` packs with the calibrated palette, and re-verify `PASS`.
4. **Mandatory Visual Self-Review & Polish Pass**:
   - Inspect `scene_<id>_scale_check.png` visually at native/nearest-neighbor resolution.
   - Check: character clears the 1F entrance door; no floating props/pipes/vents; signage glyphs are crisp and legible; awning/balcony/eave cast shadows align cleanly; warm lit interiors contrast harmonically against cool exteriors.
   - Fix any defect and re-run Stage 4 until spotless.

### Stage 5: Multi-Building Lineup & Clean Two-Folder Packaging
When producing multiple buildings (recommended via parallel multi-agent/swarm workers: 1 researcher/blueprint agent + 1 builder per building + 1 auditor/packager):
1. Render a shared-ground-line `street_lineup_all_buildings.png` (pure nearest-neighbor, zero blur) with the user's walking character sprite(s) to verify skyline variety and cross-building scale harmony.
2. Split deliverables cleanly into **only two top-level folders** under the project output root:
   - `final_assets/` — ONLY per-building `.aseprite` scenes & kits, 1:1 transparent & scale-check PNGs, individual `modules/*.png`, street lineup composites, and `README.md`.
   - `process_archive/` — ALL reference photos, specs, blueprints, raw concept sheets (if generated), generator source scripts, and QA audit reports.
3. Re-run `verify_pixel_pack.py --aseprite` on every `.aseprite` file at its **final moved path** before delivering.
