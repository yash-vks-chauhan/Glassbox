"""Build the GlassBox brand kit files for one mark: icon PNGs, favicon, app icons, 3D image set.

usage: python build_kit.py <three-panes|glass-corner>
Reads flat SVGs from brand/mark/<name>/ and raw 3D renders from brand/source/blender/out/<name>/
(made by blender/three_panes_3d.py and blender/glass_corner_3d.py); writes brand/mark/<name>/png, 3d, app.
"""

import os
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
RENDERS = os.path.join(HERE, "blender", "out")
RASTER = os.path.join(HERE, "raster.js")
NODE_PATH = subprocess.run(["npm", "root", "-g"], capture_output=True, text=True).stdout.strip()

PAPER, WHITE, CHARCOAL = (245, 245, 244), (255, 255, 255), (28, 29, 31)


def raster(svg, out, size):
    subprocess.run(["node", RASTER, svg, out, str(size), str(size), "1", "1"], check=True,
                   env={**os.environ, "NODE_PATH": NODE_PATH})


def rounded_mask(size, radius=0.2237, scale=4):
    S = size * scale
    m = Image.new("L", (S, S), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, S - 1, S - 1), radius=int(S * radius), fill=255)
    return m.resize((size, size), Image.LANCZOS)


def mark_bbox(img, bg, tol=10):
    """Bounding box of everything that differs from the flat background colour."""
    diff = Image.new("L", img.size, 0)
    px, dp = img.load(), diff.load()
    w, h = img.size
    step = 2
    for y in range(0, h, step):
        for x in range(0, w, step):
            p = px[x, y]
            if max(abs(p[0] - bg[0]), abs(p[1] - bg[1]), abs(p[2] - bg[2])) > tol:
                dp[x, y] = 255
    return diff.getbbox()


def tile_from_render(render, bg, out, size=1024, fill=0.70, border=None, rounded=True):
    """App tile: the render's own flat background is the tile colour, so there are no seams."""
    im = Image.open(render).convert("RGBA")
    flat = Image.new("RGBA", im.size, bg + (255,))
    flat.alpha_composite(im)
    flat = flat.convert("RGB")
    x0, y0, x1, y1 = mark_bbox(flat, bg)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    side = max(x1 - x0, y1 - y0) / fill
    crop = Image.new("RGB", (int(side), int(side)), bg)
    crop.paste(flat, (int(side / 2 - cx), int(side / 2 - cy)))
    crop = crop.resize((size, size), Image.LANCZOS)
    if not rounded:  # platform icons (iOS, PWA) are full squares; the OS applies its own mask
        crop.save(out)
        return out
    tile = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    tile.paste(crop, (0, 0), rounded_mask(size))
    if border:
        ring = Image.new("RGBA", (size * 4, size * 4), (0, 0, 0, 0))
        ImageDraw.Draw(ring).rounded_rectangle((2, 2, size * 4 - 3, size * 4 - 3), radius=int(size * 4 * 0.2237),
                                               outline=border + (255,), width=4)
        tile.alpha_composite(ring.resize((size, size), Image.LANCZOS))
    tile.save(out)
    return out


