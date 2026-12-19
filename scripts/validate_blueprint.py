#!/usr/bin/env python3
"""
Validate a modular pixel-art building blueprint JSON against ANY user-defined pixel spec.

Checks:
1. All modules lie strictly inside canvas bounds (0 <= x, 0 <= y, x+w <= W, y+h <= H).
2. Optional tile-grid alignment (when tile_grid_px > 1 in scale spec, blueprint, or --tile-grid).
3. Every referenced palette ramp exists in the locked palette JSON.
4. Zero bounding-box overlaps between modules sharing the exact same z-layer.
5. Ground-floor height vs user character height ratio matches target (+/- tolerance).
6. All 1F entrance doors clear the user character height (height >= char_h * min_door_ratio).
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


def boxes_overlap(a: Tuple[int, int, int, int], b: Tuple[int, int, int, int]) -> bool:
    ax1, ay1, ax2, ay2 = a
    bx1, by1, bx2, by2 = b
    return ax1 < bx2 and ax2 > bx1 and ay1 < by2 and ay2 > by1


def validate_blueprint(
    blueprint_path: Path,
    palette_path: Path,
    scale_spec_path: Optional[Path] = None,
    char_height_override: Optional[int] = None,
    tile_grid_override: Optional[int] = None,
    target_ratio_override: Optional[float] = None,
    min_door_ratio_override: Optional[float] = None,
) -> Tuple[bool, List[str], List[str]]:
    errors: List[str] = []
    warnings: List[str] = []

    bp: Dict[str, Any] = json.loads(blueprint_path.read_text(encoding="utf-8"))
    pal: Dict[str, Any] = json.loads(palette_path.read_text(encoding="utf-8"))
    valid_ramps = set(pal.get("ramps", {}).keys())

    profile: Dict[str, Any] = {}
    if scale_spec_path and scale_spec_path.exists():
        raw_spec = json.loads(scale_spec_path.read_text(encoding="utf-8"))
        profile = raw_spec.get("custom_scale_profile", raw_spec)

    canvas = bp.get("canvas", {})
    cw, ch = int(canvas.get("width", 0)), int(canvas.get("height", 0))
    if cw <= 0 or ch <= 0:
        errors.append(f"Invalid canvas dimensions: {cw}x{ch}")

    tile_grid = (
        tile_grid_override
        if tile_grid_override is not None
        else int(canvas.get("tile_grid_px", profile.get("tile_grid_px", 1)))
    )
    if tile_grid > 1:
        if cw % tile_grid != 0 or ch % tile_grid != 0:
            errors.append(
                f"Canvas {cw}x{ch} is not aligned to configured tile_grid_px={tile_grid}"
            )

    sv = bp.get("scale_verification", {})
    bp_char_size = sv.get("character_size")
    if char_height_override is not None:
        char_h = char_height_override
    elif profile.get("character_height_px") is not None:
        char_h = int(profile["character_height_px"])
    elif bp_char_size and len(bp_char_size) >= 2:
        char_h = int(bp_char_size[1])
    else:
        char_h = 0
        warnings.append(
            "No character_height_px found in blueprint or --scale-spec; skipping character scale checks"
        )

    target_ratio = (
        target_ratio_override
        if target_ratio_override is not None
        else float(sv.get("target_char_to_1f_ratio", profile.get("target_char_to_1f_ratio", 0.533)))
    )
    ratio_tol = float(sv.get("ratio_tolerance", profile.get("ratio_tolerance", 0.06)))
    min_door_ratio = (
        min_door_ratio_override
        if min_door_ratio_override is not None
        else float(sv.get("min_door_to_char_ratio", profile.get("min_door_to_char_ratio", 1.04)))
    )

    ratio = sv.get("char_to_1F_ratio")
    if ratio is not None and not (target_ratio - ratio_tol <= float(ratio) <= target_ratio + ratio_tol):
        warnings.append(
            f"char_to_1F_ratio={float(ratio):.3f} outside target {target_ratio:.3f} +/- {ratio_tol:.3f}"
        )

    catalog = bp.get("modular_catalog", [])
    if not catalog:
        errors.append("modular_catalog is empty")

    by_z: Dict[int, List[Tuple[str, Tuple[int, int, int, int]]]] = defaultdict(list)
    seen_ids = set()

    for m in catalog:
        mid = m["id"]
        if mid in seen_ids:
            errors.append(f"Duplicate module id: {mid}")
        seen_ids.add(mid)

        x = int(m["placement"]["x"])
        y = int(m["placement"]["y"])
        w = int(m["width"])
        h = int(m["height"])
        z = int(m["z"])

        if w <= 0 or h <= 0:
            errors.append(f"{mid}: invalid size {w}x{h}")
        if x < 0 or y < 0 or x + w > cw or y + h > ch:
            errors.append(f"{mid}: out of canvas bounds ({x},{y})..({x+w},{y+h}) vs {cw}x{ch}")

        for ramp in m.get("palette_ramps", []):
            if ramp not in valid_ramps:
                errors.append(f"{mid}: unknown palette ramp '{ramp}' (valid: {sorted(valid_ramps)})")

        if char_h > 0 and "door_1f" in mid:
            min_door_h = int(round(char_h * min_door_ratio))
            if h < min_door_h:
                errors.append(
                    f"{mid}: 1F door height {h}px < min walkable clearance {min_door_h}px "
                    f"(char_h={char_h}px * {min_door_ratio:.2f})"
                )

        by_z[z].append((mid, (x, y, x + w, y + h)))

    for z, items in sorted(by_z.items()):
        for i in range(len(items)):
            for j in range(i + 1, len(items)):
                id_a, box_a = items[i]
                id_b, box_b = items[j]
                if boxes_overlap(box_a, box_b):
                    errors.append(f"z={z} overlap: {id_a} {box_a} intersects {id_b} {box_b}")

    return len(errors) == 0, errors, warnings


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate a modular pixel-art building blueprint JSON.")
    parser.add_argument("blueprint", type=Path, help="Path to blueprint JSON")
    parser.add_argument(
        "--palette",
        type=Path,
        default=Path(__file__).resolve().parent.parent / "references" / "palette_46.json",
        help="Path to locked palette JSON (default: skill bundled palette_46.json)",
    )
    parser.add_argument("--scale-spec", type=Path, default=None, help="Optional custom scale_spec.json from calc_scale_spec.py")
    parser.add_argument("--char-height", type=int, default=None, help="Override character height in pixels")
    parser.add_argument("--tile-grid", type=int, default=None, help="Override tile grid snap size (1, 8, 16, 32)")
    parser.add_argument("--char-to-1f", type=float, default=None, help="Override target char/1F height ratio")
    parser.add_argument("--min-door-ratio", type=float, default=None, help="Override min 1F door/char height ratio")
    args = parser.parse_args()

    ok, errors, warnings = validate_blueprint(
        args.blueprint,
        args.palette,
        scale_spec_path=args.scale_spec,
        char_height_override=args.char_height,
        tile_grid_override=args.tile_grid,
        target_ratio_override=args.char_to_1f,
        min_door_ratio_override=args.min_door_ratio,
    )
    for w in warnings:
        print(f"[WARN] {w}")
    for e in errors:
        print(f"[ERROR] {e}")

    bp = json.loads(args.blueprint.read_text(encoding="utf-8"))
    print(
        f"{'PASS' if ok else 'FAIL'}: {args.blueprint.name} "
        f"({bp['canvas']['width']}x{bp['canvas']['height']}, "
        f"{len(bp.get('modular_catalog', []))} modules, "
        f"{len(errors)} errors, {len(warnings)} warnings)"
    )
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
