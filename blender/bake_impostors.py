"""Photograph the scanned trees from many directions for the live 3D map in src/Sauna.jsx.

  blender -b -P blender/bake_impostors.py -- [leafy fir_a ...] [--quick]

A browser cannot draw millions of leaves, so every tree in the map is one flat picture that always faces the viewer.
Each sheet holds N x N views spread over the upper hemisphere ("octahedral impostor"); the shader blends the nearest three.
Two sheets per plant: colour lit by an even white sky (so gaps between branches are dark) and surface normals for sun and snow.
Output: ~/dev/longevityclinic-blender-assets/impostors/<name>_{color,normal}.png, then: sh blender/web_impostors.sh
"""
import json
import math
import os
import sys
import time

import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scene_kit import ASSETS, load_asset  # noqa: E402

OUT = os.path.join(ASSETS, 'impostors')
# name: (asset folder, object, views per side, pixels per view, keep leaves)
PLANTS = {
    'fir_a': ('fir_tree_01', 'fir_tree_01_a_LOD1', 6, 340, True),
    'fir_b': ('fir_tree_01', 'fir_tree_01_b_LOD1', 6, 340, True),
    'sapling': ('fir_sapling_medium', 'fir_sapling_medium_a_LOD1', 6, 256, True),
    'leafy': ('tree_small_02', 'tree_small_02_LOD1', 8, 384, True),
    'leafy_bare': ('tree_small_02', 'tree_small_02_LOD1', 8, 256, False),
    'shrub': ('shrub_02', 'shrub_02_a_LOD0', 6, 170, True),
}


def direction(i, j, n):
    """Grid cell -> direction towards the viewer, in three.js axes (y up). Must match IMPOSTOR in src/Sauna.jsx."""
    ex, ey = 2 * i / (n - 1) - 1, 2 * j / (n - 1) - 1
    x, z = (ex + ey) / 2, (ex - ey) / 2
    return Vector((x, 1 - abs(x) - abs(z), z)).normalized()


def show_normals(materials):
    """Replace shading by the surface normal as a colour, keeping the leaf cut-outs."""
    for m in materials:
        N, L = m.node_tree.nodes, m.node_tree.links
        out = next(n for n in N if n.type == 'OUTPUT_MATERIAL' and n.is_active_output)
        geo, half, em = N.new('ShaderNodeNewGeometry'), N.new('ShaderNodeVectorMath'), N.new('ShaderNodeEmission')
        half.operation = 'MULTIPLY_ADD'
        half.inputs[1].default_value = half.inputs[2].default_value = (.5, .5, .5)
        L.new(geo.outputs['Normal'], half.inputs[0])
        L.new(half.outputs[0], em.inputs['Color'])
        final = em.outputs[0]
        alpha = next((n.outputs['Color'] for n in N if n.type == 'TEX_IMAGE' and n.image and '_alpha' in n.image.name), None)
        if alpha:
            hole, mix = N.new('ShaderNodeBsdfTransparent'), N.new('ShaderNodeMixShader')
            L.new(alpha, mix.inputs[0])
            L.new(hole.outputs[0], mix.inputs[1])
            L.new(final, mix.inputs[2])
            final = mix.outputs[0]
        L.new(final, out.inputs['Surface'])


