# Perceptual Color-Harmony Verification & Adjustment Guide

Even when 100% of pixels come from a palette extracted directly from reference art, generated buildings can still appear **too vivid or too high-contrast** for two reasons:
1. **Macro-Surface Chroma Inflation**: High-chroma accent swatches (e.g., bright brick red, golden amber, vivid foliage) that only occupied tiny `1–2%` accent pixels in the reference get applied to large walls, awnings, or shelving.
2. **Internal Outline Micro-Contrast**: Over-using the darkest ink color (`#292234`) on internal brick mortar, wood slat grooves, and awning stitches adjacent to bright highlights creates sharp comic-book contrast instead of the reference's soft dusty dusk atmosphere.

## 1. Perceptual Verification Gate (Zero Rigid Color-Share Quotas)

Never enforce brittle "force gray > 70%" rules. Instead, run [verify_color_harmony.py](../scripts/verify_color_harmony.py) on every assembled transparent scene against the user's reference image(s):

```bash
python3 scripts/verify_color_harmony.py \
  --ref path/to/ref1.png path/to/ref2.png \
  --check path/to/scene_transparent.png
```

It evaluates holistic perceptual metrics on foreground pixels only:
- **Hasler–Süsstrunk Colorfulness ($M$)** & **CIELAB Mean/P90 Chroma ($C^*$)** & **HSV Mean Saturation ($S$)**
- **Luminance Contrast Spread ($L^*_{P90} - L^*_{P10}$)**
- **4-Neighbor Local Micro-Contrast ($\Delta E_{76}$ and $|\Delta L^*|$)**

Exit code `0` = `PASS`; exit code `2` = `TOO_VIBRANT`, `TOO_CONTRASTY`, or `TOO_VIBRANT_AND_CONTRASTY`.

## 2. Proven Adjustment Strategies (When Flagged Too Vibrant / Contrasty)

Always run adjustments at the **modular sprite + palette level** (keeping crisp 1:1 pixel art, zero AA, zero blur, ≤48 locked colors) and compare multiple strategies side-by-side against the reference before committing:

1. **Strategy A — CIELCH Soft-Knee Chroma + Dynamic Compression**: Uniformly compresses high-chroma palette colors (`C* > 13`) and narrows highlight/shadow extremes. Fast, but can flatten deep twilight shadows and interior warmth.
2. **Strategy B — Atmospheric Dusk Veil Grade**: Blends palette midtones/shadows gently toward a cool dusty twilight slate-plum (`~#4d4955`). Good unity, slightly hazy on dark glass.
3. **Strategy C — Semantic Material-Aware Muting + Smart Internal Seam Softening *(Recommended Best-in-Class)***:
   - Mutes chroma on **exterior macro surfaces** (walls, awnings, railings, exterior wood/brick) and mattes harsh metal highlights.
   - Detects **interior dark ink seams** (`#292234` pixels surrounded by opaque module pixels on brick mortar, panel joints, louver slats, awning seams — NOT outer silhouettes!) and steps them to softened mid-plum seams (`~#413c4a` / `#4f4b56`), eliminating harsh local micro-contrast while keeping crisp silhouettes.
   - Preserves gentle **dusty sage-parchment warmth** inside lit windows and small focal lighting props so the scene stays atmospheric, readable, and alive without looking muddy or washed out.
   - Embed the final calibrated palette (`≤48` colors) into all `.aseprite` files and re-run `verify_color_harmony.py` + `verify_pixel_pack.py` to confirm `PASS`.
