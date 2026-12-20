"""GlassBox logotype: the "o" of "Box" replaced by the glass-cube mark (a box inside the word Box).

Works on the outlined Instrument Sans wordmark (font units, UPM 1000, y down, baseline 730,
x-height top 220, cap top 10). Every variant is one colour so it behaves like type.

The mark is a pointy-top isometric cube (the icon's silhouette):
  ring   = the glass case, drawn as a hexagon outline with stroke weight close to the font's stems
  core   = a solid cube split into three faces by gaps (reads as a cube in one colour)
  wire   = the case's front edges (a "Y") instead of a core: an open, see-through box
"""

from __future__ import annotations

import math
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
WORDMARK = os.path.join(HERE, "..", "wordmark", "glassbox-wordmark-charcoal.svg")
C30 = math.cos(math.radians(30))

BASELINE, XTOP, CAPTOP = 730, 220, 10
B_INK_RIGHT = 3066
X_INK_LEFT, X_INK_RIGHT = 3650, 4183
O_INK = (3111, 3655)


def glyph_paths():
    s = open(WORDMARK).read()
    return {m.group(1): m.group(2) for m in re.finditer(r'<path id="([^"]+)"\s+d="([^"]+)"', s)}


def P(x, y, z):
    return ((x - y) * C30, (x + y) * 0.5 - z)


HEX = [(-1, -1, 1), (1, -1, 1), (1, -1, -1), (1, 1, -1), (-1, 1, -1), (-1, 1, 1)]
TOP = [(-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1)]
LEFT = [(-1, 1, 1), (1, 1, 1), (1, 1, -1), (-1, 1, -1)]
RIGHT = [(1, -1, 1), (1, 1, 1), (1, 1, -1), (1, -1, -1)]


def inset(poly, d):
    n = len(poly)
    area = sum(poly[i][0] * poly[(i + 1) % n][1] - poly[(i + 1) % n][0] * poly[i][1] for i in range(n))
    sign = 1 if area > 0 else -1
    lines = []
    for i in range(n):
        (x1, y1), (x2, y2) = poly[i], poly[(i + 1) % n]
        dx, dy = x2 - x1, y2 - y1
        L = math.hypot(dx, dy)
        nx, ny = -dy / L * sign, dx / L * sign
        lines.append(((x1 + nx * d, y1 + ny * d), (dx, dy)))
    out = []
    for i in range(n):
        (p1, d1), (p2, d2) = lines[i - 1], lines[i]
        den = d1[0] * d2[1] - d1[1] * d2[0]
        t = ((p2[0] - p1[0]) * d2[1] - (p2[1] - p1[1]) * d2[0]) / den
        out.append((p1[0] + d1[0] * t, p1[1] + d1[1] * t))
    return out


def ring_path(cx, cy, H, t):
    """Hexagon ring as one even-odd path: outer silhouette minus the inner (inset by t)."""
    k = H / 4.0
    outer = [(cx + x * k, cy + y * k) for x, y in (P(*v) for v in HEX)]
    inner = inset(outer, t)
    def d(pts):
        return "M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in pts) + " Z"
    return f'<path fill-rule="evenodd" d="{d(outer)} {d(inner[::-1])}"/>'


def core_path(cx, cy, H, scale, gap):
    k = H / 4.0 * scale
    out = []
    for face in (TOP, LEFT, RIGHT):
        pts = [(cx + x * k, cy + y * k) for x, y in (P(*v) for v in face)]
        pts = inset(pts, gap / 2)
        out.append("M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in pts) + " Z")
    return f'<path d="{" ".join(out)}"/>'


def wire_path(cx, cy, H, t):
    """The front Y of the case as filled quadrilaterals (no strokes, no currentColor), each running
    from the centre to the ring's inner corner, so the file renders identically when inlined."""
    k = H / 4.0
    outer = [(cx + x * k, cy + y * k) for x, y in (P(*v) for v in HEX)]
    inner = inset(outer, t * 0.5)
    polys = []
    for i in (1, 3, 5):  # upper-right, bottom, upper-left
        x2, y2 = inner[i]
        dx, dy = x2 - cx, y2 - cy
        L = math.hypot(dx, dy)
        nx, ny = -dy / L * t / 2, dx / L * t / 2
        pts = [(cx + nx, cy + ny), (x2 + nx, y2 + ny), (x2 - nx, y2 - ny), (cx - nx, cy - ny)]
        polys.append("M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in pts) + " Z")
    # a small hexagonal hub fills the notch where the three bars meet at the centre
    hub = [(cx + math.cos(math.radians(a)) * t * 0.577, cy + math.sin(math.radians(a)) * t * 0.577) for a in range(-90, 270, 60)]
    polys.append("M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in hub) + " Z")
    # separate elements: overlapping sub-paths of opposite winding would cancel under nonzero fill
    return "".join(f'<path d="{p}"/>' for p in polys)


def build(variant: dict, colour="#1C1D1F") -> tuple[str, float]:
    """variant: H (mark height), t (ring weight), core (scale or 0), gap, wire (bool),
    lgap (B to mark ink gap), rgap (mark to x ink gap), dy (vertical offset of the centre)."""
    g = glyph_paths()
    H, t = variant["H"], variant["t"]
    W = H * C30  # pointy-top hexagon width
    left = B_INK_RIGHT + variant.get("lgap", 60)
    cx = left + W / 2
    cy = (XTOP + BASELINE) / 2 + variant.get("dy", 0)
    mark = ring_path(cx, cy, H, t) if t >= 1 else ""
    if variant.get("core"):
        mark += core_path(cx, cy, H, variant["core"], variant.get("gap", 50))
    if variant.get("wire"):
        mark += wire_path(cx, cy, H, t)
    x_shift = (left + W + variant.get("rgap", 30)) - X_INK_LEFT
    total_w = X_INK_RIGHT + x_shift
    paths = "".join(f'<path d="{g[k]}"/>' for k in ("G", "l", "a", "s-1", "s-2", "B"))
    paths += f'<g transform="translate({x_shift:.1f} 0)"><path d="{g["x"]}"/></g>'
    top = min(0, cy - H / 2)
    bottom = max(740, cy + H / 2)
    vb = f"0 {top:.1f} {total_w:.1f} {bottom - top:.1f}"
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{vb}" width="{total_w / 10:.1f}" '
           f'height="{(bottom - top) / 10:.1f}" role="img" aria-label="GlassBox">'
           f'<title>GlassBox</title><g fill="{colour}">{paths}{mark}</g></svg>')
    return svg, total_w


# The final logotype: the open box ("wire") in place of the "o".
FINAL = dict(H=575, t=92, core=0, wire=True, lgap=60, rgap=30)


if __name__ == "__main__":
    out = os.path.join(HERE, "..", "logotype")
    os.makedirs(out, exist_ok=True)
    for colour, suffix in (("#1C1D1F", "charcoal"), ("#FFFFFF", "white")):
        svg, _ = build(FINAL, colour)
        with open(os.path.join(out, f"glassbox-logotype-{suffix}.svg"), "w") as f:
            f.write(svg)
    print("wrote", out)
