"""THREE PANES (Converge): the GlassBox mark.

Construction (isometric unit cube, half-size 1, hexagon 2*sqrt3 wide and 4 tall):
  the three visible faces of the cube are three equal panes of glass. Each pane slides toward the
  near corner by `delta` (in 3D: within its own plane, along the diagonal toward the near corner).
  Where two panes overlap: the box's three near edges (the Y of the logotype). Where all three overlap:
  a regular hexagon of radius `delta` -- the box itself, emerging from the glass.
  Band width = core flat-to-flat width = sqrt3 * delta. delta = 0.37 makes the band the logotype's
  Y stroke (92/575 of the hexagon height).

Drawing order (stacked, not tiled, so no hairline seams): union of panes (1 layer), union of pairwise
overlaps (2 layers), the triple overlap (3 layers).
"""
import math
import os
import sys

from shapely import affinity
from shapely.geometry import Polygon
from shapely.ops import unary_union

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from panes import C30, HEX, PAL, face, path_d, _polys

LOGO_Y = 92 / 575 * 4          # 0.64
DELTA = LOGO_Y / math.sqrt(3)  # 0.3695

# tone ladders (layers 1, 2, 3)
LIGHT = (PAL["mist"], PAL["steel"], PAL["charcoal"])
DARK = (PAL["graphite"], PAL["steel"], PAL["white"])
LIGHT_SM = (PAL["steel"], PAL["charcoal"], PAL["charcoal"])
DARK_SM = (PAL["steel"], PAL["white"], PAL["white"])


def panes(delta=DELTA):
    T = affinity.translate(face("top"), 0, delta)
    return [T, affinity.rotate(T, 120, origin=(0, 0)), affinity.rotate(T, 240, origin=(0, 0))]


def layers(ps):
    a, b, c = ps
    one = unary_union(ps)
    two = unary_union([a.intersection(b), b.intersection(c), a.intersection(c)])
    three = a.intersection(b).intersection(c)
    return one, two, three


def seam_layers(delta=DELTA):
    """Small-size optics: same bands and core, but each pane grows toward the centre instead of sliding,
    so the outline stays the plain hexagon (no pane tips to alias at 16-32 px)."""
    w = math.sqrt(3) * delta / 2
    ps = [face(n).buffer(w, join_style="mitre").intersection(HEX) for n in ("top", "left", "right")]
    return layers(ps)


def svg(layer_geoms, tones, view, nd=3, title="GlassBox"):
    x, y, s = view
    body = []
    for g, col in zip(layer_geoms, tones):
        if g.is_empty:
            continue
        body.append(f'<path fill="{col}" d="{path_d(g, nd)}"/>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{x:g} {y:g} {s:g} {s:g}" role="img" aria-label="{title}">'
            f'<title>{title}</title>' + "".join(body) + "</svg>")


def view_centered(geoms, pad, center=(0.0, 0.0)):
    u = unary_union([g for g in geoms if not g.is_empty])
    minx, miny, maxx, maxy = u.bounds
    cx, cy = center
    half = max(cx - minx, maxx - cx, cy - miny, maxy - cy)
    side = 2 * half * (1 + 2 * pad)
    return (round(cx - side / 2, 4), round(cy - side / 2, 4), round(side, 4))


def view_bbox(geoms, pad):
    u = unary_union([g for g in geoms if not g.is_empty])
    minx, miny, maxx, maxy = u.bounds
    side = max(maxx - minx, maxy - miny) * (1 + 2 * pad)
    cx, cy = (minx + maxx) / 2, (miny + maxy) / 2
    return (round(cx - side / 2, 4), round(cy - side / 2, 4), round(side, 4))


if __name__ == "__main__":
    OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "mk")
    os.makedirs(OUT, exist_ok=True)
    for d in (0.33, DELTA, 0.42):
        L3 = layers(panes(d))
        u = L3[0]
        print(f"delta {d:.4f} bounds {tuple(round(b, 3) for b in u.bounds)} band {math.sqrt(3)*d:.3f}")
        tag = f"{int(round(d*100))}"
        for nm, tones in (("light", LIGHT), ("dark", DARK)):
            with open(os.path.join(OUT, f"d{tag}-{nm}-bbox.svg"), "w") as f:
                f.write(svg(L3, tones, view_bbox(L3, 0.07)))
            with open(os.path.join(OUT, f"d{tag}-{nm}-o.svg"), "w") as f:
                f.write(svg(L3, tones, view_centered(L3, 0.05)))
