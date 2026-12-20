"""GlassBox "Three Panes" mark in 3D (Blender 5.0, bpy as a module).

Three square glass plates, the three visible faces of a cube (half-size 1), each slid toward the
cube's near corner by D along both in-plane axes. Seen in true isometric orthographic view they form
the flat mark: one plate, two plates (the Y), three plates (the core). Slid plates would cut through
each other, so each is moved along the camera's line of sight (which an orthographic camera cannot
see): across their overlaps the depth difference between two plates is at most +/-0.64, so a
stagger of 0.9 keeps them apart.

light: smoked glass (volume absorption) on Paper; overlaps darken toward the core.
dark:  glowing glass on Charcoal; overlaps add light, so the core is the brightest point.

usage: python three_panes_3d.py <light|dark|hero> <out_dir> [size] [samples]
"""

import math
import os
import sys

STUDIO = os.environ.get("GLASSBOX_STUDIO", os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, STUDIO)
import studio as S  # noqa: E402  (imports bpy first)
import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402

D = 0.3695          # slide, in cube half-size units (18.5% of the edge)
THICK = 0.05        # plate thickness
BEVEL = 0.012
STAGGER = 0.9       # along the line of sight
V = Vector((1, -1, 1)).normalized()  # towards the iso camera (near corner is (1, -1, 1))


def plate(name, axis, material):
    """A 2 x 2 plate for one visible face, slid toward the near corner, staggered along V."""
    if axis == "top":     # z = 1 face; slide +x, -y
        obj = S.beveled_box(name, (2, 2, THICK), BEVEL, 4)
        obj.location = (D, -D, 1 - THICK / 2)
        k = 1
    elif axis == "x":     # x = 1 face; slide -y, +z
        obj = S.beveled_box(name, (THICK, 2, 2), BEVEL, 4)
        obj.location = (1 - THICK / 2, -D, D)
        k = 0
    else:                 # y = -1 face; slide +x, +z
        obj = S.beveled_box(name, (2, THICK, 2), BEVEL, 4)
        obj.location = (D, -1 + THICK / 2, D)
        k = -1
    obj.location = Vector(obj.location) + V * (STAGGER * k)
    S.assign(obj, material)
    return obj


def smoked_glass(density=16.0, tint="#F2F3F4"):
    mat, p = S._principled("SmokedGlass")
    p.inputs["Base Color"].default_value = S.hex_linear(tint)
    p.inputs["Roughness"].default_value = 0.015
    p.inputs["IOR"].default_value = 1.5
    p.inputs["Transmission Weight"].default_value = 1.0
    nt = mat.node_tree
    out = nt.nodes.get("Material Output")
    vol = nt.nodes.new("ShaderNodeVolumeAbsorption")
    vol.inputs["Color"].default_value = S.hex_linear("#9EA1A6")
    vol.inputs["Density"].default_value = density
    nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])
    return mat


