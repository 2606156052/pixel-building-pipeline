# Editable Aseprite Layer & Export Specification

Every building deliverable includes **two verified `.aseprite` files** built automatically by [build_aseprite_pack.py](../scripts/build_aseprite_pack.py), both embedding the active locked palette (`palette.json`) in Aseprite's Palette panel (`ColorMode.RGB`).

## 1. Assembled Scene (`scene_<id>.aseprite`)

Canvas = exact user-configured `1:1` building dimensions (`canvas.width × canvas.height` from `blueprint.json`). Bottom-to-top Layer Group order:

1. `00_Ref_ChromaBG` — Solid reference background (`canvas.qa_chroma_key_hex`, default `#28ff00`; 1-click hide for engine export).
2. `01_BG_Structure` — Recessed `z=0` back walls / alley alcoves.
3. `02_Walls` — Structural story facades (`z=1`), one named editable layer per wall module.
4. `03_Windows_Doors` — Storefront cutaways, doors, and windows (`z=2`), one named layer each.
5. `04_Cast_Shadows` — Toggleable `cast_shadows.png` (overhang drop shadows + ground-contact strip).
6. `05_Awnings_Roofs` — Awnings, canopies, corrugated eaves, and rooftop parapets (`z=3`).
7. `06_Railings_Balconies` — Cantilevered balconies, window guards, and exterior stairs/ladders (`z=4`).
8. `07_Props_Details` — Wall, rooftop, and sidewalk props (`z=5` and `z=6`), each on its own named editable layer.
9. `08_Ref_Scale_Character` *(optional)* — User's reference character PNG (`--character` or `scale_verification.reference_character_sprite`) placed on the sidewalk at `character_test_placement` (toggleable; omitted automatically if no character sprite is provided).

### Direct CLI Exports from `scene_<id>.aseprite`
- `scene_<id>_scale_check.png`: All groups visible (`qa_chroma_key_hex` BG + character if provided).
- `scene_<id>_transparent.png`: `00_Ref_ChromaBG` and `08_Ref_Scale_Character` hidden — drop directly into Unity/Godot/Unreal.
- Optional nearest-neighbor showcase previews (`--export-scales 2 4`): `scene_<id>_scale_check_<N>x.png`.

## 2. Modular Component Kit (`kit_<id>_modules.aseprite`)

Non-overlapping sprite-sheet grid grouping every reusable `1:1` component into **5 Category Layer Groups**:
- `01_Walls`
- `02_Windows_Doors`
- `03_Awnings_Roofs`
- `04_Railings_Balconies`
- `05_Props`

Artists can edit any individual component on its own layer or drag-and-drop modules across buildings to assemble new street blocks.
