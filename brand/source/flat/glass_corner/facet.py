"""The chosen construction: a solid box whose near corner is a facet of clear glass.

Geometry (mark units, hexagon circumradius R = 1, centre at the origin, screen y down):
- body: the pointy-top hexagon, minus the facet, minus the three front edges cut through it
- facet: the downward triangle whose vertices sit on the three front edges at distance r from the
  near corner (r = 0.5: the facet passes through the midpoints of the three front edges)
- inside the facet the same three edges continue as lines to the near corner (the centre)
So each front edge runs unbroken from an outer corner to the near corner: a cut through the solid,
then a line across the glass. To make that change of polarity clean, each facet corner is squared off
across the edge at exactly the cut width, so the white cut and the dark line meet end to end.
"""

from __future__ import annotations

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ap import C30, FRONT_ANG, hexagon, polar, to_path_d, tri
from shapely.geometry import LineString, Polygon
from shapely.ops import unary_union

TAN30 = math.tan(math.radians(30))


def _unit(a):
    return (math.cos(math.radians(a)), -math.sin(math.radians(a)))


def bar(a, s0, s1, w):
    """Rectangle along the arm at angle a, from distance s0 to s1, width w (flat ends)."""
    ux, uy = _unit(a)
    nx, ny = -uy, ux
    h = w / 2
    return Polygon([(ux * s0 + nx * h, uy * s0 + ny * h), (ux * s1 + nx * h, uy * s1 + ny * h),
                    (ux * s1 - nx * h, uy * s1 - ny * h), (ux * s0 - nx * h, uy * s0 - ny * h)])


def facet_region(r, g):
    """Downward triangle (circumradius r) with each corner squared off across its edge at width g."""
    t = tri(r)
    s_t = r - (g / 2) / TAN30  # distance from the centre where the corner is exactly g wide
    keep = t
    for a in FRONT_ANG:
        ux, uy = _unit(a)
        nx, ny = -uy, ux
        # half-plane {p : p . u <= s_t}
        big = 5.0
        hp = Polygon([(ux * s_t + nx * big, uy * s_t + ny * big), (ux * s_t - nx * big, uy * s_t - ny * big),
                      (ux * (s_t - big) - nx * big, uy * (s_t - big) - ny * big),
                      (ux * (s_t - big) + nx * big, uy * (s_t - big) + ny * big)])
        keep = keep.intersection(hp)
    return keep, s_t


def facet_mark(r=0.50, g=0.06, w=None, R=1.0):
    """Return (ink geometry, facet region). g: width of the cuts in the solid; w: width of the lines in the glass."""
    w = g if w is None else w
    win, s_t = facet_region(r, g)
    cuts = unary_union([bar(a, s_t - 1e-9, 1.3, g) for a in FRONT_ANG])
    body = hexagon(R).difference(win).difference(cuts)
    # lines inside the glass: from the centre to the squared-off corner; a little past the centre so they fuse
    lines = unary_union([bar(a, -w * 0.3, s_t, w) for a in FRONT_ANG]).intersection(win)
    return unary_union([body, lines]), win


def svg_file(geom, fill, view_units=2.24, title="GlassBox", decimals=2):
    """Square viewBox 0 0 100 100; the hexagon (height 2 units) is centred, 2/view_units of the box tall."""
    k = 100.0 / view_units
    d = to_path_d(geom, k, 50.0, 50.0)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100" role="img" aria-label="{title}">'
            f'<title>{title}</title><path fill="{fill}" fill-rule="evenodd" d="{d}"/></svg>\n')
