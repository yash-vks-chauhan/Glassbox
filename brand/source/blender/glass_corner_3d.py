"""GlassBox "Glass Corner" mark in 3D (Blender 5.0, bpy as a module). Based on the direction's
3D study; the facet now sits at R_FACET of each front edge, matching the final flat mark (0.56).

Body: a 2-unit charcoal cube with its near corner cut off by the plane through the midpoints of the
three front edges. Glass: that corner (a tetrahedron, the corner-cube prism) in clear glass, seated on
a polished cut face. Camera: true isometric, the glass corner nearest the lens.

usage: render3d.py <light|dark> <out_dir> [size] [samples] [iso|hero]
"""

from __future__ import annotations

import math
import os
import sys

sys.path.insert(0, os.environ.get("GLASSBOX_STUDIO", os.path.dirname(os.path.abspath(__file__))))
import studio as S  # noqa: E402  (imports bpy first)

import bmesh  # noqa: E402
import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402

CORNER = Vector((1.0, -1.0, 1.0))          # nearest the default iso camera (spin 45)
R_FACET = float(os.environ.get("R_FACET", "0.56"))  # facet corners at this fraction of each front edge
NORMAL = Vector((1.0, -1.0, 1.0)).normalized()


def body(bevel=0.03):
    me = bpy.data.meshes.new("Body")
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=2.0)
    geom = list(bm.verts) + list(bm.edges) + list(bm.faces)
    res = bmesh.ops.bisect_plane(bm, geom=geom, plane_co=CORNER * (1.0 - 2.0 * R_FACET / 3.0), plane_no=NORMAL,
                                 clear_outer=True)
    cut_edges = [e for e in res["geom_cut"] if isinstance(e, bmesh.types.BMEdge)]
    bmesh.ops.holes_fill(bm, edges=cut_edges)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, offset_type="OFFSET", segments=4, profile=0.5,
                    affect="EDGES", clamp_overlap=True)
    # material 1 on the polished cut face (normal along the diagonal)
    for f in bm.faces:
        f.material_index = 1 if f.normal.dot(NORMAL) > 0.99 else 0
    bm.to_mesh(me)
    bm.free()
    obj = S.link(bpy.data.objects.new("Body", me))
    S._finish_mesh(obj)
    obj.data.materials.append(S.mat_solid("Charcoal", color=S.CHARCOAL, roughness=0.42, coat=0.15))
    iface = os.environ.get("IFACE", "mirror")
    if iface == "mirror":
        obj.data.materials.append(S.mat_solid("Polish", color=S.WHITE, roughness=0.03, metallic=1.0))
    elif iface == "darkmirror":
        obj.data.materials.append(S.mat_solid("DarkPolish", color=S.STEEL, roughness=0.06, metallic=1.0))
    elif iface == "midmirror":
        obj.data.materials.append(S.mat_solid("MidPolish", color="#C4C6C9", roughness=0.07, metallic=1.0))
    elif iface == "satin":
        obj.data.materials.append(S.mat_solid("Satin", color=S.WHITE, roughness=0.3))
    else:
        obj.data.materials.append(S.mat_emit("Glow", color=S.WHITE, strength=float(os.environ.get("GLOW", "1.5"))))
    if os.environ.get("NOTCH", "0") == "1":
        notch(obj)
    return obj


def notch(obj, s=0.07):
    """Square rebates along the three front edges, from the facet out to the outer corners: the cuts."""
    c = CORNER
    e = 2.0 * R_FACET
    edges = [((c.x - e, c.y, c.z), (c.x - 2.1, c.y, c.z)),
             ((c.x, c.y + e, c.z), (c.x, c.y + 2.1, c.z)),
             ((c.x, c.y, c.z - e), (c.x, c.y, c.z - 2.1))]
    for i, (p0, p1) in enumerate(edges):
        p0, p1 = Vector(p0), Vector(p1)
        d = p1 - p0
        L = d.length
        me = bpy.data.meshes.new(f"Cut{i}")
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        # long axis along d, square cross-section aligned with the cube faces
        ax = [abs(d.x), abs(d.y), abs(d.z)]
        k = ax.index(max(ax))
        scale = [s, s, s]
        scale[k] = L
        bmesh.ops.scale(bm, vec=Vector(scale), verts=bm.verts)
        bm.to_mesh(me)
        bm.free()
        cut = S.link(bpy.data.objects.new(f"Cut{i}", me))
        cut.location = (p0 + p1) / 2
        cut.hide_render = True
        mod = obj.modifiers.new(f"Notch{i}", "BOOLEAN")
        mod.operation = "DIFFERENCE"
        mod.solver = "EXACT"
        mod.object = cut
    # keep weighted normals last
    wn = obj.modifiers.get("WeightedNormal")
    if wn:
        obj.modifiers.move(obj.modifiers.find("WeightedNormal"), len(obj.modifiers) - 1)


def prism(gap=0.004, bevel=0.018):
    a = CORNER
    e = 2.0 * R_FACET
    pts = [a, Vector((a.x - e, a.y, a.z)), Vector((a.x, a.y + e, a.z)), Vector((a.x, a.y, a.z - e))]
    c = sum(pts, Vector()) / 4
    pts = [c + (p - c) * (1 - gap) for p in pts]
    me = bpy.data.meshes.new("Prism")
    bm = bmesh.new()
    vs = [bm.verts.new(p) for p in pts]
    for f in ((0, 1, 2), (0, 2, 3), (0, 3, 1), (1, 3, 2)):
        bm.faces.new([vs[i] for i in f])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, offset_type="OFFSET", segments=3, profile=0.5,
                    affect="EDGES", clamp_overlap=True)
    bm.to_mesh(me)
    bm.free()
    obj = S.link(bpy.data.objects.new("Prism", me))
    S._finish_mesh(obj)
    S.assign(obj, S.mat_glass("Glass", ior=1.5))
    return obj


def main():
    mode = sys.argv[1]
    out = sys.argv[2]
    size = int(sys.argv[3]) if len(sys.argv) > 3 else 900
    samples = int(sys.argv[4]) if len(sys.argv) > 4 else 128
    shot = sys.argv[5] if len(sys.argv) > 5 else "iso"
    S.reset(samples=samples)
    body()
    prism(bevel=float(os.environ.get("PRISM_BEVEL", "0.018")))
    if shot == "iso":
        S.iso_camera(ortho_scale=4.3)
    else:
        S.iso_camera(tilt=62.0, spin=38.0, perspective_lens=110.0, distance=17.0, target=(0, 0, -0.05))
    S.light_rig(mode)
    # a small light on the camera axis, behind the lens: lights the polished face through the glass
    cam = bpy.context.scene.camera
    d = (cam.location - Vector((0, 0, 0))).normalized()
    S.area_light("Axis", tuple(d * 12 + Vector((0.6, 0.6, 0.4))), energy=float(os.environ.get("AXIS", 160 if mode == "light" else 260)), size=1.2,
                 visible_glossy=True)
    if os.environ.get("SHADOW", "1") == "1":  # SHADOW=0 for a floating object (app tiles)
        S.shadow_catcher(z=-1.0)
    os.makedirs(out, exist_ok=True)
    tag = os.environ.get("TAG", "")
    rgba = os.path.join(out, f"{shot}_{mode}{tag}_rgba.png")
    S.render(rgba, size=size, samples=samples)
    bg = S.WHITE if mode == "light" else S.CHARCOAL
    S.composite(rgba, bg, os.path.join(out, f"{shot}_{mode}{tag}.png"))
    print("done", rgba)


if __name__ == "__main__":
    main()
