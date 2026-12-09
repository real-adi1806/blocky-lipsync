# SPDX-License-Identifier: GPL-3.0-or-later
# This file calls Blender's Python API, so it is licensed GPL-3.0-or-later (see LICENSES/GPL-3.0-or-later.txt).
# The rest of the repository is MIT.
"""Build a blocky face from Blender primitives and key its mouth to a timeline. Runs inside Blender:

    blender -b --factory-startup -P blender_face.py -- --timeline T.json --out-dir FRAMES/ [--size 360]
        [--engine workbench|eevee] [--blend OUT.blend] [--first 0 --last 59] [--no-blink]
    blender -b --factory-startup -P blender_face.py -- --sheet OUT.png [--size 900]

Every mouth shape is its own object made of flat boxes; one of them is visible on each frame. After keying, the script
steps through every frame and checks that exactly the timeline's shape is visible, and prints the count of mismatches.
"""
import argparse
import importlib.util
import json
import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

_spec = importlib.util.spec_from_file_location("bl_shapes", Path(__file__).resolve().parent / "shapes.py")
SH = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(SH)

HEAD_RGB, BODY_RGB, EYE_RGB = (0.30, 0.45, 0.62), (0.20, 0.22, 0.26), (0.03, 0.03, 0.035)
BG_RGB = (0.80, 0.81, 0.82)
MOUTH_Z, EYE_X, EYE_Z = -0.45, 0.40, 0.28
LAYER_DEPTH = 0.015
MOUTH_SCALE = 1.35   # the shape table's size, scaled up so the mouth reads in a small clip
LABELS = {"X": "X rest", "A": "A closed", "B": "B teeth", "C": "C open", "D": "D wide", "E": "E round",
          "F": "F pucker", "G": "G f/v", "H": "H tongue"}
_MATS = {}


def material(name, rgb):
    if name in _MATS:
        return _MATS[name]
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*rgb, 1.0)            # what Workbench shows
    if hasattr(m, "use_nodes") and not m.use_nodes:
        try:
            m.use_nodes = True
        except (AttributeError, TypeError):
            pass
    if m.node_tree:                          # what EEVEE shows
        bsdf = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf:
            bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
            bsdf.inputs["Roughness"].default_value = 0.6
    _MATS[name] = m
    return m


def boxes_object(name, boxes, parent=None, location=(0, 0, 0)):
    """One mesh object made of boxes: [(material, (w, d, h), (x, y, z))], in the object's local space."""
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    mats = []
    for mat, size, centre in boxes:
        if mat not in mats:
            mats.append(mat)
        res = bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.LocRotScale(Vector(centre), None, Vector(size)))
        for f in {f for v in res["verts"] for f in v.link_faces}:
            f.material_index = mats.index(mat)
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(m)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    if parent:
        ob.parent = parent
    ob.location = location
    return ob


def face_box(colour, w, h, x, z, layer):
    """A flat feature box on the head's front face (y = -1). Higher layers stand further out."""
    depth = LAYER_DEPTH * layer
    y0, y1 = -1.0 + 0.005, -1.0 - depth
    return (material(colour, SH.COLOURS[colour]), (w, y0 - y1, h), (x, (y0 + y1) / 2, z))


def build_character(tag, origin=(0, 0, 0), shapes=SH.SHAPES, body=True):
    head = boxes_object(f"{tag}_head", [(material("head", HEAD_RGB), (2, 2, 2), (0, 0, 0))], location=origin)
    bev = head.modifiers.new("bevel", "BEVEL")
    bev.width, bev.segments = 0.06, 2
    if body:
        boxes_object(f"{tag}_body", [(material("body", BODY_RGB), (2.6, 1.4, 1.6), (0, 0.1, -1.95))], parent=head)
    eye = material("eye", EYE_RGB)
    shine = material("teeth", SH.COLOURS["teeth"])
    eye_boxes = []
    for sx in (-1, 1):
        eye_boxes.append((eye, (0.22, 0.04, 0.36), (sx * EYE_X, -1.01, 0)))
        eye_boxes.append((shine, (0.07, 0.02, 0.07), (sx * EYE_X - 0.04, -1.035, 0.08)))
    eyes = boxes_object(f"{tag}_eyes", eye_boxes, parent=head, location=(0, 0, EYE_Z))
    mouths = {}
    for s in shapes:
        g = MOUTH_SCALE
        boxes = [face_box(c, w * g, h * g, x * g, z * g, layer) for c, w, h, x, z, layer in SH.GEOMETRY[s]]
        mouths[s] = boxes_object(f"{tag}_mouth_{s}", boxes, parent=head, location=(0, 0, MOUTH_Z))
    return head, eyes, mouths


def set_engine(scene, which):
    ids = [i.identifier for i in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items]
    want = "BLENDER_WORKBENCH" if which == "workbench" else next(i for i in ids if "EEVEE" in i)
    scene.render.engine = want
    if want == "BLENDER_WORKBENCH":
        sh = scene.display.shading
        sh.light, sh.color_type = "STUDIO", "MATERIAL"
        sh.show_cavity = False
    else:
        scene.eevee.taa_render_samples = 16
        sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
        sun.data.energy = 3.0
        sun.rotation_euler = (math.radians(50), math.radians(10), math.radians(-25))
        scene.collection.objects.link(sun)
    world = bpy.data.worlds.new("bg")
    world.color = BG_RGB
    if world.node_tree:
        bg = next((n for n in world.node_tree.nodes if n.type == "BACKGROUND"), None)
        if bg:
            bg.inputs["Color"].default_value = (*BG_RGB, 1)
    scene.world = world
    scene.view_settings.view_transform = "Standard"


