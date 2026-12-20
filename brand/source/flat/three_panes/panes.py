"""GlassBox "Panes" marks: a box built from translucent planes whose overlaps get darker.

Isometric projection (screen y grows downward), the same as brand/flat/iso.py:
    P(x, y, z) = ((x - y) * cos30, (x + y) * sin30 - z)
A cube with corners at +/-1 projects to a pointy-top hexagon centred on the origin, 2*sqrt3 wide and 4 tall.
Visible faces: top (z=1), left (y=1), right (x=1). The near top corner (1,1,1) projects to the centre.

Overlaps are computed geometrically: the plane is split into regions by which panes cover them, and each
region gets one flat palette colour chosen by how many panes are stacked there (a multiply look with no
transparency in the file, so every colour in the SVG is an exact brand colour).
"""

from __future__ import annotations

import math
from itertools import combinations

from shapely import affinity
from shapely.geometry import MultiPolygon, Polygon
from shapely.geometry.polygon import orient
from shapely.ops import unary_union

C30 = math.cos(math.radians(30))
S30 = 0.5

PAL = {
    "white": "#FFFFFF", "paper": "#F5F5F4", "mist": "#E7E7E5", "steel": "#8A8C90",
    "graphite": "#3A3B3E", "charcoal": "#1C1D1F", "ink": "#0E0F10",
}

# layers -> colour. Light = charcoal ink on white (overlaps darken, like stacked tinted glass);
# dark = white ink on charcoal (overlaps brighten: more glass, more light).
TONES = {
    "light": {1: PAL["steel"], 2: PAL["graphite"], 3: PAL["charcoal"], 4: PAL["ink"]},
    "dark": {1: PAL["steel"], 2: PAL["mist"], 3: PAL["white"], 4: PAL["white"]},
    "light2": {1: PAL["steel"], 2: PAL["charcoal"], 3: PAL["charcoal"], 4: PAL["charcoal"]},
    "dark2": {1: PAL["steel"], 2: PAL["white"], 3: PAL["white"], 4: PAL["white"]},
}


def P(x, y, z):
    return ((x - y) * C30, (x + y) * S30 - z)


def poly(vs3):
    return Polygon([P(*v) for v in vs3])


# hexagon vertices (2D)
TOPV, URV, LRV, BOTV, LLV, ULV, O = (0, -2), (2 * C30, -1), (2 * C30, 1), (0, 2), (-2 * C30, 1), (-2 * C30, -1), (0, 0)
HEX = Polygon([TOPV, URV, LRV, BOTV, LLV, ULV])

# the cube's six faces as 3D quads
FACE3 = {
    "top": [(-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1)],
    "left": [(-1, 1, 1), (1, 1, 1), (1, 1, -1), (-1, 1, -1)],     # y = +1, lower left
    "right": [(1, -1, 1), (1, 1, 1), (1, 1, -1), (1, -1, -1)],    # x = +1, lower right
    "bottom": [(-1, -1, -1), (1, -1, -1), (1, 1, -1), (-1, 1, -1)],
    "back_l": [(-1, -1, 1), (-1, 1, 1), (-1, 1, -1), (-1, -1, -1)],  # x = -1, seen through the glass
    "back_r": [(-1, -1, 1), (1, -1, 1), (1, -1, -1), (-1, -1, -1)],  # y = -1
}


def face(name, scale=1.0, shift=(0, 0, 0)):
    return poly([(x * scale + shift[0], y * scale + shift[1], z * scale + shift[2]) for (x, y, z) in FACE3[name]])


def iso_dir(x, y, z):
    """2D screen direction of a 3D vector."""
    return P(x, y, z)


def move(g, dx, dy):
    return affinity.translate(g, dx, dy)


def round_corners(g, r, quad_segs=24):
    """Round the convex corners of a polygon by radius r (concave corners stay sharp)."""
    if r <= 0:
        return g
    return g.buffer(-r, join_style="round", quad_segs=quad_segs).buffer(r, join_style="round", quad_segs=quad_segs)


