#!/usr/bin/env python3
"""
Automated Pixel-Art & Aseprite Quality Gate Verifier.

Verifies for a building's modular PNG pack + optional .aseprite files:
- Exact WxH match against blueprint.json
- 100.0% palette compliance against locked palette_46.json
- 0 pure #000000 pixels, 0 semi-transparent anti-aliasing pixels
- Orthographic edge continuity % and orphan pixel rate %
- Live Aseprite CLI open/layer-count/export check (when --aseprite files provided)
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Dict, List, Set, Tuple

import numpy as np
from PIL import Image


def hex_to_rgb(h: str) -> Tuple[int, int, int]:
    h = h.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def load_allowed_rgb(palette_path: Path) -> Set[Tuple[int, int, int]]:
    data = json.loads(palette_path.read_text(encoding="utf-8"))
    return {hex_to_rgb(c["hex"]) for r in data["ramps"].values() for c in r["colors"]}


def analyze_png(path: Path, allowed: Set[Tuple[int, int, int]]) -> Dict[str, float | int]:
    arr = np.array(Image.open(path).convert("RGBA"))
    h, w, _ = arr.shape
    alpha = arr[:, :, 3]
    semi_aa = int(((alpha > 0) & (alpha < 255)).sum())
    opaque = alpha == 255
    opaque_cnt = int(opaque.sum())

    rgb = arr[:, :, :3]
    pure_black = int((opaque & (rgb[:, :, 0] == 0) & (rgb[:, :, 1] == 0) & (rgb[:, :, 2] == 0)).sum())

    flat_rgb = rgb[opaque]
    uniq = set(map(tuple, flat_rgb.tolist())) if len(flat_rgb) else set()
    off_palette = len(uniq - allowed)

    # Orphan pixels: opaque pixel with 0 matching 4-neighbors
    code = (rgb[:, :, 0].astype(np.int32) << 16) | (rgb[:, :, 1].astype(np.int32) << 8) | rgb[:, :, 2].astype(np.int32)
    code = np.where(opaque, code, -1)
    same_n = np.zeros_like(opaque, dtype=bool)
    if h > 1:
        same_n[1:, :] |= opaque[1:, :] & (code[1:, :] == code[:-1, :])
        same_n[:-1, :] |= opaque[:-1, :] & (code[:-1, :] == code[1:, :])
    if w > 1:
        same_n[:, 1:] |= opaque[:, 1:] & (code[:, 1:] == code[:, :-1])
        same_n[:, :-1] |= opaque[:, :-1] & (code[:, :-1] == code[:, 1:])
    orphans = int((opaque & ~same_n).sum())

    # Orthographic edge continuity: opaque pixel having at least 1 matching H or V neighbor
    ortho_cont = (1.0 - orphans / max(opaque_cnt, 1)) * 100.0
    orphan_rate = (orphans / max(opaque_cnt, 1)) * 100.0

    return {
        "width": w,
        "height": h,
        "opaque_px": opaque_cnt,
        "unique_colors": len(uniq),
        "off_palette_colors": off_palette,
        "pure_black_px": pure_black,
        "semi_alpha_aa_px": semi_aa,
        "orphan_px": orphans,
        "orphan_rate_pct": round(orphan_rate, 3),
        "ortho_continuity_pct": round(ortho_cont, 2),
    }


def verify_aseprite_file(ase_path: Path, ase_bin: str) -> Tuple[bool, str]:
    with tempfile.TemporaryDirectory(prefix="ase_qa_") as tmp:
        out_png = Path(tmp) / "reexport.png"
        lua = Path(tmp) / "inspect.lua"
        ase_esc = str(ase_path.resolve()).replace("\\", "\\\\").replace('"', '\\"')
        out_esc = str(out_png.resolve()).replace("\\", "\\\\").replace('"', '\\"')
        lua.write_text(
            f"""local s = app.open("{ase_esc}")
