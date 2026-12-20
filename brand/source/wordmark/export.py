"""Export the final GlassBox wordmark as outlined SVG (no font dependency) + PNG previews + metrics JSON.

SVG coordinate system = font units of the static instance (1 unit = 1/upm em), y down,
origin at the top-left of the tight ink bounding box. Default display size: 0.1 px per unit.
"""
import argparse
import datetime
import io
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cairosvg  # noqa: E402
import numpy as np  # noqa: E402
import wm  # noqa: E402
from fontTools.pens.boundsPen import BoundsPen  # noqa: E402
from fontTools.pens.svgPathPen import SVGPathPen  # noqa: E402
from fontTools.pens.transformPen import TransformPen  # noqa: E402
from fontTools.ttLib import TTFont  # noqa: E402
from PIL import Image  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--family", default="instrumentsans")
ap.add_argument("--weight", type=int, default=600)
ap.add_argument("--tracking", type=float, default=-0.015)
ap.add_argument("--kern", default="4:-10", help="manual pair kerning, left-glyph index:units, comma separated")
ap.add_argument("--outdir", default=wm.FINAL)
ap.add_argument("--name", default="glassbox-wordmark")
ap.add_argument("--twotone", action="store_true", help="also export the two-tone variant")
ap.add_argument("--display-scale", type=float, default=0.1, help="px per SVG unit for width/height attributes")
args = ap.parse_args()

kern = {int(i): int(u) for i, u in (it.split(":") for it in filter(None, args.kern.split(",")))}
os.makedirs(args.outdir, exist_ok=True)

font_path = wm.instance_path(args.family, args.weight, remove_overlaps=True)
lay = wm.Layout(font_path, tracking=args.tracking, pair_adjust=kern)
tt = lay.tt
gs = lay.glyphset
upm = lay.upm

# exact ink bounds of the placed glyphs (font units, y up)
bp = BoundsPen(gs)
for g in lay.glyphs:
    gs[g["name"]].draw(TransformPen(bp, (1, 0, 0, 1, g["x"], g["y"])))
xMin, yMin, xMax, yMax = bp.bounds
# integer, outward-rounded viewBox (all outline points are integers or .5 midpoints)
import math  # noqa: E402

vx0, vy0, vx1, vy1 = math.floor(xMin), math.floor(yMin), math.ceil(xMax), math.ceil(yMax)
W, H = vx1 - vx0, vy1 - vy0
baseline_y = vy1  # SVG y of the baseline (font y = 0)


def fmt(v):
    v = round(v, 2)
    if v == int(v):
        return str(int(v))
    return ("%.2f" % v).rstrip("0").rstrip(".")


IDS = ["G", "l", "a", "s-1", "s-2", "B", "o", "x"]


def glyph_paths():
    out = []
    for i, g in enumerate(lay.glyphs):
        pen = SVGPathPen(gs, ntos=fmt)
        t = (1, 0, 0, -1, g["x"] - vx0, vy1 - g["y"])
        gs[g["name"]].draw(TransformPen(pen, t))
        out.append((IDS[i] if i < len(IDS) else f"g{i}", pen.getCommands()))
    return out


paths = glyph_paths()


def svg_doc(fill_first, fill_second=None, title="GlassBox"):
    fill_second = fill_second or fill_first
    dw, dh = W * args.display_scale, H * args.display_scale
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{fmt(dw)}" height="{fmt(dh)}" '
        f'role="img" aria-label="{title}">',
        f"  <title>{title}</title>",
    ]
    if fill_first == fill_second:
        lines.append(f'  <g id="wordmark" fill="{fill_first}">')
        for gid, d in paths:
            lines.append(f'    <path id="{gid}" d="{d}"/>')
        lines.append("  </g>")
    else:
        lines.append(f'  <g id="wordmark">')
        lines.append(f'    <g id="glass" fill="{fill_first}">')
        for gid, d in paths[:5]:
            lines.append(f'      <path id="{gid}" d="{d}"/>')
        lines.append("    </g>")
        lines.append(f'    <g id="box" fill="{fill_second}">')
        for gid, d in paths[5:]:
            lines.append(f'      <path id="{gid}" d="{d}"/>')
        lines.append("    </g>")
        lines.append("  </g>")
    lines.append("</svg>")
    return "\n".join(lines) + "\n"


