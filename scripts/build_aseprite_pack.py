#!/usr/bin/env python3
"""
Assemble layered editable .aseprite scene & modular kit files from 1:1 modular PNGs.

Produces:
- scene_<building_id>.aseprite       (9 editable Layer Groups + embedded palette)
- kit_<building_id>_modules.aseprite (5 category Layer Groups on clean sprite sheet)
- scene_<building_id>_transparent.png
- scene_<building_id>_scale_check.png
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Tuple

from PIL import Image


CATEGORY_TO_SCENE_GROUP = {
    "walls": "02_Walls",
    "windows_doors": "03_Windows_Doors",
    "awnings_roofs": "05_Awnings_Roofs",
    "railings_balconies": "06_Railings_Balconies",
    "props": "07_Props_Details",
}

CATEGORY_TO_KIT_GROUP = {
    "walls": "01_Walls",
    "windows_doors": "02_Windows_Doors",
    "awnings_roofs": "03_Awnings_Roofs",
    "railings_balconies": "04_Railings_Balconies",
    "props": "05_Props",
}


def hex_to_rgb(h: str) -> Tuple[int, int, int]:
    h = h.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def load_palette_rgb(palette_path: Path) -> List[Tuple[int, int, int]]:
    data = json.loads(palette_path.read_text(encoding="utf-8"))
    colors: List[Tuple[int, int, int]] = []
    for ramp in data["ramps"].values():
        for entry in ramp["colors"]:
            colors.append(hex_to_rgb(entry["hex"]))
    return colors


def lua_escape(path: Path) -> str:
    return str(path.resolve()).replace("\\", "\\\\").replace('"', '\\"')


def emit_palette_lua(colors: List[Tuple[int, int, int]]) -> str:
    lines = ["local pal_colors = {"]
    for i, (r, g, b) in enumerate(colors):
        comma = "," if i + 1 < len(colors) else ""
        lines.append(f"  Color{{ r={r}, g={g}, b={b}, a=255 }}{comma}")
    lines.extend([
        "}",
        "local pal = Palette(#pal_colors)",
        "for i, col in ipairs(pal_colors) do pal:setColor(i - 1, col) end",
        "sprite:setPalette(pal)",
    ])
    return "\n".join(lines)


def resolve_module_png(modules_dir: Path, mod: Dict[str, Any]) -> Path:
    cat = mod["category"]
    mid = mod["id"]
    p1 = modules_dir / cat / f"{mid}.png"
    if p1.exists():
        return p1
    p2 = modules_dir / f"{mid}.png"
    if p2.exists():
        return p2
    raise FileNotFoundError(f"Missing module PNG for {mid}: checked {p1} and {p2}")


def build_scene_lua(
    bp: Dict[str, Any],
    palette_rgb: List[Tuple[int, int, int]],
    modules_dir: Path,
    chroma_png: Path,
    cast_shadows_png: Path | None,
    char_png: Path | None,
    out_ase: Path,
    out_scale_png: Path,
    out_trans_png: Path,
) -> str:
    cw, ch = int(bp["canvas"]["width"]), int(bp["canvas"]["height"])

    groups: Dict[str, List[Dict[str, Any]]] = {
        "00_Ref_ChromaBG": [{"name": "chroma_bg", "path": chroma_png, "x": 0, "y": 0}],
        "01_BG_Structure": [],
        "02_Walls": [],
        "03_Windows_Doors": [],
        "04_Cast_Shadows": [],
        "05_Awnings_Roofs": [],
        "06_Railings_Balconies": [],
        "07_Props_Details": [],
        "08_Ref_Scale_Character": [],
    }

    if cast_shadows_png and cast_shadows_png.exists():
        groups["04_Cast_Shadows"].append({"name": "cast_shadows", "path": cast_shadows_png, "x": 0, "y": 0})

    if char_png and char_png.exists():
        char_w_img, char_h_img = Image.open(char_png).size
        ground_y = int(bp.get("canvas", {}).get("ground_y", ch - max(4, ch // 40)))
        default_tp = {"x": max(0, cw // 3), "y": max(0, ground_y - char_h_img + 2)}
        tp = bp.get("scale_verification", {}).get("character_test_placement", default_tp)
        groups["08_Ref_Scale_Character"].append(
            {"name": char_png.stem, "path": char_png, "x": int(tp["x"]), "y": int(tp["y"])}
        )

    for mod in sorted(bp["modular_catalog"], key=lambda m: (int(m["z"]), m["id"])):
        png = resolve_module_png(modules_dir, mod)
        if int(mod["z"]) == 0:
            grp_name = "01_BG_Structure"
        else:
            grp_name = CATEGORY_TO_SCENE_GROUP[mod["category"]]
        groups[grp_name].append(
            {
                "name": mod["id"],
                "path": png,
                "x": int(mod["placement"]["x"]),
                "y": int(mod["placement"]["y"]),
            }
        )

    spec_blocks: List[str] = []
    for gname, layers in groups.items():
        if not layers:
            continue
        layer_lines = [
            f'      {{ name="{l["name"]}", path="{lua_escape(l["path"])}", x={l["x"]}, y={l["y"]} }}'
            for l in layers
        ]
        spec_blocks.append(
            f'  {{\n    group="{gname}",\n    layers={{\n' + ",\n".join(layer_lines) + "\n    }\n  }"
        )

    return f"""-- Auto-generated Aseprite scene builder
