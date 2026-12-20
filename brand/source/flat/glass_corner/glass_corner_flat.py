"""Final flat files for the GlassBox "glass corner" mark (facet r = 0.56 R, cuts 0.065 R)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import final_geom as G

R_FACET = 0.56
OUT = sys.argv[1]
CHARCOAL, WHITE, FROST, SMOKE = "#1C1D1F", "#FFFFFF", "#D4D5D6", "#4E4F53"

def head(view="0 0 100 100"):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{view}" role="img" aria-label="GlassBox">'
            f'<title>GlassBox</title>')

def master(fill, facet_fill=None):
    faces, y, win = G.master_parts(r=R_FACET)
    k = 100.0 / G.VIEW_UNITS
    out = head()
    if facet_fill:
        glass = win.difference(y)
        geoms = glass.geoms if hasattr(glass, "geoms") else [glass]
        out += f'<path fill="{facet_fill}" d="{"".join(G.poly_d(p, k, 50, 50) for p in geoms)}"/>'
    out += f'<path fill="{fill}" d="{"".join(G.poly_d(p, k, 50, 50) for p in faces + [y])}"/></svg>\n'
    return out

def small(fill, facet_fill=None):
    # 16 px grid; faces only (the lines inside the facet drop out below 32 px)
    out = head("0 0 16 16")
    if facet_fill:
        # facet triangle bounded by the three faces' inner corners
        out += f'<path fill="{facet_fill}" d="M5.31 5.6 10.69 5.6 11.43 6.9 9 11.09 7 11.09 4.57 6.9Z"/>'
    d = "".join("M" + " ".join(f"{x} {y}" for x, y in p) + "Z" for p in G.SMALL_POLYS[:3])
    return out + f'<path fill="{fill}" d="{d}"/></svg>\n'

files = {
    "glassbox-mark.svg": master(CHARCOAL, FROST),          # primary: charcoal box, frost glass corner
    "glassbox-mark-dark.svg": master(WHITE, SMOKE),        # on dark: white box, smoke glass corner
    "glassbox-mark-mono.svg": master(CHARCOAL),            # one colour
    "glassbox-mark-mono-white.svg": master(WHITE),
    "glassbox-mark-sm.svg": small(CHARCOAL, FROST),        # 16 and 24 px
    "glassbox-mark-sm-dark.svg": small(WHITE, SMOKE),
}
for name, s in files.items():
    open(os.path.join(OUT, name), "w").write(s)
    print(name, len(s))
