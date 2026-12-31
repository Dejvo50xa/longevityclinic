"""Render the gallery pictures and the 360° photos in photo quality.

  blender -b ~/dev/longevityclinic-blender-assets/sauna_photoreal.blend -P blender/photoreal.py -- [--panoramas | --video | --video --encode] [--only finska_day,pool_day] [--quick]

Each picture has its own sky, sun direction, exposure and lens aperture, the way a photographer would plan the shoot.
Output: ~/dev/longevityclinic-blender-assets/renders/photoreal/
"""
import math
import os
import sys
import time

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import render  # noqa: E402
from scene_kit import ASSETS, bl, setup_render, use_gpu  # noqa: E402

OUT = os.path.join(ASSETS, 'renders', 'photoreal')
AFTERNOON = dict(hdri='qwantani_late_afternoon_puresky', strength=1., night=.8, snow=0.)
CLOUDS = dict(hdri='kloofendal_48d_partly_cloudy_puresky', strength=1., night=0., snow=0.)
# az: compass direction of the sun (Blender degrees); focus: three.js point in focus; fstop: smaller = softer background.
PICTURES = {
    'overview_dusk': dict(cam='overview', **dict(hdri='belfast_sunset_puresky', strength=.42, night=1., snow=0.), az=150, exposure=2.4, lamps=5),
    'finska_day': dict(cam='finska', **AFTERNOON, az=-60, exposure=.95, focus=(2.7, 1, 3.6), fstop=5.6),
    'finska_interior_day': dict(cam='finska_interior', **AFTERNOON, az=-60, exposure=1.15, focus=(-.6, 1, -1), fstop=8),
    'plunge_day': dict(cam='plunge', **AFTERNOON, az=-70, exposure=1.3, focus=(4.5, 1, 2.7), fstop=4),
    'pool_day': dict(cam='pool', **CLOUDS, az=-60, exposure=1., focus=(-17.6, .2, 22), fstop=8),
    'overview_winter_day': dict(cam='overview', **dict(hdri='qwantani_late_afternoon_puresky', strength=1., night=.8, snow=1.), az=-160, exposure=.45),
    'lounge_interior_day': dict(cam='lounge_interior', **AFTERNOON, az=-60, exposure=1.6, focus=(-1.5, .8, -30), fstop=8),
    'ceremonial_winter_dusk': dict(cam='ceremonial', **dict(hdri='belfast_sunset_puresky', strength=.35, night=1., snow=1.), az=150, exposure=2., lamps=3),
}
# 360° photos share one sky so that walking from place to place feels like one afternoon.
PANO_LIGHT = dict(**{**AFTERNOON, 'night': .8}, az=-60, exposure=1.45)
# Lamps already light the closed rooms, so they need less exposure than the garden.
PANO_EV = {'finska': -.7, 'solna': .4, 'odpocivarna': .2, 'areal': -.2}


def shoot_panoramas(keys, quick):
    s = bpy.context.scene
    folder = os.path.join(OUT, 'panoramas')
    os.makedirs(folder, exist_ok=True)
    render.MODES['shoot'] = PANO_LIGHT
    render.apply_mode(name='shoot')
    cd = bpy.data.cameras.new('Panorama')
    cd.type, cd.panorama_type = 'PANO', 'EQUIRECTANGULAR'
    cd.clip_start, cd.clip_end = .05, 3000
    cam = bpy.data.objects.new('Cam panorama', cd)
    s.collection.objects.link(cam)
    s.camera = cam
    s.render.resolution_x, s.render.resolution_y = (1536, 768) if quick else (8192, 4096)
    if not quick:
        s.cycles.samples, s.cycles.adaptive_threshold = 256, .02
    for key, eye, look, ev in render.PANORAMAS:
        path = os.path.join(folder, key + ('_quick' if quick else '') + '.png')
        if keys and key not in keys or (os.path.exists(path) and not quick):
            continue  # finished photos are kept, so an interrupted night can be resumed
        P, T = bl(*eye), bl(*look)
        cam.location = P
        cam.rotation_euler = (math.pi / 2, 0, math.atan2(-(T - P).x, (T - P).y))
        s.view_settings.exposure = PANO_LIGHT['exposure'] + PANO_EV.get(key, 0)
        s.render.filepath = path
        t = time.time()
        bpy.ops.render.render(write_still=True)
        print(f'rendered pano {key} in {time.time() - t:.0f} s', flush=True)


def shoot_video(args, quick):
    """The fly-through, lit like the pictures. Frames that already exist are kept, so it can be stopped and resumed."""
    render.OUT = OUT
    if '--encode' in args:
        return render.encode_video(path=render.WEB_VIDEO, bitrate=6500)
    render.MODES['shoot'] = dict(PANO_LIGHT, exposure=1.3)
    render.MODES['shoot_dusk'] = PICTURES['overview_dusk']
    frames, prefix = None, 'test_' if quick else ''
    if '--frames' in args:
        frames = [int(x) for x in args[args.index('--frames') + 1].split(',')]
    res = (1920, 1080)
    render.render_video(engine='CYCLES', res=res, frames=frames, mode='shoot', folder=prefix + 'tour_frames')
    render.render_video(engine='CYCLES', res=res, frames=frames, mode='shoot_dusk', folder=prefix + 'tour_frames_dusk', tail=True)


def main(argv):
    args = argv[argv.index('--') + 1:] if '--' in argv else []
    quick = '--quick' in args
    keys = args[args.index('--only') + 1].split(',') if '--only' in args else list(PICTURES)
    os.makedirs(OUT, exist_ok=True)
    setup_render()
    use_gpu()
    s = bpy.context.scene
    s.render.resolution_x, s.render.resolution_y = (960, 540) if quick else (2880, 1620)
    s.render.resolution_percentage = 100
    if quick:
        s.cycles.samples, s.cycles.adaptive_threshold = 48, .05
    if '--video' in args:
        return shoot_video(args, quick)
    if '--panoramas' in args:
        return shoot_panoramas(keys if '--only' in args else None, quick)
    for key in keys:
        P = PICTURES[key]
        render.MODES['shoot'] = P
        render.apply_mode(name='shoot')
        cam = bpy.data.objects['Cam ' + P['cam']]
        s.camera = cam
        cam.data.dof.use_dof = 'focus' in P
        if 'focus' in P:
            cam.data.dof.focus_distance = (bl(*P['focus']) - cam.location).length
            cam.data.dof.aperture_fstop = P['fstop']
        s.render.filepath = os.path.join(OUT, key + ('_quick' if quick else '') + '.png')
        t = time.time()
        bpy.ops.render.render(write_still=True)
        print(f'rendered {key} in {time.time() - t:.0f} s', flush=True)


if __name__ == '__main__':
    main(sys.argv)
