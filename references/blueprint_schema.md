# Modular Building Blueprint JSON Schema

Every building starts with a machine-validated JSON blueprint built from the user's `scale_spec.json` (see [scale_spec.example.json](../resources/scale_spec.example.json), [example_blueprint.json](../resources/example_blueprint.json), and validate with [validate_blueprint.py](../scripts/validate_blueprint.py)).

## Required Top-Level Structure

```json
{
  "schema_version": "2.0",
  "building_id": "01_custom_shop",
  "building_name": "Custom Neighborhood Shop",
  "canvas": {
    "width": 240,
    "height": 288,
    "ground_y": 280,
    "tile_grid_px": 16,
    "logical_pixel_scale": 1,
    "pixels_per_meter": 28.57,
    "qa_chroma_key_hex": "#28ff00"
  },
  "scale_verification": {
    "reference_character_sprite": null,
    "character_size": [26, 48],
    "character_test_placement": { "x": 80, "y": 234, "feet_y": 282 },
    "target_char_to_1f_ratio": 0.533,
    "ratio_tolerance": 0.06,
    "min_door_to_char_ratio": 1.06,
    "char_to_1F_ratio": 0.500
  },
  "modular_catalog": [
    {
      "id": "wall_1f_facade",
      "category": "walls",
      "width": 176,
      "height": 96,
      "z": 1,
      "placement": { "x": 32, "y": 184 },
      "palette_ramps": ["brick_terracotta", "plum_ink_outline", "concrete_slate"],
      "description": "Concrete architectural description for the pixel artist/coder."
    }
  ]
}
```

## Valid Categories & Z-Layer Stacking Order

| `z` | Scene Layer Group | Allowed `category` Values | Typical Contents |
|---|---|---|---|
| `0` | `01_BG_Structure` | `walls` | Recessed side alley walls, shaded rear stair wells, rear utility alcoves |
| `1` | `02_Walls` | `walls` | Primary structural 1F–4F facades, brick/tile piers, grooved concrete, corrugated siding |
| `2` | `03_Windows_Doors` | `windows_doors` | Storefront cutaways, entrance doors, sliding shoji, band windows, curtain glass |
| *(auto)* | `04_Cast_Shadows` | *(cast_shadows.png)* | Overhang drop shadows masked onto facade surfaces + ground contact shadow |
| `3` | `05_Awnings_Roofs` | `awnings_roofs` | Striped canvas awnings, flat steel canopies, corrugated green eaves, roof parapets |
| `4` | `06_Railings_Balconies` | `railings_balconies` | Cantilevered balconies + 45° struts, window guards, exterior fire escapes & ladders |
| `5` | `07_Props_Details` | `props` | AC units, vending machines, hanging/rooftop signs, meters, pipes, vents, lanterns |
| `6` | `07_Props_Details` | `props` | Sidewalk foreground props (A-frame boards, potted plants, book bins, postbox, beer crates) |

## Validation Rules Enforced by `validate_blueprint.py`

1. Every module `(x, y) .. (x + width, y + height)` must stay strictly inside `(0, 0) .. (canvas.width, canvas.height)`.
2. When `tile_grid_px > 1` (in `canvas`, `--scale-spec`, or `--tile-grid`), `canvas.width` and `canvas.height` must be exact integer multiples of `tile_grid_px`.
3. Every `palette_ramps` entry must match a key in the active `palette.json`.
4. **Zero same-layer overlaps**: no two modules sharing the exact same `z` value may have intersecting bounding boxes.
5. Any `door_1f*` module must satisfy `height >= round(character_height_px * min_door_to_char_ratio)`.
6. `char_to_1F_ratio` is checked against `target_char_to_1f_ratio ± ratio_tolerance`.
