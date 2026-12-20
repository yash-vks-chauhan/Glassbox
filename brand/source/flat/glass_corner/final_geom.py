"""Final geometry for the GlassBox "glass corner" mark, written as clean SVG.

Master (48 px and up): mark units, hexagon circumradius R = 1.
    facet: downward triangle through the midpoints of the three front edges (r = R/2),
           each corner squared off across its edge at the cut width
    cuts:  the three front edges cut through the solid, width CUT = 0.065 R
    lines: the same edges drawn across the glass, width CUT, from the near corner to the facet corners
    viewBox 0 0 100 100, hexagon 75 wide x 86.6 tall, centred: at any multiple of 8 px the two
    vertical sides of the hexagon fall on whole pixels.

Small (16 and 24 px): drawn on a 16 px grid, see small.py (bigger facet, heavier cuts).
"""

from __future__ import annotations

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ap import C30, FRONT_ANG, hexagon
from facet import bar, facet_region
from shapely.geometry import MultiPolygon, Polygon
from shapely.geometry.polygon import orient
from shapely.ops import unary_union

R_FACET = 0.5
CUT = 0.065
VIEW_UNITS = 2 * C30 / 0.75  # hexagon width = 75 % of the viewBox

CHARCOAL = "#1C1D1F"
WHITE = "#FFFFFF"


def master_parts(r=R_FACET, g=CUT):
    win, s_t = facet_region(r, g)
    cuts = unary_union([bar(a, s_t - 1e-12, 1.4, g) for a in FRONT_ANG])
    faces = hexagon(1.0).difference(win).difference(cuts)
    faces = [orient(p.simplify(1e-7), 1.0) for p in faces.geoms]
    y = unary_union([bar(a, -g * 0.3, s_t, g) for a in FRONT_ANG]).intersection(win)
    y = orient(y.simplify(1e-7), 1.0)
    return faces, y, win


def _num(v):
    s = f"{v:.2f}".rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


def poly_d(p: Polygon, k, ox, oy):
    def ring(coords):
        pts = list(coords)[:-1]
        return "M" + " ".join(f"{_num(ox + x * k)} {_num(oy + y * k)}" for x, y in pts) + "Z"

    out = ring(p.exterior.coords)
    for it in p.interiors:
        out += ring(it.coords)
    return out


def master_svg(fill, title="GlassBox"):
    faces, y, _ = master_parts()
    k = 100.0 / VIEW_UNITS
    d = "".join(poly_d(p, k, 50, 50) for p in faces + [y])
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100" role="img" aria-label="{title}">'
            f'<title>{title}</title><path fill="{fill}" d="{d}"/></svg>\n')


# Small version, hand-fitted to a 16 px grid (derived in small.py: facet corners at 0.6 of each front
# edge, diagonal cuts 1.5 px, vertical cut 2 px on whole pixels, lines in the glass 1 px). The hexagon
# is (8,0) (15,4) (15,12) (8,16) (1,12) (1,4): its vertical sides sit on whole pixels at 16 and 32 px.
SMALL_POLYS = [
    # top face
    [(8, 0), (14.24, 3.57), (10.69, 5.6), (5.31, 5.6), (1.76, 3.57)],
    # left face
    [(1, 4.86), (1, 12), (7, 15.43), (7, 11.09), (4.57, 6.9)],
    # right face
    [(15, 4.86), (11.43, 6.9), (9, 11.09), (9, 15.43), (15, 12)],
    # the three front edges across the glass facet, meeting at the near corner
    [(7.5, 11.09), (7.5, 8.29), (4.69, 6.69), (5.19, 5.82), (8, 7.42), (10.81, 5.82), (11.31, 6.69),
     (8.5, 8.29), (8.5, 11.09)],
]


def small_parts():
    return [Polygon(p) for p in SMALL_POLYS]


def small_svg(fill, title="GlassBox"):
    d = "".join("M" + " ".join(f"{_num(x)} {_num(y)}" for x, y in p) + "Z" for p in SMALL_POLYS)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 16 16" role="img" aria-label="{title}">'
            f'<title>{title}</title><path fill="{fill}" d="{d}"/></svg>\n')


if __name__ == "__main__":
    out = sys.argv[1]
    files = {
        "mark-light.svg": master_svg(CHARCOAL),
        "mark-dark.svg": master_svg(WHITE),
        "mark-light-sm.svg": small_svg(CHARCOAL),
        "mark-dark-sm.svg": small_svg(WHITE),
    }
    for name, s in files.items():
        with open(os.path.join(out, name), "w") as f:
            f.write(s)
        print(name, len(s), "bytes")
