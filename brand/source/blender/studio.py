"""GlassBox brand studio: a shared, monochrome product-shot setup for Blender 5.0 (bpy as a module).

Every concept script imports this so that concepts are rendered with the same camera, lighting,
materials and output pipeline, and can be compared fairly.

Run a concept with:
    /tmp/claude-0/s/554723179648/scratchpad/blender-venv/bin/python my_concept.py

Pipeline
--------
1. reset()                       empty scene, Cycles CPU, OpenImageDenoise, AgX
2. build your object(s) at the origin (the helpers below make beveled boxes, glass shells,
   frames and slabs, all with clean normals)
3. iso_camera(...)               true isometric orthographic camera (or perspective, see args)
4. light_rig(mode)               "light" = bright-field rig for white backgrounds (dark flags give
                                 glass edges definition); "dark" = dark-field rig for charcoal
5. shadow_catcher(z)             optional soft contact shadow, kept as alpha
6. render(path, size, samples)   renders an RGBA PNG with transparent film + transparent glass
7. composite(rgba, bg, out)      flattens onto an exact background colour (WHITE, PAPER, CHARCOAL...)
8. small_sizes(rgba, bg, out)    a strip at 256/128/64/32/16 px to check the mark still reads small

Palette (monochrome only: white, greys, charcoal, black)
"""

from __future__ import annotations

import math
import os

import bpy  # must come first: bpy-as-a-module registers bmesh and mathutils on import

import bmesh  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

# ---------------------------------------------------------------- palette (sRGB hex)
WHITE = "#FFFFFF"
PAPER = "#F5F5F4"      # off-white UI background
MIST = "#E7E7E5"       # light grey
STEEL = "#8A8C90"      # mid grey
GRAPHITE = "#3A3B3E"   # dark grey
CHARCOAL = "#1C1D1F"   # charcoal (primary dark)
INK = "#0E0F10"        # near black


def srgb_to_linear(c: float) -> float:
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def hex_rgb(h: str) -> tuple[float, float, float]:
    h = h.lstrip("#")
    return tuple(int(h[i : i + 2], 16) / 255 for i in (0, 2, 4))  # type: ignore[return-value]


def hex_linear(h: str, alpha: float = 1.0) -> tuple[float, float, float, float]:
    r, g, b = hex_rgb(h)
    return (srgb_to_linear(r), srgb_to_linear(g), srgb_to_linear(b), alpha)