def bake(name, quick):
    folder, obj, n, px, leaves = PLANTS[name]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    coll = bpy.data.collections.new('Plant')
    s.collection.children.link(coll)
    o = load_asset(folder, [obj], coll)[0]
    if not leaves:
        import bmesh
        bm = bmesh.new()
        bm.from_mesh(o.data)
        drop = [i for i, m in enumerate(o.data.materials) if m and 'leaves' in m.name]
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index in drop], context='FACES')
        bm.to_mesh(o.data)
        bm.free()
    co = np.empty(len(o.data.vertices) * 3, np.float32)
    o.data.vertices.foreach_get('co', co)
    co = co.reshape(-1, 3)
    height = float(co[:, 2].max())
    centre = np.array((0, 0, height / 2), np.float32)
    radius = float(np.linalg.norm(co - centre, axis=1).max()) * 1.02
    w = bpy.data.worlds.new('White')
    w.use_nodes = True
    w.node_tree.nodes['Background'].inputs[0].default_value = (1, 1, 1, 1)
    s.world = w
    s.render.engine = 'CYCLES'
    s.cycles.device = 'CPU'
    s.cycles.use_denoising = False
    s.cycles.use_adaptive_sampling = False
    s.cycles.max_bounces, s.cycles.transparent_max_bounces = 4, 32
    s.render.film_transparent = True
    s.render.use_persistent_data = True
    s.render.resolution_x = s.render.resolution_y = px
    s.render.image_settings.file_format, s.render.image_settings.color_mode = 'PNG', 'RGBA'
    s.view_settings.look = 'None'
    cd = bpy.data.cameras.new('Cam')
    cd.type, cd.ortho_scale = 'ORTHO', 2 * radius
    cd.clip_end = 1000
    cam = bpy.data.objects.new('Cam', cd)
    s.collection.objects.link(cam)
    s.camera = cam
    tmp = os.path.join(OUT, '_view.png')
    for kind in ('color', 'normal'):
        if kind == 'normal':
            show_normals([m for m in o.data.materials if m and m.use_nodes])
        s.view_settings.view_transform = 'Standard' if kind == 'color' else 'Raw'
        s.cycles.samples = (8 if quick else 48) if kind == 'color' else 16
        sheet = np.zeros((n * px, n * px, 4), np.float32)  # row 0 = bottom, as in WebGL
        for j in range(n):
            for i in range(n):
                d = direction(i, j, n)
                right = Vector((0, 1, 0)).cross(d).normalized()
                up = d.cross(right)
                R, U, D = (Vector((v.x, -v.z, v.y)) for v in (right, up, d))  # three.js -> Blender axes
                cam.matrix_world = Matrix.Translation(Vector(centre) + D * radius * 3) @ Matrix((R, U, D)).transposed().to_4x4()
                s.render.filepath = tmp
                bpy.ops.render.render(write_still=True)
                img = bpy.data.images.load(tmp)
                img.colorspace_settings.name = 'Non-Color'
                a = np.empty(px * px * 4, np.float32)
                img.pixels.foreach_get(a)
                bpy.data.images.remove(img)
                sheet[j * px:(j + 1) * px, i * px:(i + 1) * px] = a.reshape(px, px, 4)
        # Spread edge colours into the empty area so that shrunken copies of the sheet get no dark outline.
        rgb, a = sheet[..., :3] * sheet[..., 3:], sheet[..., 3:].copy()
        filled, weight = rgb.copy(), a.copy()
        for step in (1, 2, 4, 8, 16, 32):
            for ax in (0, 1):
                filled = filled + .5 * (np.roll(filled, step, ax) + np.roll(filled, -step, ax))
                weight = weight + .5 * (np.roll(weight, step, ax) + np.roll(weight, -step, ax))
        spread = filled / np.maximum(weight, 1e-6)
        sheet[..., :3] = np.where(a > .5, sheet[..., :3], spread)
        img = bpy.data.images.new(f'{name}_{kind}', n * px, n * px, alpha=True, float_buffer=False)
        img.colorspace_settings.name = 'Non-Color'
        img.alpha_mode = 'CHANNEL_PACKED'
        img.pixels.foreach_set(sheet.ravel())
        img.filepath_raw = os.path.join(OUT, f'{name}_{kind}.png')
        img.file_format = 'PNG'
        img.save()
    os.remove(tmp)
    return dict(n=n, r=round(radius / height, 4), height=round(height, 2))


args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
os.makedirs(OUT, exist_ok=True)
for key in [a for a in args if not a.startswith('--')] or PLANTS:
    t = time.time()
    print('baked', key, json.dumps(bake(key, '--quick' in args)), f'{time.time() - t:.0f} s', flush=True)
