#!/usr/bin/env python3
"""
Compute a complete, ratio-consistent pixel specification JSON from any user-defined
character height (or character sprite PNG), optional tile grid, and story layout.

Examples:
  # Retro 32px character on 16px tile grid:
  python3 calc_scale_spec.py --char-height 32 --tile-grid 16 --out scale_spec.json

  # Auto-measure from user's own character PNG:
  python3 calc_scale_spec.py --char-sprite path/to/hero.png --out scale_spec.json

  # High-detail 104px character (free-pixel 1px grid):
  python3 calc_scale_spec.py --char-height 104 --char-width 57 --out scale_spec.json
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path
from typing import Any, Dict, Tuple

import numpy as np
from PIL import Image


def snap(val: float, grid: int, mode: str = "nearest") -> int:
    if grid <= 1:
        return max(1, int(round(val)))
    if mode == "ceil":
        return max(grid, int(math.ceil(val / grid) * grid))
    return max(grid, int(round(val / grid) * grid))


def measure_character_sprite(path: Path) -> Tuple[int, int]:
    rgba = np.array(Image.open(path).convert("RGBA"))
    ys, xs = np.where(rgba[:, :, 3] >= 128)
    if len(xs) == 0:
        raise ValueError(f"Character sprite has no opaque pixels: {path}")
    return int(xs.max() - xs.min() + 1), int(ys.max() - ys.min() + 1)


def compute_scale_spec(
    char_h: int,
    char_w: int | None,
    real_char_m: float,
    char_to_1f: float,
    min_door_ratio: float,
    tile_grid: int,
    stories: int,
    chroma_hex: str,
    char_sprite: str | None = None,
) -> Dict[str, Any]:
    cw_char = char_w if char_w is not None else max(8, int(round(char_h * 0.55)))
    px_per_m = round(char_h / real_char_m, 2)
    outline_px = 1 if char_h < 90 else 2

    h_1f = snap(char_h / char_to_1f, tile_grid)
    h_2f = snap(h_1f * 0.89, tile_grid)
    h_upper = snap(h_1f * 0.79, tile_grid)
    h_roof = snap(char_h * 0.48, tile_grid)
    ground_margin = max(4, snap(char_h * 0.15, max(1, min(tile_grid, 8))))

    story_heights = [h_1f]
    if stories >= 2:
        story_heights.append(h_2f)
    for _ in range(max(0, stories - 2)):
        story_heights.append(h_upper)

    total_h = snap(sum(story_heights) + h_roof + ground_margin * 2, tile_grid, mode="ceil")
    suggested_w = snap(char_h * 4.9, tile_grid)

    actual_ratio = round(char_h / max(h_1f, 1), 3)

    return {
        "schema_version": "1.0",
        "custom_scale_profile": {
            "character_width_px": cw_char,
            "character_height_px": char_h,
            "reference_character_sprite": char_sprite,
            "real_world_character_meters": real_char_m,
            "pixels_per_meter": px_per_m,
            "tile_grid_px": tile_grid,
            "outline_thickness_px": outline_px,
            "seam_thickness_px": 1,
            "target_char_to_1f_ratio": char_to_1f,
            "actual_char_to_1f_ratio": actual_ratio,
            "ratio_tolerance": 0.06,
            "min_door_to_char_ratio": min_door_ratio,
            "qa_chroma_key_hex": chroma_hex,
        },
        "recommended_dimensions_px": {
            "canvas_width": suggested_w,
            "canvas_height": total_h,
            "ground_y": total_h - ground_margin,
            "stories": stories,
            "story_1f_height": h_1f,
            "story_2f_height": h_2f if stories >= 2 else 0,
            "story_upper_height": h_upper if stories >= 3 else 0,
            "rooftop_crown_height": h_roof,
            "door_1f_leaf_min_height": int(math.ceil(char_h * min_door_ratio)),
            "door_1f_recommended_size": [snap(char_h * 0.72, 2), snap(char_h * 1.25, 2)],
            "window_1f_height": snap(char_h * 1.12, 2),
            "awning_1f_height": snap(char_h * 0.45, 2),
            "balcony_railing_height": snap(char_h * 0.58, 2),
            "railing_picket_pitch": max(3, int(round(char_h * 0.088))),
            "ac_unit_commercial_size": [snap(char_h * 0.80, 2), snap(char_h * 0.54, 2)],
            "ac_unit_compact_size": [snap(char_h * 0.65, 2), snap(char_h * 0.46, 2)],
            "vending_machine_size": [snap(char_h * 0.54, 2), snap(char_h * 1.04, 2)],
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate a custom pixel scale specification JSON.")
    parser.add_argument("--char-height", type=int, default=None, help="Character height in logical pixels (e.g. 32, 48, 64, 104)")
    parser.add_argument("--char-width", type=int, default=None, help="Optional character width in logical pixels")
    parser.add_argument("--char-sprite", type=Path, default=None, help="Optional character PNG to auto-measure tight opaque bbox")
    parser.add_argument("--real-char-meters", type=float, default=1.68, help="Real-world character height in meters (default: 1.68)")
    parser.add_argument("--char-to-1f", type=float, default=0.533, help="Target character-height / 1F-height ratio (default: 0.533)")
    parser.add_argument("--min-door-ratio", type=float, default=1.06, help="Minimum 1F door height / character height (default: 1.06)")
    parser.add_argument("--tile-grid", type=int, default=1, help="Snap building/story dimensions to tile size: 1 (free), 8, 16, 32 (default: 1)")
    parser.add_argument("--stories", type=int, default=3, help="Number of building stories (default: 3)")
    parser.add_argument("--chroma-hex", type=str, default="#28ff00", help="Reference chroma-key background hex (default: #28ff00)")
    parser.add_argument("--out", type=Path, default=None, help="Optional path to save scale_spec.json")
    args = parser.parse_args()

    char_w, char_h = args.char_width, args.char_height
    sprite_str = None
    if args.char_sprite:
        mw, mh = measure_character_sprite(args.char_sprite)
        char_w = char_w or mw
        char_h = char_h or mh
        sprite_str = str(args.char_sprite)

    if char_h is None or char_h < 12:
        print("[ERROR] Provide --char-height (>= 12) or --char-sprite <path.png>", file=sys.stderr)
        return 1

    spec = compute_scale_spec(
        char_h=char_h,
        char_w=char_w,
        real_char_m=args.real_char_meters,
        char_to_1f=args.char_to_1f,
        min_door_ratio=args.min_door_ratio,
        tile_grid=max(1, args.tile_grid),
        stories=max(1, args.stories),
        chroma_hex=args.chroma_hex,
        char_sprite=sprite_str,
    )

    text = json.dumps(spec, indent=2)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(text + "\n", encoding="utf-8")
        print(f"Wrote scale spec -> {args.out}")
    else:
        print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
