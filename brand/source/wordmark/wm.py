"""Shared helpers for the GlassBox wordmark study.

Pipeline: variable font -> fontTools instancer (static instance at a weight)
-> uharfbuzz shaping (kerning applied) -> tracking / manual pair kerning
-> outlines via fontTools pens -> SVG -> raster via resvg.
"""
import io
import os

import resvg_py
import uharfbuzz as hb
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))  # .../brand
FONTS = os.path.join(ROOT, "fonts")
INST = os.path.join(HERE, ".instances")  # generated static instances (not committed)
SPEC = os.path.join(HERE, ".specimens")
FINAL = os.path.join(ROOT, "wordmark")

CHARCOAL = "#1C1D1F"
GLASS_GREY = "#8A8C90"
WHITE = "#FFFFFF"

TEXT = "GlassBox"

# key -> (display name, variable font file, axes pinned besides wght)
FAMILIES = {
    "intertight": ("Inter Tight", "intertight/InterTight[wght].ttf", {}),
    "geist": ("Geist", "geist/Geist[wght].ttf", {}),
    "instrumentsans": ("Instrument Sans", "instrument-sans/InstrumentSans[wdth,wght].ttf", {"wdth": 100}),
    "hankengrotesk": ("Hanken Grotesk", "hankengrotesk/HankenGrotesk[wght].ttf", {}),
    "albertsans": ("Albert Sans", "albertsans/AlbertSans[wght].ttf", {}),
    "schibstedgrotesk": ("Schibsted Grotesk", "schibstedgrotesk/SchibstedGrotesk[wght].ttf", {}),
    "manrope": ("Manrope", "manrope/Manrope[wght].ttf", {}),
    "onest": ("Onest", "onest/Onest[wght].ttf", {}),
    "ibmplexsans": ("IBM Plex Sans", "ibmplexsans/IBMPlexSans[wdth,wght].ttf", {"wdth": 100}),
    "librefranklin": ("Libre Franklin", "librefranklin/LibreFranklin[wght].ttf", {}),
    "publicsans": ("Public Sans", "publicsans/PublicSans[wght].ttf", {}),
    "hostgrotesk": ("Host Grotesk", "hostgrotesk/HostGrotesk[wght].ttf", {}),
    "monasans": ("Mona Sans", "monasans/MonaSans[wdth,wght].ttf", {"wdth": 100}),
    "archivo": ("Archivo", "archivo/Archivo[wdth,wght].ttf", {"wdth": 100}),
    "inter": ("Inter Display (opsz 32)", "inter/Inter[opsz,wght].ttf", {"opsz": 32}),
}

LABEL_FONT = "/usr/share/fonts/opentype/inter/Inter-Regular.otf"
LABEL_FONT_MED = "/usr/share/fonts/opentype/inter/Inter-Medium.otf"


def label_font(size, medium=False):
    return ImageFont.truetype(LABEL_FONT_MED if medium else LABEL_FONT, size)


# ---------------------------------------------------------------- instancing
def instance_path(key, wght, remove_overlaps=False):
    """Return the path of a static instance of family `key` at weight `wght` (cached on disk)."""
    os.makedirs(INST, exist_ok=True)
    suffix = "-ro" if remove_overlaps else ""
    out = os.path.join(INST, f"{key}-{int(round(wght))}{suffix}.ttf")
    if os.path.exists(out):
        return out
    _, rel, pinned = FAMILIES[key]
    vf = TTFont(os.path.join(FONTS, rel))
    limits = {a.axisTag: a.defaultValue for a in vf["fvar"].axes}
    limits.update(pinned)
    limits["wght"] = wght
    mode = instancer.OverlapMode.REMOVE if remove_overlaps else instancer.OverlapMode.KEEP_AND_SET_FLAGS
    static = instancer.instantiateVariableFont(vf, limits, inplace=False, overlap=mode)
    static.save(out)
    return out


