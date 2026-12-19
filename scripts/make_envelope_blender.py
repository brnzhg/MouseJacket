"""Build reference/lift_envelope.stl: one watertight outer skin of the Lift (all parts),
via a 0.4 mm voxel remesh. Run headless:

    blender -b --python scripts/make_envelope_blender.py
"""

import glob
import os

import bpy

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REF = os.path.join(ROOT, "reference")

bpy.ops.wm.read_factory_settings(use_empty=True)
for f in sorted(glob.glob(os.path.join(REF, "lift_*.stl"))):
    if os.path.basename(f) in ("lift_all.stl", "lift_envelope.stl"):
        continue
    bpy.ops.wm.stl_import(filepath=f)
objs = [o for o in bpy.data.objects if o.type == "MESH"]
for o in objs:
    o.select_set(True)
bpy.context.view_layer.objects.active = objs[0]
bpy.ops.object.join()
env = bpy.context.active_object
# remesh in metres-sized units for a stable voxel grid
env.scale = (0.001,) * 3
bpy.ops.object.transform_apply(scale=True)
m = env.modifiers.new("rm", "REMESH")
m.mode = "VOXEL"
m.voxel_size = 0.0004
bpy.ops.object.modifier_apply(modifier="rm")
d = env.modifiers.new("dec", "DECIMATE")
d.ratio = min(1.0, 120000 / len(env.data.polygons))
bpy.ops.object.modifier_apply(modifier="dec")
env.scale = (1000,) * 3
bpy.ops.object.transform_apply(scale=True)
bpy.ops.wm.stl_export(filepath=os.path.join(REF, "lift_envelope.stl"), export_selected_objects=True)