local sprite = Sprite({cw}, {ch}, ColorMode.RGB)
sprite.filename = "{lua_escape(out_ase)}"

{emit_palette_lua(palette_rgb)}

local default_layer = sprite.layers[1]
local group_specs = {{
{",".join(spec_blocks)}
}}

local group_refs = {{}}
for _, spec in ipairs(group_specs) do
  local grp = sprite:newGroup()
  grp.name = spec.group
  group_refs[spec.group] = grp
  for _, item in ipairs(spec.layers) do
    local lyr = sprite:newLayer()
    lyr.name = item.name
    lyr.parent = grp
    local img = Image{{ fromFile=item.path }}
    sprite:newCel(lyr, 1, img, Point(item.x, item.y))
  end
end
sprite:deleteLayer(default_layer)

sprite:saveAs("{lua_escape(out_ase)}")
sprite:saveCopyAs("{lua_escape(out_scale_png)}")

if group_refs["00_Ref_ChromaBG"] then group_refs["00_Ref_ChromaBG"].isVisible = false end
if group_refs["08_Ref_Scale_Character"] then group_refs["08_Ref_Scale_Character"].isVisible = false end
sprite:saveCopyAs("{lua_escape(out_trans_png)}")

if group_refs["00_Ref_ChromaBG"] then group_refs["00_Ref_ChromaBG"].isVisible = true end
if group_refs["08_Ref_Scale_Character"] then group_refs["08_Ref_Scale_Character"].isVisible = true end
"""


def build_kit_lua(
    bp: Dict[str, Any],
    palette_rgb: List[Tuple[int, int, int]],
    modules_dir: Path,
    out_kit_ase: Path,
) -> str:
    pad = 24
    max_row_w = 1280
    cur_y = pad
    sheet_w = 0
    spec_blocks: List[str] = []

    for cat, grp_name in CATEGORY_TO_KIT_GROUP.items():
        mods = [m for m in bp["modular_catalog"] if m["category"] == cat]
        if not mods:
            continue
        cur_x = pad
        row_h = 0
        layer_lines: List[str] = []
        for m in mods:
            png = resolve_module_png(modules_dir, m)
            w, h = int(m["width"]), int(m["height"])
            if cur_x > pad and cur_x + w + pad > max_row_w:
                cur_y += row_h + pad
                cur_x = pad
                row_h = 0
            layer_lines.append(
                f'      {{ name="{m["id"]}", path="{lua_escape(png)}", x={cur_x}, y={cur_y} }}'
            )
            cur_x += w + pad
            row_h = max(row_h, h)
            sheet_w = max(sheet_w, cur_x)
        cur_y += row_h + pad * 2
        spec_blocks.append(
            f'  {{\n    group="{grp_name}",\n    layers={{\n' + ",\n".join(layer_lines) + "\n    }\n  }"
        )

    sheet_w = max(sheet_w, 256)
    sheet_h = max(cur_y, 256)

    return f"""-- Auto-generated Aseprite modular kit sheet
local sprite = Sprite({sheet_w}, {sheet_h}, ColorMode.RGB)
sprite.filename = "{lua_escape(out_kit_ase)}"

{emit_palette_lua(palette_rgb)}

local default_layer = sprite.layers[1]
local group_specs = {{
{",".join(spec_blocks)}
}}

for _, spec in ipairs(group_specs) do
  local grp = sprite:newGroup()
  grp.name = spec.group
  for _, item in ipairs(spec.layers) do
    local lyr = sprite:newLayer()
    lyr.name = item.name
    lyr.parent = grp
    local img = Image{{ fromFile=item.path }}
    sprite:newCel(lyr, 1, img, Point(item.x, item.y))
  end