# ---------------------------------------------------------------- shaping/layout
class Layout:
    """Shaped and spaced glyph run in font units (y up, baseline at 0)."""

    def __init__(self, font_path, text=TEXT, tracking=-0.02, pair_adjust=None, features=None):
        self.font_path = font_path
        self.text = text
        self.tracking = tracking
        self.pair_adjust = dict(pair_adjust or {})  # index of left glyph -> extra units
        self.tt = TTFont(font_path)
        self.upm = self.tt["head"].unitsPerEm
        self.glyphset = self.tt.getGlyphSet()
        order = self.tt.getGlyphOrder()
        hmtx = self.tt["hmtx"]

        with open(font_path, "rb") as fh:
            data = fh.read()
        face = hb.Face(hb.Blob(data))
        font = hb.Font(face)  # scale == upem by default
        buf = hb.Buffer()
        buf.add_str(text)
        buf.guess_segment_properties()
        hb.shape(font, buf, features or {"kern": True, "liga": True, "calt": True})

        self.track_units = round(tracking * self.upm)
        self.glyphs = []
        x = 0
        n = len(buf.glyph_infos)
        for i, (inf, pos) in enumerate(zip(buf.glyph_infos, buf.glyph_positions)):
            name = order[inf.codepoint]
            base_adv = hmtx[name][0]
            hb_kern = pos.x_advance - base_adv  # GPOS pair adjustment applied to the left glyph
            extra = 0
            if i < n - 1:
                extra = self.track_units + self.pair_adjust.get(i, 0)
            bp = BoundsPen(self.glyphset)
            self.glyphset[name].draw(bp)
            self.glyphs.append(
                dict(
                    name=name,
                    char=text[inf.cluster] if inf.cluster < len(text) else "",
                    x=x + pos.x_offset,
                    y=pos.y_offset,
                    base_adv=base_adv,
                    hb_kern=hb_kern,
                    manual=self.pair_adjust.get(i, 0),
                    adv=pos.x_advance + extra,
                    bounds=bp.bounds,  # (xMin, yMin, xMax, yMax) glyph-local
                )
            )
            x += pos.x_advance + extra
        self.total_adv = x

    # metrics -----------------------------------------------------------
    def glyph_bounds(self, ch):
        name = self.tt.getBestCmap()[ord(ch)]
        bp = BoundsPen(self.glyphset)
        self.glyphset[name].draw(bp)
        return bp.bounds

    @property
    def cap_height(self):
        # flat-topped capital: H top (fallback OS/2)
        try:
            return self.glyph_bounds("H")[3]
        except Exception:
            return self.tt["OS/2"].sCapHeight

    @property
    def x_height(self):
        try:
            return self.glyph_bounds("x")[3]
        except Exception:
            return self.tt["OS/2"].sxHeight

    @property
    def ink_bounds(self):
        xs0, ys0, xs1, ys1 = [], [], [], []
        for g in self.glyphs:
            if g["bounds"] is None:
                continue
            b = g["bounds"]
            xs0.append(g["x"] + b[0])
            xs1.append(g["x"] + b[2])
            ys0.append(g["y"] + b[1])
            ys1.append(g["y"] + b[3])
        return min(xs0), min(ys0), max(xs1), max(ys1)

    # outlines ----------------------------------------------------------
    def path_data(self, indices=None, transform=(1, 0, 0, 1, 0, 0), ntos=None):
        """SVG path data for the selected glyphs, after the given affine transform."""
        fmt = ntos or (lambda v: ("%.2f" % v).rstrip("0").rstrip("."))
        out = []
        for i, g in enumerate(self.glyphs):
            if indices is not None and i not in indices:
                continue
            pen = SVGPathPen(self.glyphset, ntos=fmt)
            a, b, c, d, e, f = transform
            # glyph placed at (gx, gy) then global transform
            gx, gy = g["x"], g["y"]
            t = (a, b, c, d, a * gx + c * gy + e, b * gx + d * gy + f)
            self.glyphset[g["name"]].draw(TransformPen(pen, t))
            out.append(pen.getCommands())
        return " ".join(out)

    def pairs_report(self):
        rows = []
        for i in range(len(self.glyphs) - 1):
            a, b = self.glyphs[i], self.glyphs[i + 1]
            rows.append((a["char"] + b["char"], a["hb_kern"], a["manual"]))
        return rows


# ---------------------------------------------------------------- rendering
def svg_cell(layout, cap_px, colors=None, pad_x=0, height_px=None, baseline_px=None, bg=None,
             split_at=5):
    """Return (svg string, width px, height px) drawing the word with cap height = cap_px.

    colors: None -> charcoal; or (color_first_part, color_second_part) split at glyph index split_at.
    Baseline is snapped to an integer pixel.
    """
    s = cap_px / layout.cap_height
    x0, y0, x1, y1 = layout.ink_bounds
    if baseline_px is None:
        baseline_px = int(round(y1 * s + 2))
    if height_px is None:
        height_px = int(baseline_px + max(0, -y0) * s + 3)
    width_px = int(round((x1 - x0) * s + 2 * pad_x)) + 1
    tx = pad_x - x0 * s
    tr = (s, 0, 0, -s, tx, baseline_px)
    parts = []
    if bg:
        parts.append(f'<rect width="100%" height="100%" fill="{bg}"/>')
    if colors is None:
        colors = (CHARCOAL, CHARCOAL)
    n = len(layout.glyphs)
    first = set(range(0, split_at))
    second = set(range(split_at, n))
    if colors[0] == colors[1]:
        parts.append(f'<path fill="{colors[0]}" d="{layout.path_data(None, tr)}"/>')
    else:
        parts.append(f'<path fill="{colors[0]}" d="{layout.path_data(first, tr)}"/>')
        parts.append(f'<path fill="{colors[1]}" d="{layout.path_data(second, tr)}"/>')
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width_px}" height="{height_px}" '
           f'viewBox="0 0 {width_px} {height_px}">' + "".join(parts) + "</svg>")
    return svg, width_px, height_px


def rasterize(svg, background=None):
    kw = dict(svg_string=svg, skip_system_fonts=True)
    if background:
        kw["background"] = background
    png = resvg_py.svg_to_bytes(**kw)
    return Image.open(io.BytesIO(bytes(png))).convert("RGBA")


def render_word(layout, cap_px, colors=None, bg=None, pad_x=0, split_at=5):
    svg, w, h = svg_cell(layout, cap_px, colors=colors, pad_x=pad_x, bg=bg, split_at=split_at)
    return rasterize(svg), svg


def paste(sheet, img, xy):
    sheet.alpha_composite(img, dest=(int(xy[0]), int(xy[1])))


def new_sheet(w, h, bg=WHITE):
    return Image.new("RGBA", (w, h), bg)


def text(draw, xy, s, size=14, fill="#55585D", medium=False, anchor="la"):
    draw.text(xy, s, font=label_font(size, medium), fill=fill, anchor=anchor)