if not s then error("Failed to open sprite") end
local function count_layers(list)
  local g, l = 0, 0
  for _, x in ipairs(list) do
    if x.isGroup then
      g = g + 1
      local cg, cl = count_layers(x.layers)
      g, l = g + cg, l + cl
    else
      l = l + 1
    end
  end
  return g, l
end
local groups, layers = count_layers(s.layers)
s:saveCopyAs("{out_esc}")
print(string.format("ASE_OK %dx%d pal=%d groups=%d layers=%d", s.width, s.height, #s.palettes[1], groups, layers))
""",
            encoding="utf-8",
        )
        res = subprocess.run([ase_bin, "--batch", "--script", str(lua)], capture_output=True, text=True)
        if res.returncode != 0 or not out_png.exists():
            return False, (res.stderr or res.stdout).strip()
        summary = [ln for ln in res.stdout.splitlines() if ln.startswith("ASE_OK")]
        return True, (summary[0] if summary else "ASE_OK")


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify pixel-art modules and .aseprite deliverables.")
    parser.add_argument("--modules-dir", type=Path, required=True, help="Directory containing module PNGs")
    parser.add_argument("--blueprint", type=Path, default=None, help="Optional blueprint JSON for WxH checks")
    parser.add_argument(
        "--palette",
        type=Path,
        default=Path(__file__).resolve().parent.parent / "references" / "palette_46.json",
        help="Locked palette JSON",
    )
    parser.add_argument("--aseprite", type=Path, nargs="*", default=[], help="Optional .aseprite files to verify")
    parser.add_argument("--aseprite-bin", type=str, default=None, help="Path to aseprite CLI binary")
    args = parser.parse_args()

    allowed = load_allowed_rgb(args.palette)
    failures: List[str] = []

    expected_sizes: Dict[str, Tuple[int, int]] = {}
    if args.blueprint:
        bp = json.loads(args.blueprint.read_text(encoding="utf-8"))
        for m in bp.get("modular_catalog", []):
            expected_sizes[m["id"]] = (int(m["width"]), int(m["height"]))

    pngs = sorted(args.modules_dir.rglob("*.png"))
    if not pngs:
        print(f"[ERROR] No PNG files found under {args.modules_dir}", file=sys.stderr)
        return 1

    total_opaque = 0
    total_orphans = 0
    for p in pngs:
        m = analyze_png(p, allowed)
        total_opaque += int(m["opaque_px"])
        total_orphans += int(m["orphan_px"])
        mid = p.stem
        if mid in expected_sizes and (m["width"], m["height"]) != expected_sizes[mid]:
            failures.append(f"{mid}: size {m['width']}x{m['height']} != expected {expected_sizes[mid]}")
        if m["off_palette_colors"] > 0:
            failures.append(f"{mid}: {m['off_palette_colors']} off-palette colors")
        if m["pure_black_px"] > 0:
            failures.append(f"{mid}: {m['pure_black_px']} pure #000000 pixels")
        if m["semi_alpha_aa_px"] > 0:
            failures.append(f"{mid}: {m['semi_alpha_aa_px']} semi-transparent AA pixels")

    if args.aseprite:
        ase_bin = args.aseprite_bin or shutil.which("aseprite") or str(Path.home() / ".local/bin/aseprite")
        for af in args.aseprite:
            ok, msg = verify_aseprite_file(af, ase_bin)
            if ok:
                print(f"[ASE] {af.name}: {msg}")
            else:
                failures.append(f"{af.name}: Aseprite verify failed ({msg})")

    orphan_pct = (total_orphans / max(total_opaque, 1)) * 100.0
    print(
        f"{'PASS' if not failures else 'FAIL'}: {len(pngs)} modules, "
        f"{total_opaque:,} opaque px, orphan_rate={orphan_pct:.2f}%, "
        f"failures={len(failures)}"
    )
    for f in failures:
        print(f"  [FAIL] {f}")
    return 0 if not failures else 1


if __name__ == "__main__":
    sys.exit(main())
