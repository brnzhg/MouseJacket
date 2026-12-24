"""Render docs/jacket.png for the README: the jacket on the mouse, from the finger and thumb sides.

    blender -b --python scripts/render_readme.py
"""

import math
import os

import bpy
import mathutils
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene


def material(name, color, roughness):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = roughness
    return m


def load(path, mat, smooth=0):
    bpy.ops.wm.stl_import(filepath=os.path.join(ROOT, path))
    o = bpy.context.selected_objects[0]
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.remove_doubles(threshold=0.001)
    bpy.ops.object.mode_set(mode="OBJECT")
    if smooth:  # only takes the scan's grain off the picture
        s = o.modifiers.new("smooth", "SMOOTH")
        s.factor, s.iterations = 0.5, smooth
        bpy.ops.object.modifier_apply(modifier="smooth")
    bpy.ops.object.shade_smooth_by_angle(angle=math.radians(35))
    o.data.materials.append(mat)
    return o


mouse = load("reference/lift.stl", material("mouse", (0.03, 0.031, 0.034), 0.5), smooth=2)
jacket = load("out/jacket.stl", material("jacket", (0.80, 0.77, 0.71), 0.4))

# stand the mouse on its flat base, which is a few degrees off level in the project's frame
f = mouse.data.polygons
n, c, a = np.empty(3 * len(f)), np.empty(3 * len(f)), np.empty(len(f))
f.foreach_get("normal", n); f.foreach_get("center", c); f.foreach_get("area", a)
n, c = n.reshape(-1, 3), c.reshape(-1, 3)
base = (n[:, 2] < -0.99) & (c[:, 2] < 3)
down = mathutils.Vector((n[base] * a[base, None]).sum(0)).normalized()
level = down.rotation_difference(mathutils.Vector((0, 0, -1))).to_matrix().to_4x4()
floor = min((level @ v.co).z for v in mouse.data.vertices)


def place(objects, turn, x, y):
    m = (mathutils.Matrix.Translation((x, y, -floor)) @ mathutils.Matrix.Rotation(math.radians(turn), 4, "Z") @ level
         @ mathutils.Matrix.Translation((-3, 8, 0)))
    for o in objects:
        o.matrix_world = m


copies = [o.copy() for o in (mouse, jacket)]
for o in copies:
    scene.collection.objects.link(o)
place((mouse, jacket), 58, -66, 0)    # finger side
place(copies, -76, 64, 0)             # thumb side

bpy.ops.mesh.primitive_plane_add(size=6000)
bpy.context.object.data.materials.append(material("floor", (0.16, 0.25, 0.31), 0.8))


def light(loc, size, watts):
    d = bpy.data.lights.new("area", "AREA")
    d.size, d.energy = size, watts
    o = bpy.data.objects.new("area", d)
    scene.collection.objects.link(o)
    o.location = loc
    o.rotation_euler = (-mathutils.Vector(loc)).to_track_quat("-Z", "Y").to_euler()


light((-260, -160, 380), 130, 2.0e6)
light((330, -120, 220), 260, 0.45e6)
light((0, 380, 300), 200, 1.6e6)
scene.world = bpy.data.worlds.new("world")
scene.world.use_nodes = True
scene.world.node_tree.nodes["Background"].inputs[0].default_value = (0.75, 0.8, 0.88, 1)
scene.world.node_tree.nodes["Background"].inputs[1].default_value = 0.22

cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
scene.collection.objects.link(cam)
scene.camera = cam
cam.data.lens, cam.data.clip_end = 85, 5000
target = mathutils.Vector((0, 0, 31))
cam.location = target + mathutils.Vector((0, -1, 0.5)).normalized() * 600
cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()

scene.render.engine = "CYCLES"
scene.cycles.samples = int(os.environ.get("SAMPLES", 96))
scene.cycles.use_denoising = True
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"
scene.render.resolution_x, scene.render.resolution_y = 1600, 760
scene.render.resolution_percentage = int(os.environ.get("SCALE", 100))
scene.render.filepath = os.path.join(ROOT, "docs", "jacket.png")
bpy.ops.render.render(write_still=True)