# ---------------------------------------------------------------- scene
def reset(samples: int = 128, view: str = "Khronos PBR Neutral", look: str | None = None, exposure: float = 0.0):
    """Empty scene, Cycles on CPU with denoising, sensible bounce limits for glass.

    view: "Khronos PBR Neutral" (default) keeps charcoal reading as charcoal and only compresses
    highlights; "Standard" is the most literal; "AgX" lifts darks to grey (avoid for a charcoal core)."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    cy = sc.cycles
    cy.device = "CPU"
    cy.samples = samples
    cy.use_adaptive_sampling = True
    cy.adaptive_threshold = 0.01
    cy.use_denoising = True
    try:
        cy.denoiser = "OPENIMAGEDENOISE"
    except Exception:
        pass
    cy.max_bounces = 24
    cy.diffuse_bounces = 4
    cy.glossy_bounces = 12
    cy.transmission_bounces = 24
    cy.transparent_max_bounces = 24
    cy.caustics_reflective = True
    cy.caustics_refractive = True
    cy.blur_glossy = 0.5
    sc.render.film_transparent = True
    cy.film_transparent_glass = True
    cy.film_transparent_roughness = 0.08
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGBA"
    sc.render.image_settings.color_depth = "16"
    sc.view_settings.view_transform = view
    if look:
        try:
            sc.view_settings.look = look
        except Exception as exc:  # look names vary between versions
            print("look not set:", exc)
    sc.view_settings.exposure = exposure
    world = bpy.data.worlds.new("World")
    sc.world = world
    world_color(PAPER, 0.6)
    return sc


def world_color(hex_color: str, strength: float):
    """A uniform environment. It is invisible to the camera (transparent film) but lights the scene
    and is what glass reflects and refracts."""
    world = bpy.context.scene.world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value = hex_linear(hex_color)
    bg.inputs["Strength"].default_value = strength
    out = nt.nodes.new("ShaderNodeOutputWorld")
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])


def link(obj):
    bpy.context.scene.collection.objects.link(obj)
    return obj


# ---------------------------------------------------------------- materials
def _principled(name: str):
    mat = bpy.data.materials.new(name)
    try:
        mat.use_nodes = True  # deprecated in 5.x but harmless; nodes are always on
    except Exception:
        pass
    nodes = mat.node_tree.nodes
    p = nodes.get("Principled BSDF")
    return mat, p


def mat_glass(name="Glass", roughness=0.0, ior=1.47, tint=WHITE, clean_shadows=True):
    """Clear, neutral glass. clean_shadows mixes in a transparent shader for shadow rays, so the glass
    casts a light, clean shadow instead of noisy caustics (standard product-render trick)."""
    mat, p = _principled(name)
    p.inputs["Base Color"].default_value = hex_linear(tint)
    p.inputs["Roughness"].default_value = roughness
    p.inputs["IOR"].default_value = ior
    p.inputs["Transmission Weight"].default_value = 1.0
    p.inputs["Specular IOR Level"].default_value = 0.5
    if clean_shadows:
        nt = mat.node_tree
        out = nt.nodes.get("Material Output")
        lp = nt.nodes.new("ShaderNodeLightPath")
        tr = nt.nodes.new("ShaderNodeBsdfTransparent")
        mix = nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(lp.outputs["Is Shadow Ray"], mix.inputs["Fac"])
        nt.links.new(p.outputs["BSDF"], mix.inputs[1])
        nt.links.new(tr.outputs["BSDF"], mix.inputs[2])
        nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    return mat


def mat_solid(name="Charcoal", color=CHARCOAL, roughness=0.45, metallic=0.0, coat=0.0, coat_roughness=0.05):
    """Matte-to-satin solid (charcoal core, frames, slabs). Use coat for a lacquered look."""
    mat, p = _principled(name)
    p.inputs["Base Color"].default_value = hex_linear(color)
    p.inputs["Roughness"].default_value = roughness
    p.inputs["Metallic"].default_value = metallic
    p.inputs["Coat Weight"].default_value = coat
    p.inputs["Coat Roughness"].default_value = coat_roughness
    return mat


def mat_emit(name="Emit", color=WHITE, strength=2.0):
    mat, p = _principled(name)
    p.inputs["Base Color"].default_value = hex_linear(color)
    p.inputs["Emission Color"].default_value = hex_linear(color)
    p.inputs["Emission Strength"].default_value = strength
    return mat


def assign(obj, mat):
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    return obj


# ---------------------------------------------------------------- geometry
def _finish_mesh(obj, smooth=True, weighted_normals=True):
    if smooth:
        for poly in obj.data.polygons:
            poly.use_smooth = True
    if weighted_normals:
        wn = obj.modifiers.new("WeightedNormal", "WEIGHTED_NORMAL")
        wn.keep_sharp = True
        wn.mode = "FACE_AREA"
        wn.weight = 50
    return obj


def beveled_box(name="Box", size=(2.0, 2.0, 2.0), bevel=0.06, segments=6, location=(0, 0, 0), flip=False):
    """A box with real rounded edges (bmesh bevel) and flat faces that shade flat (weighted normals).
    flip=True reverses normals (used for the inner wall of a glass shell)."""
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)
    if bevel > 0:
        bmesh.ops.bevel(bm, geom=list(bm.edges) + list(bm.verts), offset=bevel, offset_type="OFFSET",
                        segments=segments, profile=0.5, affect="EDGES", clamp_overlap=True)
    if flip:
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    obj = link(bpy.data.objects.new(name, me))
    obj.location = location
    return _finish_mesh(obj)


def glass_shell(name="GlassShell", size=2.0, wall=0.06, bevel=0.08, segments=8, material=None):
    """A hollow glass cube: outer beveled box plus an inner box with inward normals, joined into
    one closed shell so light refracts through two surfaces, like a real glass case."""
    outer = beveled_box(name + "_outer", (size, size, size), bevel, segments)
    inner_size = size - 2 * wall
    inner = beveled_box(name + "_inner", (inner_size,) * 3, max(bevel - wall, 0.01), segments, flip=True)
    for o in (outer, inner):
        for m in list(o.modifiers):
            o.modifiers.remove(m)
    bpy.ops.object.select_all(action="DESELECT")
    outer.select_set(True)
    inner.select_set(True)
    bpy.context.view_layer.objects.active = outer
    bpy.ops.object.join()
    outer.name = name
    _finish_mesh(outer)
    if material:
        assign(outer, material)
    return outer


def edge_frame(name="Frame", size=2.0, bar=0.07, bevel=0.012, material=None):
    """The 12 edges of a cube as square bars with mitred corners (a vitrine / display-case frame)."""
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=size)
    bm.to_mesh(me)
    bm.free()
    obj = link(bpy.data.objects.new(name, me))
    wf = obj.modifiers.new("Wire", "WIREFRAME")
    wf.thickness = bar
    wf.use_even_offset = True
    wf.use_relative_offset = False
    wf.use_replace = True
    wf.offset = -1.0  # keep the bars inside the cube's silhouette
    bv = obj.modifiers.new("Bevel", "BEVEL")
    bv.width = bevel
    bv.segments = 3
    bv.limit_method = "ANGLE"
    bv.harden_normals = False
    for poly in obj.data.polygons:
        poly.use_smooth = True
    wn = obj.modifiers.new("WeightedNormal", "WEIGHTED_NORMAL")
    wn.keep_sharp = True
    if material:
        assign(obj, material)
    return obj


def slab(name="Slab", size=(1.6, 1.6, 0.1), z=0.0, bevel=0.02, material=None):
    obj = beveled_box(name, size, bevel, 4, location=(0, 0, z))
    if material:
        assign(obj, material)
    return obj


# ---------------------------------------------------------------- camera
ISO_TILT = math.degrees(math.atan(math.sqrt(2)))  # 54.7356: true isometric


def iso_camera(ortho_scale=4.6, tilt=ISO_TILT, spin=45.0, target=(0, 0, 0), distance=30.0,
               perspective_lens: float | None = None, shift=(0.0, 0.0)):
    """Orthographic isometric camera by default (a cube reads as a regular hexagon).
    tilt is the camera's X rotation (90 = level, ISO_TILT = isometric); spin rotates around Z.
    perspective_lens (mm) switches to a long-lens perspective product shot instead."""
    cam_data = bpy.data.cameras.new("Camera")
    if perspective_lens:
        cam_data.type = "PERSP"
        cam_data.lens = perspective_lens
    else:
        cam_data.type = "ORTHO"
        cam_data.ortho_scale = ortho_scale
    cam_data.shift_x, cam_data.shift_y = shift
    cam_data.clip_end = 1000
    cam = link(bpy.data.objects.new("Camera", cam_data))
    rot = (math.radians(tilt), 0.0, math.radians(spin))
    cam.rotation_euler = rot
    direction = Matrix.Rotation(rot[2], 3, "Z") @ Matrix.Rotation(rot[0], 3, "X") @ Vector((0, 0, 1))
    cam.location = Vector(target) + direction * distance
    bpy.context.scene.camera = cam
    return cam


# ---------------------------------------------------------------- lights
def area_light(name, location, look_at=(0, 0, 0), energy=500.0, size=2.0, size_y=None, color=WHITE,
               visible_glossy=True):
    data = bpy.data.lights.new(name, "AREA")
    data.energy = energy
    data.color = hex_rgb(color)
    if size_y is None:
        data.shape = "SQUARE"
        data.size = size
    else:
        data.shape = "RECTANGLE"
        data.size = size
        data.size_y = size_y
    obj = link(bpy.data.objects.new(name, data))
    obj.location = location
    d = Vector(look_at) - Vector(location)
    obj.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    obj.visible_glossy = visible_glossy
    return obj


def flag(name, location, look_at=(0, 0, 0), size=(6.0, 6.0), color=INK):
    """A card that the camera cannot see but glass reflects/refracts: gives clear glass dark, crisp
    edge lines on white backgrounds (classic bright-field product lighting). Use color=WHITE for a
    bounce card on dark setups."""
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=0.5)
    bmesh.ops.scale(bm, vec=Vector((size[0], size[1], 1)), verts=bm.verts)
    bm.to_mesh(me)
    bm.free()
    obj = link(bpy.data.objects.new(name, me))
    obj.location = location
    d = Vector(look_at) - Vector(location)
    obj.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
    assign(obj, mat_solid(name + "_mat", color=color, roughness=1.0))
    obj.visible_camera = False
    obj.visible_shadow = False
    return obj


def light_rig(mode="light", scale=1.0):
    """Two tested starting points. Tune energies/positions per concept; keep everything neutral white.

    light: bright environment, soft key from upper left, strip rims, two dark flags left/right so
           glass edges read as fine dark lines on a white page.
    dark:  dim environment, strong strip rims, white bounce cards so glass edges glow on charcoal.
    """
    s = scale
    if mode == "light":
        world_color(PAPER, 0.85)
        area_light("Key", (-4 * s, -6 * s, 8 * s), energy=900 * s * s, size=5 * s)
        area_light("StripL", (-7 * s, 2 * s, 3 * s), energy=350 * s * s, size=0.6 * s, size_y=8 * s)
        area_light("StripR", (5 * s, 6 * s, 4 * s), energy=350 * s * s, size=0.6 * s, size_y=8 * s)
        flag("FlagL", (-9 * s, -3 * s, 1 * s), size=(10 * s, 10 * s))
        flag("FlagR", (3 * s, -9 * s, 1 * s), size=(10 * s, 10 * s))
    else:
        world_color(CHARCOAL, 0.25)
        area_light("Key", (-4 * s, -6 * s, 8 * s), energy=700 * s * s, size=4 * s)
        area_light("StripL", (-7 * s, 2 * s, 3 * s), energy=600 * s * s, size=0.5 * s, size_y=9 * s)
        area_light("StripR", (5 * s, 6 * s, 4 * s), energy=600 * s * s, size=0.5 * s, size_y=9 * s)
        area_light("Top", (0, 0, 10 * s), energy=300 * s * s, size=1.0 * s, size_y=10 * s)
        flag("BounceL", (-9 * s, -3 * s, 1 * s), size=(8 * s, 8 * s), color=WHITE)


def shadow_catcher(z=-1.0, size=40.0):
    """Floor that only records shadows (as alpha), so the shot composites onto any background."""
    me = bpy.data.meshes.new("Floor")
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=size / 2)
    bm.to_mesh(me)
    bm.free()
    obj = link(bpy.data.objects.new("Floor", me))
    obj.location = (0, 0, z)
    obj.is_shadow_catcher = True
    assign(obj, mat_solid("FloorMat", color=WHITE, roughness=1.0))
    return obj


# ---------------------------------------------------------------- output
def render(path: str, size: int = 1024, samples: int | None = None):
    sc = bpy.context.scene
    sc.render.resolution_x = size
    sc.render.resolution_y = size
    sc.render.resolution_percentage = 100
    if samples:
        sc.cycles.samples = samples
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    return path


def composite(rgba_path: str, bg_hex: str, out_path: str):
    """Flatten an RGBA render onto an exact background colour (sRGB, straight alpha)."""
    from PIL import Image

    fg = Image.open(rgba_path).convert("RGBA")
    bg = Image.new("RGBA", fg.size, hex_rgb_255(bg_hex) + (255,))
    Image.alpha_composite(bg, fg).convert("RGB").save(out_path)
    return out_path


def hex_rgb_255(h: str) -> tuple[int, int, int]:
    h = h.lstrip("#")
    return tuple(int(h[i : i + 2], 16) for i in (0, 2, 4))  # type: ignore[return-value]


def trim_to_content(rgba_path: str, out_path: str, pad_ratio=0.08, alpha_threshold=8):
    """Crop transparent margins (keeps a square canvas with even padding)."""
    from PIL import Image

    im = Image.open(rgba_path).convert("RGBA")
    a = im.split()[-1].point(lambda v: 255 if v > alpha_threshold else 0)
    box = a.getbbox()
    if not box:
        im.save(out_path)
        return out_path
    w, h = box[2] - box[0], box[3] - box[1]
    side = int(max(w, h) * (1 + 2 * pad_ratio))
    cx, cy = (box[0] + box[2]) // 2, (box[1] + box[3]) // 2
    canvas = Image.new("RGBA", (side, side), (0, 0, 0, 0))
    canvas.paste(im.crop((cx - side // 2, cy - side // 2, cx - side // 2 + side, cy - side // 2 + side)), (0, 0))
    canvas.save(out_path)
    return out_path


def small_sizes(rgba_path: str, bg_hex: str, out_path: str, sizes=(256, 128, 64, 32, 16)):
    """A strip of the mark at icon sizes (downsampled with high quality) on a background,
    each also shown magnified 4x for 32 and 16 so you can judge legibility honestly."""
    from PIL import Image

    im = Image.open(rgba_path).convert("RGBA")
    tiles = []
    for s in sizes:
        t = im.resize((s, s), Image.LANCZOS)
        tiles.append(t)
    for s in (32, 16):
        t = im.resize((s, s), Image.LANCZOS).resize((s * 4, s * 4), Image.NEAREST)
        tiles.append(t)
    pad = 24
    W = sum(t.width for t in tiles) + pad * (len(tiles) + 1)
    H = max(t.height for t in tiles) + pad * 2
    canvas = Image.new("RGBA", (W, H), hex_rgb_255(bg_hex) + (255,))
    x = pad
    for t in tiles:
        canvas.alpha_composite(t, (x, pad + (H - 2 * pad - t.height) // 2))
        x += t.width + pad
    canvas.convert("RGB").save(out_path)
    return out_path
