#!/usr/bin/env python3
"""
Portable Perceptual Color-Harmony & Vibrancy Verification Gate (Pure Pillow + NumPy).

Measures holistic perceptual vibrancy & micro-contrast (NO rigid color-share quotas):
- Hasler-Susstrunk Perceptual Colorfulness Index (M)
- CIELAB Chroma (C*) mean, P75, P90, and high-chroma fraction (C* > 20, C* > 30)
- HSV Saturation (S) mean & P90
- CIELAB Luminance (L*) contrast spread (P90 - P10)
- 4-neighbor Local Micro-Contrast Energy (mean dE76 & |dL*|)

Compares candidate asset PNG(s) directly against one or more user reference PNG(s)
(automatically masking transparent pixels and chroma-key green backgrounds).

Usage:
  python3 verify_color_harmony.py --ref ref1.png ref2.png --check asset1.png asset2.png
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List

import numpy as np
from PIL import Image


def srgb_to_lab(rgb_u8: np.ndarray):
    srgb = rgb_u8.astype(np.float64) / 255.0
    lin = np.where(srgb <= 0.04045, srgb / 12.92, ((srgb + 0.055) / 1.055) ** 2.4)
    X = lin[..., 0] * 0.4124564 + lin[..., 1] * 0.3575761 + lin[..., 2] * 0.1804375
    Y = lin[..., 0] * 0.2126729 + lin[..., 1] * 0.7151522 + lin[..., 2] * 0.0721750
    Z = lin[..., 0] * 0.0193339 + lin[..., 1] * 0.1191920 + lin[..., 2] * 0.9503041
    x, y, z = X / 0.95047, Y / 1.00000, Z / 1.08883
    eps, kappa = 216.0 / 24389.0, 24389.0 / 27.0

    def f(t):
        return np.where(t > eps, np.cbrt(t), (kappa * t + 16.0) / 116.0)

    fx, fy, fz = f(x), f(y), f(z)
    return 116.0 * fy - 16.0, 500.0 * (fx - fy), 200.0 * (fy - fz)


def hasler_susstrunk_m(rgb_u8: np.ndarray) -> float:
    R, G, B = rgb_u8[:, 0].astype(np.float64), rgb_u8[:, 1].astype(np.float64), rgb_u8[:, 2].astype(np.float64)
    rg = R - G
    yb = 0.5 * (R + G) - B
    return float(np.sqrt(np.var(rg) + np.var(yb)) + 0.3 * np.sqrt(np.mean(rg) ** 2 + np.mean(yb) ** 2))


def foreground_mask(rgba: np.ndarray) -> np.ndarray:
    h, w = rgba.shape[:2]
    rgb = rgba[:, :, :3].astype(np.int32)
    mask = rgba[:, :, 3] >= 128
    r, g, b = rgb[:, :, 0], rgb[:, :, 1], rgb[:, :, 2]

    # Exclude chroma-key green (#00ff00 / #28ff00) + 1px bilinear green fringe
    is_green = (g > 150) & ((g - np.maximum(r, b)) > 55)
    dil = is_green.copy()
    dil[1:, :] |= is_green[:-1, :]
    dil[:-1, :] |= is_green[1:, :]
    dil[:, 1:] |= is_green[:, :-1]
    dil[:, :-1] |= is_green[:, 1:]
    fringe = dil & ((g - np.maximum(r, b)) > 20) & (g > 95)
    mask &= ~(is_green | fringe)

    # Exclude uniform solid screenshot window frame touching the outer canvas edge
    # (e.g., flat neutral gray app border around a canvas screenshot)
    edge_px = np.concatenate([rgb[0, :], rgb[-1, :], rgb[:, 0], rgb[:, -1]], axis=0)
    edge_sat = edge_px.max(axis=1) - edge_px.min(axis=1)
    neutral_edge = edge_px[(edge_sat <= 6) & (edge_px[:, 0] >= 140)]
    if len(neutral_edge) > 0.25 * len(edge_px):
        bg_val = np.median(neutral_edge, axis=0)
        near_border = (
            (np.abs(r - bg_val[0]) <= 6)
            & (np.abs(g - bg_val[1]) <= 6)
            & (np.abs(b - bg_val[2]) <= 6)
        )
        # Keep only pixels connected to outer frame edges via fast iterative propagation
        border_mask = np.zeros((h, w), dtype=bool)
        border_mask[0, :] = near_border[0, :]
        border_mask[-1, :] = near_border[-1, :]
        border_mask[:, 0] |= near_border[:, 0]
        border_mask[:, -1] |= near_border[:, -1]
        # Strip contiguous top/bottom/left/right frame bands
        for row in range(1, h):
            if np.mean(near_border[row, :]) > 0.85:
                border_mask[row, :] |= near_border[row, :]
            else:
                break
        for col in range(w - 2, -1, -1):
            if np.mean(near_border[:, col]) > 0.85:
                border_mask[:, col] |= near_border[:, col]
            else:
                break
        mask &= ~border_mask

    return mask


def measure_image(path: Path, step: int = 1) -> Dict[str, Any]:
    rgba = np.array(Image.open(path).convert("RGBA"))
    mask = foreground_mask(rgba)
    fg_rgb = rgba[:, :, :3][mask]
    if len(fg_rgb) == 0:
        raise ValueError(f"No foreground pixels detected in {path}")

    L_map, a_map, b_map = srgb_to_lab(rgba[:, :, :3])
    L, a, b = L_map[mask], a_map[mask], b_map[mask]
    C = np.sqrt(a * a + b * b)

    f = fg_rgb.astype(np.float64) / 255.0
    cmax, cmin = f.max(axis=-1), f.min(axis=-1)
    S = np.where(cmax > 1e-12, (cmax - cmin) / np.maximum(cmax, 1e-12), 0.0)

    # 4-neighbor local micro-contrast on valid foreground pairs
    dE_vals, dL_vals = [], []
    if rgba.shape[0] > step:
        vm = mask[step:, :] & mask[:-step, :]
        if vm.any():
            dl = L_map[step:, :][vm] - L_map[:-step, :][vm]
            da = a_map[step:, :][vm] - a_map[:-step, :][vm]
            db = b_map[step:, :][vm] - b_map[:-step, :][vm]
            dE_vals.append(np.sqrt(dl * dl + da * da + db * db))
            dL_vals.append(np.abs(dl))
    if rgba.shape[1] > step:
        hm = mask[:, step:] & mask[:, :-step]
        if hm.any():
            dl = L_map[:, step:][hm] - L_map[:, :-step][hm]
            da = a_map[:, step:][hm] - a_map[:, :-step][hm]
            db = b_map[:, step:][hm] - b_map[:, :-step][hm]
            dE_vals.append(np.sqrt(dl * dl + da * da + db * db))
            dL_vals.append(np.abs(dl))

    all_dE = np.concatenate(dE_vals) if dE_vals else np.array([0.0])
    all_dL = np.concatenate(dL_vals) if dL_vals else np.array([0.0])

    return {
        "file": str(path),
        "fg_pixels": int(len(fg_rgb)),
        "colorfulness_M": round(hasler_susstrunk_m(fg_rgb), 2),
        "chroma_mean": round(float(np.mean(C)), 2),
        "chroma_p75": round(float(np.percentile(C, 75)), 2),
        "chroma_p90": round(float(np.percentile(C, 90)), 2),
        "frac_chroma_gt_20": round(float(np.mean(C > 20.0) * 100.0), 1),
        "frac_chroma_gt_30": round(float(np.mean(C > 30.0) * 100.0), 1),
        "hsv_s_mean": round(float(np.mean(S)), 3),
        "lstar_spread_p90_p10": round(float(np.percentile(L, 90) - np.percentile(L, 10)), 1),
        "micro_dE": round(float(np.mean(all_dE)), 2),
        "micro_dL": round(float(np.mean(all_dL)), 2),
    }


def evaluate_against_refs(cand: Dict[str, Any], refs: List[Dict[str, Any]]) -> Dict[str, Any]:
    max_M = max(r["colorfulness_M"] for r in refs) + 3.0
    max_C = max(r["chroma_mean"] for r in refs) + 1.5
    max_P90 = max(r["chroma_p90"] for r in refs) + 3.0
    max_S = max(r["hsv_s_mean"] for r in refs) + 0.035
    max_Lspr = max(r["lstar_spread_p90_p10"] for r in refs) + 6.0
    max_dE = max(r["micro_dE"] for r in refs) + 0.80
    max_dL = max(r["micro_dL"] for r in refs) + 0.80

    vib_flags, con_flags = [], []
    if cand["colorfulness_M"] > max_M:
        vib_flags.append(f"M={cand['colorfulness_M']} > {max_M:.2f}")
    if cand["chroma_mean"] > max_C:
        vib_flags.append(f"C*_mean={cand['chroma_mean']} > {max_C:.2f}")
    if cand["chroma_p90"] > max_P90:
        vib_flags.append(f"C*_p90={cand['chroma_p90']} > {max_P90:.2f}")
    if cand["hsv_s_mean"] > max_S:
        vib_flags.append(f"HSV_S={cand['hsv_s_mean']} > {max_S:.3f}")
    if cand["lstar_spread_p90_p10"] > max_Lspr:
        con_flags.append(f"L_spread={cand['lstar_spread_p90_p10']} > {max_Lspr:.1f}")
    if cand["micro_dE"] > max_dE:
        con_flags.append(f"micro_dE={cand['micro_dE']} > {max_dE:.2f}")
    if cand["micro_dL"] > max_dL:
        con_flags.append(f"micro_dL={cand['micro_dL']} > {max_dL:.2f}")

    if vib_flags and con_flags:
        verdict = "TOO_VIBRANT_AND_CONTRASTY"
    elif vib_flags:
        verdict = "TOO_VIBRANT"
    elif con_flags:
        verdict = "TOO_CONTRASTY"
    else:
        verdict = "PASS"

    return {**cand, "verdict": verdict, "flags": vib_flags + con_flags}


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify perceptual vibrancy & contrast against reference images.")
    parser.add_argument("--ref", type=Path, nargs="+", required=True, help="Reference PNG(s) defining target mood")
    parser.add_argument("--check", type=Path, nargs="+", required=True, help="Candidate PNG(s) to evaluate")
    parser.add_argument("--ref-step", type=int, default=2, help="Neighbor pitch on bilinear-zoomed refs (default: 2)")
    parser.add_argument("--json-out", type=Path, default=None, help="Optional JSON report path")
    args = parser.parse_args()

    refs = [measure_image(p, step=args.ref_step) for p in args.ref]
    results = [evaluate_against_refs(measure_image(p, step=1), refs) for p in args.check]

    print("=== Reference Envelope ===")
    for r in refs:
        print(
            f"  [REF] {Path(r['file']).name}: M={r['colorfulness_M']} C*={r['chroma_mean']} "
            f"S={r['hsv_s_mean']} L_spr={r['lstar_spread_p90_p10']} dE={r['micro_dE']} |dL|={r['micro_dL']}"
        )

    print("=== Candidate Verification ===")
    all_pass = True
    for c in results:
        if c["verdict"] != "PASS":
            all_pass = False
        flag_str = f" ({', '.join(c['flags'])})" if c["flags"] else ""
        print(
            f"  [{c['verdict']}] {Path(c['file']).name}: M={c['colorfulness_M']} C*={c['chroma_mean']} "
            f"S={c['hsv_s_mean']} L_spr={c['lstar_spread_p90_p10']} dE={c['micro_dE']} |dL|={c['micro_dL']}{flag_str}"
        )

    if args.json_out:
        args.json_out.write_text(json.dumps({"references": refs, "candidates": results}, indent=2), encoding="utf-8")

    return 0 if all_pass else 2


if __name__ == "__main__":
    sys.exit(main())