def arrange(panes, weights=None, eps=1e-7):
    """Split the plane by pane coverage. Returns {layers: geometry}."""
    n = len(panes)
    weights = weights or [1] * n
    out = {}
    for k in range(1, n + 1):
        for idx in combinations(range(n), k):
            g = panes[idx[0]]
            for i in idx[1:]:
                g = g.intersection(panes[i])
                if g.is_empty:
                    break
            if g.is_empty or g.area < eps:
                continue
            others = [panes[i] for i in range(n) if i not in idx]
            if others:
                g = g.difference(unary_union(others))
            if g.is_empty or g.area < eps:
                continue
            layers = sum(weights[i] for i in idx)
            out.setdefault(layers, []).append(g)
    return {k: clean(unary_union(v)) for k, v in out.items()}


def clean(g):
    g = g.buffer(0)
    polys = [p for p in _polys(g) if p.area > 1e-6]
    return MultiPolygon(polys) if len(polys) > 1 else (polys[0] if polys else Polygon())


def _polys(g):
    if g.is_empty:
        return []
    if g.geom_type == "Polygon":
        return [g]
    out = []
    for h in getattr(g, "geoms", []):
        out += _polys(h)
    return out


def clean_ring(coords, tol=1e-7):
    """Drop repeated vertices first, then collinear ones (repeat until stable)."""
    pts = list(coords)
    if len(pts) > 1 and pts[0] == pts[-1]:
        pts = pts[:-1]
    changed = True
    while changed and len(pts) > 3:
        changed = False
        ded = []
        for p in pts:
            if not ded or abs(p[0] - ded[-1][0]) > tol or abs(p[1] - ded[-1][1]) > tol:
                ded.append(p)
        if len(ded) > 1 and abs(ded[0][0] - ded[-1][0]) <= tol and abs(ded[0][1] - ded[-1][1]) <= tol:
            ded.pop()
        if len(ded) != len(pts):
            changed = True
        pts = ded
        m = len(pts)
        for i in range(m):
            a, b, c = pts[i - 1], pts[i], pts[(i + 1) % m]
            cross = (b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0])
            if abs(cross) <= 1e-9:
                pts = pts[:i] + pts[i + 1:]
                changed = True
                break
    return pts


def _ring_d(coords, nd):
    pts = clean_ring(coords)
    def f(v):
        s = f"{v:.{nd}f}".rstrip("0").rstrip(".")
        return "0" if s in ("", "-0") else s
    s = "M" + " ".join(f"{f(x)} {f(y)}" for x, y in pts[:1])
    s += "L" + " ".join(f"{f(x)} {f(y)}" for x, y in pts[1:]) + "Z"
    return s


def path_d(g, nd=3):
    d = []
    for p in _polys(g):
        p = orient(p, 1.0)
        d.append(_ring_d(p.exterior.coords, nd))
        for r in p.interiors:
            d.append(_ring_d(r.coords, nd))
    return "".join(d)


def bounds_of(regions):
    u = unary_union(list(regions.values()))
    return u.bounds


def svg_from_regions(regions, tones, pad=0.09, size=None, center=None, bg=None, nd=3, px=512):
    """regions: {layers: geom}; tones: {layers: colour}. Square viewBox, even padding around the bbox."""
    minx, miny, maxx, maxy = bounds_of(regions)
    cx, cy = center if center else ((minx + maxx) / 2, (miny + maxy) / 2)
    side = size if size else max(maxx - minx, maxy - miny) * (1 + 2 * pad)
    vb = (cx - side / 2, cy - side / 2, side, side)
    body = []
    if bg:
        body.append(f'<rect x="{vb[0]:.4f}" y="{vb[1]:.4f}" width="{side:.4f}" height="{side:.4f}" fill="{bg}"/>')
    for k in sorted(regions):
        col = tones.get(k, tones[max(tones)])
        body.append(f'<path fill="{col}" d="{path_d(regions[k], nd)}"/>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{vb[0]:.4f} {vb[1]:.4f} {vb[2]:.4f} {vb[3]:.4f}" '
            f'width="{px}" height="{px}">' + "".join(body) + "</svg>")
