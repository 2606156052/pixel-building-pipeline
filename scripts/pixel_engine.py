"""
True Native 1:1 Pixel-Art Drawing Engine (103px-character scale, 62 px/m).

Enforces:
- 100% palette compliance against references/palette_46.json (46 locked colors)
- Zero pure #000000 black, zero anti-aliasing, strictly crisp integer pixel operations
- Custom crisp pixel-art typography (3x5 micro, 5x7 UI/signage, 11x11 crisp vertical KISSA serif/gothic)
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Union

import numpy as np
from PIL import Image

ColorLike = Union[str, Tuple[int, int, int]]


def hex_to_rgb(hex_str: str) -> Tuple[int, int, int]:
    h = hex_str.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


class Palette:
    """Locked 46-color Tokyo twilight palette from palette.json."""

    def __init__(self, palette_path: Union[str, Path]):
        with open(palette_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        self.by_name: Dict[str, Tuple[int, int, int]] = {}
        self.ordered_rgb: List[Tuple[int, int, int]] = []
        for _ramp_name, ramp_data in data["ramps"].items():
            for entry in ramp_data["colors"]:
                rgb = hex_to_rgb(entry["hex"])
                self.by_name[entry["name"]] = rgb
                self.ordered_rgb.append(rgb)
        self.allowed_rgb = set(self.ordered_rgb)

    def resolve(self, color: ColorLike) -> Tuple[int, int, int]:
        if isinstance(color, str):
            if color in self.by_name:
                return self.by_name[color]
            if color.startswith("#"):
                rgb = hex_to_rgb(color)
                if rgb not in self.allowed_rgb:
                    raise ValueError(f"Off-palette color: {color}")
                return rgb
            raise KeyError(f"Unknown palette color: {color}")
        if color not in self.allowed_rgb:
            raise ValueError(f"Off-palette RGB: {color}")
        return color

    def __getitem__(self, name: str) -> Tuple[int, int, int]:
        return self.by_name[name]


# Ultra-crisp 3x5 micro pixel font (for OPEN plaque, DRINK header, chalkboard, 201 doorplate)
FONT_3X5: Dict[str, List[str]] = {
    "A": [".#.", "#.#", "###", "#.#", "#.#"],
    "B": ["##.", "#.#", "##.", "#.#", "##."],
    "C": [".##", "#..", "#..", "#..", ".##"],
    "D": ["##.", "#.#", "#.#", "#.#", "##."],
    "E": ["###", "#..", "##.", "#..", "###"],
    "F": ["###", "#..", "##.", "#..", "#.."],
    "G": [".##", "#..", "#.#", "#.#", ".##"],
    "H": ["#.#", "#.#", "###", "#.#", "#.#"],
    "I": ["###", ".#.", ".#.", ".#.", "###"],
    "K": ["#.#", "#.#", "##.", "#.#", "#.#"],
    "L": ["#..", "#..", "#..", "#..", "###"],
    "M": ["#.#", "###", "###", "#.#", "#.#"],
    "N": ["###", "#.#", "#.#", "#.#", "#.#"],
    "O": [".#.", "#.#", "#.#", "#.#", ".#."],
    "P": ["##.", "#.#", "##.", "#..", "#.."],
    "R": ["##.", "#.#", "##.", "#.#", "#.#"],
    "S": [".##", "#..", ".#.", "..#", "##."],
    "T": ["###", ".#.", ".#.", ".#.", ".#."],
    "U": ["#.#", "#.#", "#.#", "#.#", "###"],
    "V": ["#.#", "#.#", "#.#", "#.#", ".#."],
    "W": ["#.#", "#.#", "###", "###", "#.#"],
    "0": ["###", "#.#", "#.#", "#.#", "###"],
    "1": [".#.", "##.", ".#.", ".#.", "###"],
    "2": ["###", "..#", "###", "#..", "###"],
    "3": ["###", "..#", "###", "..#", "###"],
    "4": ["#.#", "#.#", "###", "..#", "..#"],
    "5": ["###", "#..", "###", "..#", "###"],
    "6": ["###", "#..", "###", "#.#", "###"],
    "7": ["###", "..#", ".#.", ".#.", ".#."],
    "8": ["###", "#.#", "###", "#.#", "###"],
    "9": ["###", "#.#", "###", "..#", "###"],
    "-": ["...", "...", "###", "...", "..."],
    ".": ["...", "...", "...", "...", ".#."],
    " ": ["...", "...", "...", "...", "..."],
}

# Crisp 4x6 refined pixel font for OPEN plaque & DRINK marquee
FONT_4X6: Dict[str, List[str]] = {
    "D": ["###.", "#..#", "#..#", "#..#", "#..#", "###."],
    "R": ["###.", "#..#", "###.", "#.#.", "#..#", "#..#"],
    "I": ["###.", ".#..", ".#..", ".#..", ".#..", "###."],
    "N": ["#..#", "##.#", "#.##", "#..#", "#..#", "#..#"],
    "K": ["#..#", "#.#.", "##..", "#.#.", "#..#", "#..#"],
    "O": [".##.", "#..#", "#..#", "#..#", "#..#", ".##."],
    "P": ["###.", "#..#", "###.", "#...", "#...", "#..."],
    "E": ["####", "#...", "###.", "#...", "#...", "####"],
    "C": [".###", "#...", "#...", "#...", "#...", ".###"],
    "F": ["####", "#...", "###.", "#...", "#...", "#..."],
    "S": [".###", "#...", ".##.", "...#", "...#", "###."],
    "A": [".##.", "#..#", "#..#", "####", "#..#", "#..#"],
    " ": ["....", "....", "....", "....", "....", "...."],
}

# Razor-sharp 11x11 retro Tokyo Kissaten gothic-serif vertical signage font ("K I S S A")
FONT_KISSA_11X11: Dict[str, List[str]] = {
    "K": [
        "####...####",
        ".##.....##.",
        ".##....##..",
        ".##...##...",
        ".##..##....",
        ".#####.....",
        ".##..##....",
        ".##...##...",
        ".##....##..",
        ".##.....##.",
        "####...####",
    ],
    "I": [
        "..#######..",
        "....###....",
        "....###....",
        "....###....",
        "....###....",
        "....###....",
        "....###....",
        "....###....",
        "....###....",
        "....###....",
        "..#######..",
    ],
    "S": [
        "..#######..",
        ".###...###.",
        ".##.....##.",
        ".##........",
        "..####.....",
        "....####...",
        ".......###.",
        "........##.",
        ".##.....##.",
        ".###...###.",
        "..#######..",
    ],
    "A": [
        "....###....",
        "...#####...",
        "..##...##..",
        "..##...##..",
        ".##.....##.",
        ".#########.",
        ".##.....##.",
        ".##.....##.",
        "##.......##",
        "##.......##",
        "###.....###",
    ],
}


class NativeCanvas:
    """True 1:1 native pixel RGBA canvas strictly locked to the 46-color palette."""

    def __init__(self, width: int, height: int, palette: Palette):
        self.w = width
        self.h = height
        self.palette = palette
        self.buf = np.zeros((height, width, 4), dtype=np.uint8)

    def px(self, x: int, y: int, color: Optional[ColorLike], alpha: int = 255) -> None:
        if 0 <= x < self.w and 0 <= y < self.h:
            if color is None or alpha == 0:
                self.buf[y, x] = (0, 0, 0, 0)
            else:
                r, g, b = self.palette.resolve(color)
                self.buf[y, x] = (r, g, b, alpha)

    def clear_rect(self, x: int, y: int, w: int, h: int) -> None:
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(self.w, x + w), min(self.h, y + h)
        if x1 > x0 and y1 > y0:
            self.buf[y0:y1, x0:x1] = 0

    def fill_rect(self, x: int, y: int, w: int, h: int, color: ColorLike, alpha: int = 255) -> None:
        if w <= 0 or h <= 0:
            return
        r, g, b = self.palette.resolve(color)
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(self.w, x + w), min(self.h, y + h)
        if x1 > x0 and y1 > y0:
            self.buf[y0:y1, x0:x1] = (r, g, b, alpha)

    def rect(
        self,
        x: int,
        y: int,
        w: int,
        h: int,
        fill: Optional[ColorLike] = None,
        outline: Optional[ColorLike] = None,
    ) -> None:
        if w <= 0 or h <= 0:
            return
        if fill is not None:
            self.fill_rect(x, y, w, h, fill)
        if outline is not None:
            self.hline(x, y, w, outline)
            self.hline(x, y + h - 1, w, outline)
            self.vline(x, y, h, outline)
            self.vline(x + w - 1, y, h, outline)

    def hline(self, x: int, y: int, length: int, color: ColorLike, alpha: int = 255) -> None:
        if length <= 0 or y < 0 or y >= self.h:
            return
        r, g, b = self.palette.resolve(color)
        x0, x1 = max(0, x), min(self.w, x + length)
        if x1 > x0:
            self.buf[y, x0:x1] = (r, g, b, alpha)

    def vline(self, x: int, y: int, length: int, color: ColorLike, alpha: int = 255) -> None:
        if length <= 0 or x < 0 or x >= self.w:
            return
        r, g, b = self.palette.resolve(color)
        y0, y1 = max(0, y), min(self.h, y + length)
        if y1 > y0:
            self.buf[y0:y1, x] = (r, g, b, alpha)

    def line(self, x0: int, y0: int, x1: int, y1: int, color: ColorLike, thickness: int = 1) -> None:
        dx = abs(x1 - x0)
        dy = -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        while True:
            if thickness == 1:
                self.px(x0, y0, color)
            else:
                self.fill_rect(x0, y0, thickness, thickness, color)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy

    def circle_fill(self, cx: float, cy: float, r: float, color: ColorLike) -> None:
        r2 = r * r
        x0 = max(0, int(np.floor(cx - r)))
        x1 = min(self.w - 1, int(np.ceil(cx + r)))
        y0 = max(0, int(np.floor(cy - r)))
        y1 = min(self.h - 1, int(np.ceil(cy + r)))
        for y in range(y0, y1 + 1):
            dy2 = (y - cy) ** 2
            for x in range(x0, x1 + 1):
                if (x - cx) ** 2 + dy2 <= r2:
                    self.px(x, y, color)

    def circle_ring(self, cx: float, cy: float, r_outer: float, r_inner: float, color: ColorLike) -> None:
        ro2 = r_outer * r_outer
        ri2 = r_inner * r_inner
        x0 = max(0, int(np.floor(cx - r_outer)))
        x1 = min(self.w - 1, int(np.ceil(cx + r_outer)))
        y0 = max(0, int(np.floor(cy - r_outer)))
        y1 = min(self.h - 1, int(np.ceil(cy + r_outer)))
        for y in range(y0, y1 + 1):
            dy2 = (y - cy) ** 2
            for x in range(x0, x1 + 1):
                d2 = (x - cx) ** 2 + dy2
                if ri2 < d2 <= ro2:
                    self.px(x, y, color)

    def polygon_fill(self, points: List[Tuple[int, int]], color: ColorLike) -> None:
        if len(points) < 3:
            return
        ys = [p[1] for p in points]
        y_min = max(0, min(ys))
        y_max = min(self.h - 1, max(ys))
        n = len(points)
        for y in range(y_min, y_max + 1):
            xs: List[float] = []
            for i in range(n):
                x1, y1 = points[i]
                x2, y2 = points[(i + 1) % n]
                if y1 == y2:
                    continue
                if (y1 <= y < y2) or (y2 <= y < y1):
                    xs.append(x1 + (y - y1) * (x2 - x1) / float(y2 - y1))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                a = int(np.floor(xs[i] + 0.5))
                b = int(np.floor(xs[i + 1] + 0.5))
                if b >= a:
                    self.hline(a, y, b - a + 1, color)

    def draw_text(
        self,
        x: int,
        y: int,
        text: str,
        color: ColorLike,
        font: str = "3x5",
        spacing: int = 1,
    ) -> None:
        if font == "4x6":
            table = FONT_4X6
        elif font == "kissa11":
            table = FONT_KISSA_11X11
        else:
            table = FONT_3X5
        cx = x
        for ch in text:
            glyph = table.get(ch.upper(), table.get(" "))
            if glyph is None:
                continue
            gw = len(glyph[0])
            for ry, row in enumerate(glyph):
                for rx, bit in enumerate(row):
                    if bit == "#":
                        self.px(cx + rx, y + ry, color)
            cx += gw + spacing

    def to_image(self) -> Image.Image:
        return Image.fromarray(self.buf)


def verify_native_image(img: Image.Image, palette: Palette, allow_semi_alpha: bool = False) -> Dict[str, object]:
    """Strict 46-color palette & alpha verification."""
    arr = np.array(img.convert("RGBA"))
    alpha = arr[:, :, 3]
    opaque_mask = alpha == 255
    semi_mask = (alpha > 0) & (alpha < 255)
    visible_mask = alpha > 0

    vis_rgb = arr[visible_mask][:, :3]
    unique_colors = set(map(tuple, vis_rgb.tolist()))
    off_palette = unique_colors - palette.allowed_rgb
    has_pure_black = (0, 0, 0) in unique_colors

    compliant = (
        len(off_palette) == 0
        and not has_pure_black
        and (allow_semi_alpha or int(semi_mask.sum()) == 0)
    )
    return {
        "width": img.width,
        "height": img.height,
        "opaque_pixels": int(opaque_mask.sum()),
        "semi_alpha_pixels": int(semi_mask.sum()),
        "unique_colors": len(unique_colors),
        "off_palette_count": len(off_palette),
        "has_pure_black": has_pure_black,
        "compliant": compliant,
    }