def tinted_glass(tint=0.42):
    """Thin smoked film: multiplies whatever is behind it by `tint` (exact layered overlaps, no
    volume noise), with a faint Fresnel gloss so it still reads as glass."""
    mat = bpy.data.materials.new("TintGlass")
    try:
        mat.use_nodes = True
    except Exception:
        pass
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    tr.inputs["Color"].default_value = (tint, tint, tint, 1)
    gl = nt.nodes.new("ShaderNodeBsdfGlossy")
    gl.inputs["Roughness"].default_value = 0.04
    fr = nt.nodes.new("ShaderNodeFresnel")
    fr.inputs["IOR"].default_value = 1.5
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(fr.outputs[0], mix.inputs["Fac"])
    nt.links.new(tr.outputs[0], mix.inputs[1])
    nt.links.new(gl.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    return mat


def glowing_glass(emit=0.07, transmit=0.97):
    """Additive panel: lets the background through, adds a little light, keeps glossy edges.
    Where panels overlap the light adds up, so two read brighter and three brightest."""
    mat = bpy.data.materials.new("GlowGlass")
    try:
        mat.use_nodes = True
    except Exception:
        pass
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    tr.inputs["Color"].default_value = (transmit, transmit, transmit, 1)
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = S.hex_linear("#FFFFFF")
    em.inputs["Strength"].default_value = emit
    gl = nt.nodes.new("ShaderNodeBsdfGlossy")
    gl.inputs["Roughness"].default_value = 0.03
    fr = nt.nodes.new("ShaderNodeFresnel")
    fr.inputs["IOR"].default_value = 1.5
    add1 = nt.nodes.new("ShaderNodeAddShader")
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(tr.outputs[0], add1.inputs[0])
    nt.links.new(em.outputs[0], add1.inputs[1])
    nt.links.new(fr.outputs[0], mix.inputs["Fac"])
    nt.links.new(add1.outputs[0], mix.inputs[1])
    nt.links.new(gl.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    return mat


def sheet(name, axis, material, rim_material):
    """A zero-thickness emissive sheet (exact additive overlaps) with a slim glass rim."""
    import bmesh
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=1.0)
    bm.to_mesh(me)
    bm.free()
    obj = S.link(bpy.data.objects.new(name, me))
    if axis == "top":
        obj.location = (D, -D, 1.0); k = 1
    elif axis == "x":
        obj.rotation_euler = (0, math.radians(90), 0); obj.location = (1.0, -D, D); k = 0
    else:
        obj.rotation_euler = (math.radians(90), 0, 0); obj.location = (D, -1.0, D); k = -1
    obj.location = Vector(obj.location) + V * (STAGGER * k)
    S.assign(obj, material)
    rim = obj.copy()
    rim.data = obj.data.copy()
    S.link(rim)
    wf = rim.modifiers.new("Rim", "WIREFRAME")
    wf.thickness = 0.022
    wf.use_even_offset = True
    wf.use_replace = True
    S.assign(rim, rim_material)
    return obj


def build(mode):
    sc = S.reset(samples=64, view="Standard")
    sc.cycles.film_transparent_glass = False  # glass shows the (absorbed) world behind it, opaque
    sc.cycles.transparent_max_bounces = 64
    sc.cycles.transmission_bounces = 48
    sc.cycles.max_bounces = 64
    sc.cycles.volume_bounces = 8
    if mode == "light":
        S.world_color(S.PAPER, 1.0)
        sc.render.film_transparent = False
        mat = tinted_glass()
        # edges: dark flags give the plates crisp, fine edge lines; strips add a highlight
        S.flag("FlagL", (-9, 4, 2), size=(9, 9), color=S.GRAPHITE)
        S.flag("FlagR", (6, 8, -3), size=(9, 9), color=S.GRAPHITE)
        S.area_light("Key", (-3, -6, 9), energy=700, size=6)
        S.area_light("Strip", (7, 1, 5), energy=260, size=0.4, size_y=10)
    else:
        S.world_color(S.CHARCOAL, 1.0)
        sc.render.film_transparent = False  # glowing sheets add light to a visible charcoal world
        mat = glowing_glass(emit=0.2 if mode == "hero" else 0.07)
        S.area_light("RimL", (-8, 2, 4), energy=500, size=0.4, size_y=10)
        S.area_light("RimR", (6, 7, 6), energy=500, size=0.4, size_y=10)
        S.area_light("Top", (1, -2, 10), energy=120, size=6)
    rim = S.mat_glass("Rim", roughness=0.02, clean_shadows=False)
    for name, axis in (("PaneTop", "top"), ("PaneX", "x"), ("PaneY", "y")):
        sheet(name, axis, mat, rim)
    if mode == "hero":
        # long lens, a little off the isometric axis, so the staggered plates separate in depth
        cam = S.iso_camera(tilt=57.5, spin=39, distance=80, perspective_lens=360)
        sc.render.resolution_x, sc.render.resolution_y = int(os.environ.get("HERO_W", 2400)), int(os.environ.get("HERO_H", 1350))
    else:
        S.iso_camera(ortho_scale=6.2, distance=40)
    return sc


def grade(rgba_path, mode):
    """Map the measured layer tones to the brand greys with a smooth monotone curve (alpha untouched).
    Samples: core = image centre; Y = on the lower arm; single plate = lower-left face."""
    from PIL import Image
    im = Image.open(rgba_path).convert("RGBA")
    w, h = im.size
    lum = im.convert("L")

    def med(fx, fy):
        r = max(2, w // 120)
        vals = sorted(lum.getpixel((int(fx * w) + dx, int(fy * h) + dy)) for dx in range(-r, r + 1) for dy in range(-r, r + 1))
        return vals[len(vals) // 2]

    l3, l2, l1 = med(0.5, 0.5), med(0.5, 0.63), med(0.385, 0.585)
    if mode == "dark":
        bg, targets = 28, (78, 138, 250)    # charcoal | smoke, steel, white
        pts = [(0, 0), (bg, bg), (l1, targets[0]), (l2, targets[1]), (l3, targets[2]), (255, 255)]
    else:
        bg, targets = 245, (212, 138, 40)    # paper | frost, steel, near-charcoal
        pts = [(0, 0), (l3, targets[2]), (l2, targets[1]), (l1, targets[0]), (bg, bg), (255, 255)]
    pts = sorted(set(pts))
    lut = []
    for v in range(256):
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            if x0 <= v <= x1:
                lut.append(round(y0 + (y1 - y0) * ((v - x0) / max(1, x1 - x0))))
                break
    a = im.split()[3]
    gray = lum.point(lut)  # monochrome brand: grade the luminance, drop any tint
    graded = Image.merge("RGBA", (gray, gray, gray, a))
    graded.save(rgba_path)
    print("grade", mode, "levels", (l1, l2, l3), "->", targets)


def main():
    mode = sys.argv[1]
    out = sys.argv[2]
    size = int(sys.argv[3]) if len(sys.argv) > 3 else 768
    samples = int(sys.argv[4]) if len(sys.argv) > 4 else 64
    os.makedirs(out, exist_ok=True)
    sc = build(mode)
    if mode == "hero":
        sc.cycles.samples = samples
        sc.render.filepath = os.path.join(out, "three-panes-hero.png")
        bpy.ops.render.render(write_still=True)
        return
    rgba = S.render(os.path.join(out, f"three-panes-3d-{mode}-rgba.png"), size=size, samples=samples)
    grade(rgba, mode)
    if mode == "light":
        S.composite(rgba, S.PAPER, os.path.join(out, "three-panes-3d-paper.png"))
        S.composite(rgba, S.WHITE, os.path.join(out, "three-panes-3d-white.png"))
    else:
        S.composite(rgba, S.CHARCOAL, os.path.join(out, "three-panes-3d-dark.png"))


if __name__ == "__main__":
    main()