def build(name):
    root = f"{REPO}/mark/{name}"
    png, d3, app = f"{root}/png", f"{root}/3d", f"{root}/app"
    for p in (png, d3, app):
        os.makedirs(p, exist_ok=True)

    # 1. flat mark PNGs (transparent): small optical cut at 16-32 px, master above
    for scheme, suffix in (("", ""), ("-dark", "-dark")):
        for s in (16, 24, 32, 48, 64, 128, 256, 512, 1024):
            src = f"{root}/glassbox-mark-sm{suffix}.svg" if s <= 32 else f"{root}/glassbox-mark{suffix}.svg"
            raster(src, f"{png}/glassbox-mark{suffix}-{s}.png", s)
    ico = Image.open(f"{png}/glassbox-mark-48.png")
    ico.save(f"{root}/favicon.ico", sizes=[(16, 16), (32, 32), (48, 48)],
             append_images=[Image.open(f"{png}/glassbox-mark-16.png"), Image.open(f"{png}/glassbox-mark-32.png")])

    # 2. 3D image set
    if name == "three-panes":
        src = os.path.join(RENDERS, "three-panes")
        paper = Image.open(f"{src}/three-panes-3d-paper.png").convert("RGB")
        # calm the grade's grain in the dark core only (median inside a dark-tone mask)
        lum = paper.convert("L")
        mask = lum.point(lambda v: 255 if v < 90 else 0).filter(ImageFilter.MaxFilter(5))
        paper = Image.composite(paper.filter(ImageFilter.MedianFilter(5)), paper, mask)
        paper.save(f"{d3}/three-panes-3d-paper.png")
        # white background: the panes multiply what is behind them, so lift uniformly by white/paper
        lut = [min(255, round(v * 255 / 245)) for v in range(256)]
        paper.point(lut * 3).save(f"{d3}/three-panes-3d-white.png")
        dark = Image.open(f"{src}/three-panes-3d-dark.png").convert("RGB")
        dark.save(f"{d3}/three-panes-3d-dark.png")
        light_for_tile, dark_for_tile, light_bg, dark_bg = f"{d3}/three-panes-3d-white.png", f"{d3}/three-panes-3d-dark.png", WHITE, dark.getpixel((5, 5))
    else:
        src = os.path.join(RENDERS, "glass-corner")
        rgba = Image.open(f"{src}/iso_light_rgba.png").convert("RGBA")
        for bg, tag in ((PAPER, "paper"), (WHITE, "white")):
            c = Image.new("RGBA", rgba.size, bg + (255,)); c.alpha_composite(rgba)
            c.convert("RGB").save(f"{d3}/glass-corner-3d-{tag}.png")
        rgba.resize((1024, 1024), Image.LANCZOS).save(f"{d3}/glass-corner-3d-rgba-1024.png")
        drgba = Image.open(f"{src}/iso_dark_rgba.png").convert("RGBA")
        drgba.resize((1024, 1024), Image.LANCZOS).save(f"{d3}/glass-corner-3d-dark-rgba-1024.png")
        c = Image.new("RGBA", drgba.size, CHARCOAL + (255,)); c.alpha_composite(drgba)
        c.convert("RGB").save(f"{d3}/glass-corner-3d-dark.png")
        # the floating (shadow-free) render makes a seamless white tile; publish it as well
        float_src = os.path.join(src, "iso_light_noshadow_rgba.png")
        light_for_tile = f"{d3}/glass-corner-3d-white.png"
        if os.path.exists(float_src):
            frgba = Image.open(float_src).convert("RGBA")
            frgba.save(f"{d3}/glass-corner-3d-floating-rgba.png")
            dfloat = os.path.join(src, "iso_dark_noshadow_rgba.png")
            if os.path.exists(dfloat):
                Image.open(dfloat).save(f"{d3}/glass-corner-3d-floating-dark-rgba.png")
            c = Image.new("RGBA", frgba.size, WHITE + (255,)); c.alpha_composite(frgba)
            light_for_tile = f"{app}/.floating-white.png"
            c.convert("RGB").save(light_for_tile)
        dark_for_tile, light_bg, dark_bg = f"{d3}/glass-corner-3d-dark.png", WHITE, CHARCOAL
    for f in os.listdir(d3):  # 1024 px web versions next to the 2048 masters
        if f.endswith(".png") and "-1024" not in f and "floating" not in f:
            Image.open(f"{d3}/{f}").resize((1024, 1024), Image.LANCZOS).save(f"{d3}/{f[:-4]}-1024.png")

    # 3. app icons from the 3D renders
    tile_from_render(dark_for_tile, tuple(dark_bg[:3]), f"{app}/app-icon.png", 1024, fill=0.66)
    tile_from_render(light_for_tile, light_bg, f"{app}/app-icon-light.png", 1024, fill=0.66, border=(226, 226, 224))
    if light_for_tile.endswith("/.floating-white.png"):
        os.remove(light_for_tile)
    tile_from_render(dark_for_tile, tuple(dark_bg[:3]), f"{app}/icon-square-1024.png", 1024, fill=0.62, rounded=False)
    sq = Image.open(f"{app}/icon-square-1024.png")
    for s, fname in ((512, "icon-512.png"), (192, "icon-192.png"), (180, "apple-touch-icon.png")):
        sq.resize((s, s), Image.LANCZOS).save(f"{app}/{fname}")
    print("built", name)


if __name__ == "__main__":
    build(sys.argv[1])