variants = {
    f"{args.name}-charcoal.svg": svg_doc(wm.CHARCOAL),
    f"{args.name}-white.svg": svg_doc(wm.WHITE),
}
if args.twotone:
    variants[f"{args.name}-twotone-on-light.svg"] = svg_doc(wm.GLASS_GREY, wm.CHARCOAL)
    variants[f"{args.name}-twotone-on-dark.svg"] = svg_doc(wm.GLASS_GREY, wm.WHITE)
for fn, doc in variants.items():
    with open(os.path.join(args.outdir, fn), "w", encoding="utf-8") as fh:
        fh.write(doc)
    assert "<text" not in doc and "font" not in doc.lower()
    print("wrote", os.path.join(args.outdir, fn), len(doc), "bytes")


# ---------------------------------------------------------------- PNG previews (from the SVG files)
def render_svg_file(path, px_per_unit):
    with open(path, encoding="utf-8") as fh:
        doc = fh.read()
    # render at the exact requested scale by overriding width/height
    doc = doc.replace(f'width="{fmt(W * args.display_scale)}" height="{fmt(H * args.display_scale)}"',
                      f'width="{fmt(W * px_per_unit)}" height="{fmt(H * px_per_unit)}"')
    return wm.rasterize(doc)


scale2x = args.display_scale * 2
pad = round(lay.cap_height * scale2x)  # clear space = 1 cap height on every side
previews = [
    (f"{args.name}-charcoal.svg", wm.WHITE, f"{args.name}-charcoal-on-white@2x.png"),
    (f"{args.name}-white.svg", wm.CHARCOAL, f"{args.name}-white-on-charcoal@2x.png"),
]
if args.twotone:
    previews += [
        (f"{args.name}-twotone-on-light.svg", wm.WHITE, f"{args.name}-twotone-on-white@2x.png"),
        (f"{args.name}-twotone-on-dark.svg", wm.CHARCOAL, f"{args.name}-twotone-on-charcoal@2x.png"),
    ]
for svgname, bg, pngname in previews:
    art = render_svg_file(os.path.join(args.outdir, svgname), scale2x)
    canvas = Image.new("RGBA", (art.width + 2 * pad, art.height + 2 * pad), bg)
    canvas.alpha_composite(art, (pad, pad))
    canvas.convert("RGB").save(os.path.join(args.outdir, pngname))
    print("wrote", os.path.join(args.outdir, pngname), canvas.size)

# cross-check: a second renderer (cairo) must agree with resvg
with open(os.path.join(args.outdir, f"{args.name}-charcoal.svg"), "rb") as fh:
    svgbytes = fh.read()
cimg = Image.open(io.BytesIO(cairosvg.svg2png(bytestring=svgbytes, output_width=int(round(W * scale2x)),
                                              output_height=int(round(H * scale2x))))).convert("RGBA")
rimg = render_svg_file(os.path.join(args.outdir, f"{args.name}-charcoal.svg"), scale2x)
if cimg.size == rimg.size:
    diff = np.abs(np.array(cimg)[:, :, 3].astype(int) - np.array(rimg)[:, :, 3].astype(int))
    print(f"resvg vs cairo alpha diff: mean {diff.mean():.3f}, max {diff.max()} (size {rimg.size})")
else:
    print("size mismatch", cimg.size, rimg.size)


# ---------------------------------------------------------------- metrics
def gb(ch):
    return lay.glyph_bounds(ch)


def stem_width(ch, y_frac=0.5):
    """Horizontal thickness of the left vertical stem of a glyph at a given height (font units)."""
    from fontTools.pens.recordingPen import DecomposingRecordingPen  # noqa: F401
    S = 2.0
    name = tt.getBestCmap()[ord(ch)]
    b = gb(ch)
    pen = SVGPathPen(gs, ntos=fmt)
    gs[name].draw(TransformPen(pen, (S, 0, 0, -S, -b[0] * S + 5, b[3] * S + 5)))
    w_, h_ = int((b[2] - b[0]) * S) + 10, int((b[3] - b[1]) * S) + 10
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" width="{w_}" height="{h_}"><path d="{pen.getCommands()}"/></svg>'
    a = np.array(wm.rasterize(svg))[:, :, 3] > 127
    row = int(5 + (b[3] - (b[1] + (b[3] - b[1]) * y_frac)) * S)
    xs = np.nonzero(a[row])[0]
    runs = np.split(xs, np.where(np.diff(xs) != 1)[0] + 1)
    return round(len(runs[0]) / S)


def num(v):
    v = round(float(v), 2)
    return int(v) if v == int(v) else v