def add_camera(scene, loc, target, lens=70, ortho=None):
    cd = bpy.data.cameras.new("cam")
    if ortho:
        cd.type, cd.ortho_scale = "ORTHO", ortho
    else:
        cd.lens = lens
    cam = bpy.data.objects.new("cam", cd)
    scene.collection.objects.link(cam)
    cam.location = loc
    cam.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam


def key_mouth(mouths, frames):
    keys = 0
    for s, ob in mouths.items():
        prev = None
        for f, shape in enumerate(frames):
            hidden = shape != s
            if hidden != prev:
                ob.hide_render = ob.hide_viewport = hidden
                ob.keyframe_insert("hide_render", frame=f)
                ob.keyframe_insert("hide_viewport", frame=f)
                prev, keys = hidden, keys + 1
    return keys


def key_blinks(eyes, n, fps, every=3.1, first=1.3):
    t = first
    while t * fps < n:
        f = int(t * fps)
        for df, sz in ((-1, 1.0), (0, 0.5), (1, 0.12), (2, 0.12), (3, 0.6), (4, 1.0)):
            eyes.scale = (1, 1, sz)
            eyes.keyframe_insert("scale", frame=max(0, f + df))
        t += every


def verify(scene, mouths, frames):
    """Step through every frame; count frames where the visible mouth is not exactly the timeline's shape."""
    bad = 0
    for f, shape in enumerate(frames):
        scene.frame_set(f)
        shown = [s for s, ob in mouths.items() if not ob.hide_render]
        bad += shown != [shape]
    return bad


def animate(args):
    tl = json.loads(Path(args.timeline).read_text())
    frames, fps = tl["frames"], int(tl["fps"])
    scene = bpy.context.scene
    set_engine(scene, args.engine)
    head, eyes, mouths = build_character("face")
    head.rotation_euler = (0, 0, math.radians(-12))
    add_camera(scene, (0.9, -9.0, 0.3), (0, 0, -0.55))
    keys = key_mouth(mouths, frames)
    if not args.no_blink:
        key_blinks(eyes, len(frames), fps)
    r = scene.render
    r.fps, r.fps_base = fps, 1.0
    r.resolution_x = r.resolution_y = args.size
    r.resolution_percentage = 100
    r.image_settings.file_format = "PNG"
    r.image_settings.color_mode = "RGB"
    scene.frame_start = max(0, args.first)
    scene.frame_end = min(len(frames) - 1, args.last if args.last is not None else len(frames) - 1)
    bad = verify(scene, mouths, frames)
    if args.blend:
        bpy.ops.wm.save_as_mainfile(filepath=str(Path(args.blend).resolve()))
    if args.out_dir:
        r.filepath = str(Path(args.out_dir).resolve() / "f_####")
        bpy.ops.render.render(animation=True)
    print("BLOCKY_FACE " + json.dumps({"frames": len(frames), "rendered": [scene.frame_start, scene.frame_end],
                                       "visibility_keys": keys, "mismatched_frames": bad}))


def sheet(args):
    scene = bpy.context.scene
    set_engine(scene, args.engine)
    cols, dx, dz = 3, 3.2, 3.4
    for i, s in enumerate(SH.SHAPES):
        c, row = i % cols, i // cols
        build_character(f"s{s}", origin=((c - 1) * dx, 0, -row * dz), shapes=(s,), body=False)
        cu = bpy.data.curves.new(f"label{s}", "FONT")
        cu.body, cu.size, cu.align_x = LABELS[s], 0.42, "CENTER"
        t = bpy.data.objects.new(f"label{s}", cu)
        t.location = ((c - 1) * dx, -1.5, -row * dz - 1.6)
        t.rotation_euler = (math.pi / 2, 0, 0)
        t.data.materials.append(material("label", (0.02, 0.02, 0.02)))
        scene.collection.objects.link(t)
    rows = math.ceil(len(SH.SHAPES) / cols)
    mid_z = -(rows - 1) * dz / 2 - 0.35
    add_camera(scene, (0, -20, mid_z), (0, 0, mid_z), ortho=max(cols * dx, rows * dz) + 0.8)
    r = scene.render
    r.resolution_x = r.resolution_y = args.size
    r.filepath = str(Path(args.sheet).resolve())
    bpy.ops.render.render(write_still=True)
    print("BLOCKY_SHEET " + json.dumps({"shapes": len(SH.SHAPES), "out": r.filepath}))


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser(prog="blender_face.py")
    p.add_argument("--timeline")
    p.add_argument("--out-dir")
    p.add_argument("--blend")
    p.add_argument("--sheet")
    p.add_argument("--size", type=int, default=360)
    p.add_argument("--engine", choices=("workbench", "eevee"), default="workbench")
    p.add_argument("--first", type=int, default=0)
    p.add_argument("--last", type=int)
    p.add_argument("--no-blink", action="store_true")
    args = p.parse_args(argv)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    _MATS.clear()
    if args.sheet:
        sheet(args)
    elif args.timeline:
        animate(args)
    else:
        p.error("give --timeline or --sheet")


main()
