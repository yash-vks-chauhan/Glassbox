"""Aperture marks for GlassBox: geometry helpers (shapely) and SVG output.

Mark units: the cube silhouette is a pointy-top regular hexagon of circumradius 1 centred on the
origin, screen y down. Isometric projection of a cube with corners at +/-1 (s = 0.5):
    P(x, y, z) = ((x - y) * cos30 * s, ((x + y) * 0.5 - z) * s)
The near corner (1, 1, 1) and the far corner (-1, -1, -1) both land on the centre. The three
front edges (the "Y") run from the centre to the upper-left, upper-right and bottom vertices.
"""

from __future__ import annotations

import math

from shapely import affinity
from shapely.geometry import LineString, MultiPolygon, Point, Polygon, box
from shapely.ops import unary_union

C30 = math.cos(math.radians(30))
S30 = 0.5

INK = {"charcoal": "#1C1D1F", "white": "#FFFFFF", "ink": "#0E0F10", "graphite": "#3A3B3E",
       "steel": "#8A8C90", "mist": "#E7E7E5", "paper": "#F5F5F4"}


def P(x, y, z, s=0.5):
    return ((x - y) * C30 * s, ((x + y) * 0.5 - z) * s)


def polar(r, deg):
    """Screen point at radius r, angle in degrees measured like math (counter-clockwise, 0 = right)."""
    a = math.radians(deg)
    return (r * math.cos(a), -r * math.sin(a))


# outer hexagon vertices (pointy top), clockwise on screen starting at the top
HEX_ANG = [90, 30, -30, -90, -150, 150]
FRONT_ANG = [150, 30, -90]  # the front Y: upper-left, upper-right, bottom
BACK_ANG = [90, -30, -150]  # the hidden Y: top, lower-right, lower-left


def hexagon(r=1.0, rot=0.0):
    return Polygon([polar(r, a + rot) for a in HEX_ANG])


def tri(r=1.0, down=True, rot=0.0):
    angs = FRONT_ANG if down else BACK_ANG
    return Polygon([polar(r, a + rot) for a in angs])


def circle(r, n=256):
    return Point(0, 0).buffer(r, quad_segs=n // 4)


def seg(p, q, w, cap="flat"):
    cs = {"flat": "flat", "round": "round", "square": "square"}[cap]
    return LineString([p, q]).buffer(w / 2, cap_style=cs, join_style="mitre")


def arms(angles, r0, r1, w, cap="flat"):
    return unary_union([seg(polar(r0, a), polar(r1, a), w, cap) for a in angles])


def ring(r, w, rot=0.0):
    """Hexagonal ring whose OUTER edge is the hexagon of circumradius r (stroke drawn inside)."""
    inner_r = r - w / C30  # inset by w measured perpendicular to the sides
    return hexagon(r, rot).difference(hexagon(inner_r, rot))


def tri_ring(r, w, down=True):
    inner = r - 2 * w  # inradius of an equilateral triangle is r/2, so an inset of w removes 2w of circumradius
    return tri(r, down).difference(tri(inner, down))


# ------------------------------------------------------------------ svg output
def _ring_d(coords, k, ox, oy):
    pts = list(coords)[:-1]
    return "M" + "L".join(f"{ox + x * k:.2f} {oy + y * k:.2f}" for x, y in pts) + "Z"


def to_path_d(geom, k=1.0, ox=0.0, oy=0.0):
    geoms = geom.geoms if isinstance(geom, MultiPolygon) else [geom]
    out = []
    for g in geoms:
        if g.is_empty:
            continue
        g = g.simplify(1e-6)
        out.append(_ring_d(g.exterior.coords, k, ox, oy))
        for it in g.interiors:
            out.append(_ring_d(it.coords, k, ox, oy))
    return "".join(out)


def svg_doc(layers, size=512, view=2.24, bg=None):
    """layers: list of (geometry, fill). view: width of the square viewBox in mark units."""
    k = 100.0 / view  # 100-unit viewBox
    o = 50.0
    parts = []
    if bg:
        parts.append(f'<rect width="100" height="100" fill="{bg}"/>')
    for geom, fill in layers:
        if geom is None or geom.is_empty:
            continue
        parts.append(f'<path fill="{fill}" fill-rule="evenodd" d="{to_path_d(geom, k, o, o)}"/>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100" width="{size}" height="{size}">'
            + "".join(parts) + "</svg>")