cap = num(lay.cap_height)
xh = num(lay.x_height)
o_b = gb("o")
G_b = gb("G")
l_b = gb("l")
name_tbl = TTFont(wm.os.path.join(wm.FONTS, wm.FAMILIES[args.family][1]))["name"]
# ship the source variable font and its licence next to the artwork
import shutil  # noqa: E402

font_dir = os.path.join(args.outdir, "font")
os.makedirs(font_dir, exist_ok=True)
src_font = os.path.join(wm.FONTS, wm.FAMILIES[args.family][1])
shutil.copy2(src_font, font_dir)
shutil.copy2(os.path.join(os.path.dirname(src_font), "OFL.txt"), font_dir)
metrics = {
    "wordmark": "GlassBox",
    "generated": datetime.date.today().isoformat(),
    "typeface": wm.FAMILIES[args.family][0],
    "typeface_version": name_tbl.getDebugName(5),
    "source_font_file": "font/" + os.path.basename(src_font),
    "licence": "SIL Open Font License 1.1, no Reserved Font Name (font/OFL.txt). The SVG is outlined artwork "
               "and needs no font.",
    "instance": {"wght": args.weight, **{k: v for k, v in wm.FAMILIES[args.family][2].items()}},
    "overlaps_removed": True,
    "tracking": {"em_fraction": args.tracking, "font_units_per_gap": lay.track_units},
    "kerning": {
        "source": "font GPOS kerning applied via HarfBuzz, plus manual pair adjustments",
        "pairs": [
            {"pair": lay.glyphs[i]["char"] + lay.glyphs[i + 1]["char"],
             "gpos_units": lay.glyphs[i]["hb_kern"],
             "manual_units": lay.glyphs[i]["manual"],
             "tracking_units": lay.track_units}
            for i in range(len(lay.glyphs) - 1)
        ],
    },
    "svg_units": "font units of the instance; 1 em = units_per_em; y axis points down; origin = top-left of tight ink box",
    "units_per_em": upm,
    "viewBox": [0, 0, W, H],
    "overall_width": W,
    "overall_height": H,
    "default_display_size_px": {"width": round(W * args.display_scale, 2), "height": round(H * args.display_scale, 2),
                                "px_per_unit": args.display_scale},
    "baseline_y": baseline_y,
    "baseline_from_bottom": H - baseline_y,
    "cap_band_y": [baseline_y - cap, baseline_y],
    "cap_height": cap,
    "cap_height_top_y": baseline_y - cap,
    "x_height": xh,
    "x_height_top_y": baseline_y - xh,
    "ascender_l_top_y": baseline_y - l_b[3],
    "ink_top_y": 0,
    "ink_bottom_y": H,
    "overshoot_above_cap_units": num(G_b[3] - cap),
    "overshoot_below_baseline_units": num(-min(o_b[1], G_b[1])),
    "ratios": {
        "cap_height_over_overall_height": round(cap / H, 4),
        "x_height_over_cap_height": round(xh / cap, 4),
        "overall_width_over_cap_height": round(W / cap, 4),
    },
    "stems_units": {"l_vertical_stem": stem_width("l"), "B_vertical_stem": stem_width("B", 0.25)},
    "glyph_origins_x": [{"glyph": g["char"], "x": num(g["x"] - vx0), "ink_left": num(g["x"] + g["bounds"][0] - vx0),
                         "ink_right": num(g["x"] + g["bounds"][2] - vx0)} for g in lay.glyphs],
    "colours": {"charcoal": wm.CHARCOAL, "white": wm.WHITE, "two_tone_glass_grey": wm.GLASS_GREY},
    "lockup_notes": "To align an icon to the cap height: icon top at cap_height_top_y and bottom at baseline_y "
                    "(scale factor = desired cap height px / cap_height). Round letters overshoot those lines by "
                    "the overshoot values, which is intended.",
}
with open(os.path.join(args.outdir, f"{args.name}-metrics.json"), "w", encoding="utf-8") as fh:
    json.dump(metrics, fh, indent=2, ensure_ascii=False)
    fh.write("\n")
print(json.dumps({k: metrics[k] for k in ("units_per_em", "viewBox", "baseline_y", "cap_height", "cap_height_top_y",
                                          "x_height", "x_height_top_y", "ascender_l_top_y", "stems_units")}, indent=1))
print("kerning:", [(p["pair"], p["gpos_units"], p["manual_units"]) for p in metrics["kerning"]["pairs"]])