end
sprite:deleteLayer(default_layer)
sprite:saveAs("{lua_escape(out_kit_ase)}")
"""


def main() -> int:
    parser = argparse.ArgumentParser(description="Assemble editable .aseprite scene & modular kit via Aseprite CLI.")
    parser.add_argument("--blueprint", type=Path, required=True, help="Building blueprint JSON")
    parser.add_argument("--modules-dir", type=Path, required=True, help="Directory of 1:1 module PNGs")
    parser.add_argument("--out-dir", type=Path, required=True, help="Output directory for .aseprite and PNGs")
    parser.add_argument("--prefix", type=str, default=None, help="Output filename stem (defaults to blueprint building_id)")
    parser.add_argument(
        "--palette",
        type=Path,
        default=Path(__file__).resolve().parent.parent / "references" / "palette_46.json",
        help="Locked palette JSON",
    )
    parser.add_argument("--cast-shadows", type=Path, default=None, help="Optional full-canvas cast_shadows.png")
    parser.add_argument(
        "--character",
        type=Path,
        default=None,
        help="Optional user character PNG for 08_Ref_Scale_Character layer (if omitted, reads blueprint reference_character_sprite if present, or skips character layer)",
    )
    parser.add_argument(
        "--export-scales",
        type=int,
        nargs="*",
        default=[],
        help="Optional nearest-neighbor preview scale multipliers to export (e.g. --export-scales 2 4)",
    )
    parser.add_argument("--aseprite-bin", type=str, default=None, help="Path to aseprite CLI binary")
    args = parser.parse_args()

    ase_bin = args.aseprite_bin or shutil.which("aseprite") or str(Path.home() / ".local/bin/aseprite")
    if not Path(ase_bin).exists():
        print(f"[ERROR] Aseprite binary not found at: {ase_bin}", file=sys.stderr)
        return 1

    bp = json.loads(args.blueprint.read_text(encoding="utf-8"))
    palette_rgb = load_palette_rgb(args.palette)
    args.out_dir.mkdir(parents=True, exist_ok=True)
    prefix = args.prefix or bp["building_id"]

    char_png: Path | None = args.character
    if char_png is None:
        bp_char = bp.get("scale_verification", {}).get("reference_character_sprite")
        if bp_char:
            cand = Path(bp_char)
            if not cand.is_absolute():
                cand = (args.blueprint.parent / cand).resolve()
            if cand.exists():
                char_png = cand

    out_scene_ase = args.out_dir / f"scene_{prefix}.aseprite"
    out_kit_ase = args.out_dir / f"kit_{prefix}_modules.aseprite"
    out_scale_png = args.out_dir / f"scene_{prefix}_scale_check.png"
    out_trans_png = args.out_dir / f"scene_{prefix}_transparent.png"

    cw, ch = int(bp["canvas"]["width"]), int(bp["canvas"]["height"])
    chroma_hex = bp.get("canvas", {}).get("qa_chroma_key_hex", "#28ff00")
    cr, cg, cb = hex_to_rgb(chroma_hex)

    with tempfile.TemporaryDirectory(prefix="ase_pack_") as tmp:
        tmp_dir = Path(tmp)
        chroma_png = tmp_dir / "chroma_bg.png"
        Image.new("RGBA", (cw, ch), (cr, cg, cb, 255)).save(chroma_png)

        scene_lua = tmp_dir / "export_scene.lua"
        kit_lua = tmp_dir / "export_kit.lua"
        scene_lua.write_text(
            build_scene_lua(
                bp, palette_rgb, args.modules_dir, chroma_png, args.cast_shadows, char_png,
                out_scene_ase, out_scale_png, out_trans_png,
            ),
            encoding="utf-8",
        )
        kit_lua.write_text(build_kit_lua(bp, palette_rgb, args.modules_dir, out_kit_ase), encoding="utf-8")

        for script in (scene_lua, kit_lua):
            res = subprocess.run([ase_bin, "--batch", "--script", str(script)], capture_output=True, text=True)
            if res.returncode != 0:
                print(f"[ERROR] Aseprite failed on {script.name}:\n{res.stderr}\n{res.stdout}", file=sys.stderr)
                return res.returncode

    for mult in args.export_scales:
        if mult > 1 and out_scale_png.exists():
            im = Image.open(out_scale_png)
            up = im.resize((im.width * mult, im.height * mult), Image.NEAREST)
            up_path = args.out_dir / f"scene_{prefix}_scale_check_{mult}x.png"
            up.save(up_path)
            print(f"OK {mult}x    : {up_path}")

    print(f"OK scene : {out_scene_ase}")
    print(f"OK kit   : {out_kit_ase}")
    print(f"OK PNGs  : {out_trans_png.name}, {out_scale_png.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
