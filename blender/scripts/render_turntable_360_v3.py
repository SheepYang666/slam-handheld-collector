"""
360-Degree Flagship PBR Turntable Renderer for SLAM Collector v3 (A / 03 LW).

- Reads existing verified PBR studio file: 04_blender_versions/v3/slam_collector_v3_pbr_studio.blend
  (NEVER modifies slam_collector_v3.blend or slam_collector_v3_pbr_studio.blend!)
- Builds a full 360-degree symmetrical dark-titanium turntable stage with chamfered pedestal
  and balanced 6-softbox + glossy-invisible camera-fill lighting rig.
- Modes:
    --preview : renders 6 evenly spaced azimuth keyframes (0/60/120/180/240/300 deg offset)
                into out_dir/preview_frames and prints exact per-frame render time.
    --full    : renders full seamless 360-degree sequence (N frames, 1920x1080, Cycles OptiX)
                into --frames-dir (default: %TEMP%/slam_v3_tt_frames).
"""
import argparse
import math
import os
import sys
import time
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector as V


def parse_args():
    argv = sys.argv
    if '--' in argv:
        argv = argv[argv.index('--') + 1:]
    else:
        argv = []
    ap = argparse.ArgumentParser()
    ap.add_argument('--mode', choices=['preview', 'full'], default='preview')
    ap.add_argument('--frames', type=int, default=210)
    ap.add_argument('--samples', type=int, default=40)
    ap.add_argument('--width', type=int, default=1920)
    ap.add_argument('--height', type=int, default=1080)
    ap.add_argument('--frames-dir', type=str, default='')
    ap.add_argument('--start-frame', type=int, default=0)
    ap.add_argument('--end-frame', type=int, default=-1)
    return ap.parse_args(argv)


ARGS = parse_args()

ROOT = Path(__file__).resolve().parents[2]
BLEND_IN = ROOT / '04_blender_versions' / 'v3' / 'slam_collector_v3_pbr_studio.blend'
BLEND_OUT = ROOT / '04_blender_versions' / 'v3' / 'slam_collector_v3_turntable_360.blend'
OUT_DIR = ROOT / '06_renders_and_media' / 'v3' / 'turntable_360'
OUT_DIR.mkdir(parents=True, exist_ok=True)

if ARGS.frames_dir:
    FRAMES_DIR = Path(ARGS.frames_dir)
elif ARGS.mode == 'preview':
    FRAMES_DIR = OUT_DIR / '_preview_frames'
else:
    FRAMES_DIR = Path(os.environ.get('TEMP', str(OUT_DIR))) / 'slam_v3_tt_frames'
FRAMES_DIR.mkdir(parents=True, exist_ok=True)

# 1. Load existing PBR studio scene (preserves all 16 calibrated micro-surface PBR shaders!)
bpy.ops.wm.open_mainfile(filepath=str(BLEND_IN))
S = bpy.context.scene


def clear_and_init_bsdf(mat):
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    out.location = (400, 0)
    bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
    bsdf.location = (60, 0)
    nt.links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])
    return nt, bsdf


def add_micro_noise(nt, bsdf, c1, c2, metallic=0.15, r0=0.26, r1=0.34,
                    scale=0.05, detail=6.0, bump_s=0.02, bump_d=0.02,
                    coat=0.18, coat_r=0.20):
    tc = nt.nodes.new('ShaderNodeTexCoord')
    tc.location = (-860, 0)
    nz = nt.nodes.new('ShaderNodeTexNoise')
    nz.location = (-600, 0)
    nz.inputs['Scale'].default_value = scale
    nz.inputs['Detail'].default_value = detail
    nz.inputs['Roughness'].default_value = 0.58
    nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])

    mix = nt.nodes.new('ShaderNodeMix')
    mix.data_type = 'RGBA'
    mix.location = (-280, 180)
    mix.inputs['A'].default_value = (*c1, 1.0)
    mix.inputs['B'].default_value = (*c2, 1.0)
    nt.links.new(nz.outputs['Fac'], mix.inputs['Factor'])
    nt.links.new(mix.outputs['Result'], bsdf.inputs['Base Color'])

    mr = nt.nodes.new('ShaderNodeMapRange')
    mr.location = (-280, -30)
    mr.inputs['To Min'].default_value = r0
    mr.inputs['To Max'].default_value = r1
    nt.links.new(nz.outputs['Fac'], mr.inputs['Value'])
    nt.links.new(mr.outputs['Result'], bsdf.inputs['Roughness'])

    bp = nt.nodes.new('ShaderNodeBump')
    bp.location = (-240, -240)
    bp.inputs['Strength'].default_value = bump_s
    bp.inputs['Distance'].default_value = bump_d
    nt.links.new(nz.outputs['Fac'], bp.inputs['Height'])
    nt.links.new(bp.outputs['Normal'], bsdf.inputs['Normal'])

    bsdf.inputs['Metallic'].default_value = metallic
    if 'Coat Weight' in bsdf.inputs:
        bsdf.inputs['Coat Weight'].default_value = coat
        bsdf.inputs['Coat Roughness'].default_value = coat_r


# 2. Rebuild 'studio' collection cleanly for full 360-degree symmetrical showcase
if 'studio' in bpy.data.collections:
    scol = bpy.data.collections['studio']
    for obj in list(scol.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
else:
    scol = bpy.data.collections.new('studio')
    S.collection.children.link(scol)


def build_360_cyclorama_bowl(name, mat, z_base=-129.0):
    """Full 360-degree infinite dark titanium studio bowl below pedestal."""
    me = bpy.data.meshes.new(name + '_me')
    bm = bmesh.new()
    segs = 96
    profile = [
        (0.0, z_base), (550.0, z_base), (1150.0, z_base),
        (1600.0, z_base + 40.0), (2050.0, z_base + 220.0),
        (2480.0, z_base + 580.0), (2820.0, z_base + 1120.0),
        (3050.0, z_base + 1780.0),
    ]
    center_v = bm.verts.new((0.0, 0.0, z_base))
    rings = []
    for r, z in profile[1:]:
        ring = [bm.verts.new((r * math.cos(2.0 * math.pi * i / segs),
                              r * math.sin(2.0 * math.pi * i / segs), z))
                for i in range(segs)]
        rings.append(ring)
    for i in range(segs):
        j = (i + 1) % segs
        bm.faces.new((center_v, rings[0][i], rings[0][j]))
    for k in range(len(rings) - 1):
        r0, r1 = rings[k], rings[k + 1]
        for i in range(segs):
            j = (i + 1) % segs
            bm.faces.new((r0[i], r1[i], r1[j], r0[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new(name, me)
    scol.objects.link(obj)
    obj.data.materials.append(mat)
    for p in obj.data.polygons:
        p.use_smooth = True
    return obj


def build_turntable_plinth(mat_body, mat_rim):
    """Sleek machined circular turntable pedestal flush at Z = -119.0 mm (coplanar with grip feet)."""
    # Main satin gunmetal circular stage: R=214 mm, Z=-129..-119 mm with 2.2 mm top chamfer
    me = bpy.data.meshes.new('TurntablePlinth_me')
    bm = bmesh.new()
    segs = 128
    # Closed lathe profile
    prof = [
        (0.0, -129.0), (218.0, -129.0), (218.0, -121.5),
        (215.5, -119.0), (0.0, -119.0)
    ]
    bot_c = bm.verts.new((0.0, 0.0, -129.0))
    top_c = bm.verts.new((0.0, 0.0, -119.0))
    rings = []
    for r, z in prof[1:-1]:
        rings.append([bm.verts.new((r * math.cos(2.0 * math.pi * i / segs),
                                    r * math.sin(2.0 * math.pi * i / segs), z))
                      for i in range(segs)])
    for i in range(segs):
        j = (i + 1) % segs
        bm.faces.new((bot_c, rings[0][j], rings[0][i]))
        bm.faces.new((top_c, rings[-1][i], rings[-1][j]))
    for k in range(len(rings) - 1):
        r0, r1 = rings[k], rings[k + 1]
        for i in range(segs):
            j = (i + 1) % segs
            bm.faces.new((r0[i], r0[j], r1[j], r1[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new('TurntablePlinth', me)
    scol.objects.link(obj)
    obj.data.materials.append(mat_body)
    for p in obj.data.polygons:
        p.use_smooth = True

    # Fine machined titanium hairline ring inset around outer rim (R=208..211.5 mm, Z=-119.0..-118.65 mm)
    me_r = bpy.data.meshes.new('TurntableRim_me')
    bm_r = bmesh.new()
    r_in, r_out, z0, z1 = 207.5, 211.0, -119.05, -118.65
    v_in0, v_out0, v_out1, v_in1 = [], [], [], []
    for i in range(segs):
        a = 2.0 * math.pi * i / segs
        ca, sa = math.cos(a), math.sin(a)
        v_in0.append(bm_r.verts.new((r_in * ca, r_in * sa, z0)))
        v_out0.append(bm_r.verts.new((r_out * ca, r_out * sa, z0)))
        v_out1.append(bm_r.verts.new((r_out * ca, r_out * sa, z1)))
        v_in1.append(bm_r.verts.new((r_in * ca, r_in * sa, z1)))
    for i in range(segs):
        j = (i + 1) % segs
        bm_r.faces.new((v_in1[i], v_out1[i], v_out1[j], v_in1[j]))
        bm_r.faces.new((v_out0[i], v_out0[j], v_out1[j], v_out1[i]))
        bm_r.faces.new((v_in0[i], v_in1[i], v_in1[j], v_in0[j]))
    bmesh.ops.recalc_face_normals(bm_r, faces=bm_r.faces)
    bm_r.to_mesh(me_r)
    bm_r.free()
    obj_r = bpy.data.objects.new('TurntableRim', me_r)
    scol.objects.link(obj_r)
    obj_r.data.materials.append(mat_rim)
    for p in obj_r.data.polygons:
        p.use_smooth = True
    return obj, obj_r


mat_bowl = bpy.data.materials.new('TT_StudioBowl')
nt, bsdf = clear_and_init_bsdf(mat_bowl)
add_micro_noise(
    nt, bsdf, c1=(0.015, 0.020, 0.028), c2=(0.022, 0.028, 0.039),
    metallic=0.14, r0=0.30, r1=0.38, scale=0.03, detail=4.0,
    bump_s=0.015, bump_d=0.02, coat=0.18, coat_r=0.22
)

mat_plinth = bpy.data.materials.new('TT_PlinthGraphite')
nt, bsdf = clear_and_init_bsdf(mat_plinth)
add_micro_noise(
    nt, bsdf, c1=(0.018, 0.023, 0.031), c2=(0.025, 0.031, 0.042),
    metallic=0.22, r0=0.35, r1=0.44, scale=1.4, detail=6.0,
    bump_s=0.035, bump_d=0.018, coat=0.10, coat_r=0.30
)

mat_rim = bpy.data.materials.new('TT_BrushedTitaniumRim')
nt, bsdf = clear_and_init_bsdf(mat_rim)
add_micro_noise(
    nt, bsdf, c1=(0.48, 0.52, 0.57), c2=(0.56, 0.60, 0.65),
    metallic=0.92, r0=0.18, r1=0.26, scale=3.0, detail=6.0,
    bump_s=0.03, bump_d=0.012, coat=0.12, coat_r=0.14
)

build_360_cyclorama_bowl('TT_CycloramaBowl', mat_bowl, z_base=-129.0)
build_turntable_plinth(mat_plinth, mat_rim)


# 3. Balanced 360-degree architectural studio softbox rig
def add_light(name, pos, target, sx, sy, power_w, rgb, spread_deg=85.0, visible_glossy=True):
    ld = bpy.data.lights.new(name, 'AREA')
    ld.shape = 'RECTANGLE'
    ld.size = sx
    ld.size_y = sy
    ld.energy = power_w * 1e6  # 1 BU = 1 mm
    ld.color = rgb
    if hasattr(ld, 'spread'):
        ld.spread = math.radians(spread_deg)
    lo = bpy.data.objects.new(name, ld)
    scol.objects.link(lo)
    lo.location = V(pos)
    lo.rotation_euler = (V(target) - V(pos)).to_track_quat('-Z', 'Y').to_euler()
    lo.visible_glossy = visible_glossy
    return lo


# 6 fixed world-space softboxes -> moving physical reflections across Airy dome & CNC bridge!
add_light('TT_Overhead',      (   0,   20, 790), (0,  5, 15), 720, 380, 3.2, (0.94, 0.97, 1.00), 92)
add_light('TT_FrontLeftKey',  (-490,  490, 470), (0, 20, 22), 440, 290, 4.0, (1.00, 0.95, 0.89), 74)
add_light('TT_FrontRightRim', ( 540,  340, 340), (0, 15, 20), 280, 460, 3.6, (0.76, 0.90, 1.00), 68)
add_light('TT_RearLeftKey',   (-500, -490, 580), (0,-25, 10), 420, 260, 3.5, (0.96, 0.97, 1.00), 66)
add_light('TT_RearRightWarm', ( 550, -420, 500), (0,-15, 10), 260, 360, 3.2, (1.00, 0.89, 0.78), 64)
add_light('TT_LowFillFront',  ( 120,  590,  65), (0, 20,-30), 420, 180, 0.85,(0.80, 0.91, 1.00), 90, visible_glossy=False)
add_light('TT_LowFillRear',   (-120, -590,  65), (0,-20,-30), 420, 180, 0.85,(0.86, 0.92, 1.00), 90, visible_glossy=False)

# Subtle diffuse-only camera-tracked fill so dark PA12-CF / TPU never crush on side profiles
cam_fill = add_light('TT_CamDiffuseFill', (0, 0, 0), (0, 0, 0), 340, 280, 1.05, (0.92, 0.96, 1.00), 95, visible_glossy=False)

# World ambient: rich slate-titanium glow so silhouettes stay cleanly separated 360 deg
w_bg = S.world.node_tree.nodes['Background']
w_bg.inputs[0].default_value = (0.022, 0.030, 0.044, 1.0)
w_bg.inputs[1].default_value = 0.24

# Etched industrial anti-glare screen tuning: vivid SLAM UI, zero studio-softbox washout at any 360 deg angle
m_ui = bpy.data.materials.get('ui')
if m_ui and m_ui.use_nodes:
    bsdf_ui = m_ui.node_tree.nodes.get('Principled BSDF')
    if bsdf_ui:
        bsdf_ui.inputs['Roughness'].default_value = 0.44
        bsdf_ui.inputs['Emission Strength'].default_value = 1.02
        if 'Specular IOR Level' in bsdf_ui.inputs:
            bsdf_ui.inputs['Specular IOR Level'].default_value = 0.16
        if 'Coat Weight' in bsdf_ui.inputs:
            bsdf_ui.inputs['Coat Weight'].default_value = 0.14
            bsdf_ui.inputs['Coat Roughness'].default_value = 0.24

# 4. Cycles OptiX GPU Configuration (with persistent data for blazing fast frame-to-frame speed!)
S.render.engine = 'CYCLES'
S.cycles.samples = ARGS.samples
S.cycles.use_adaptive_sampling = True
S.cycles.adaptive_threshold = 0.022
S.cycles.use_denoising = True
S.cycles.max_bounces = 6
S.cycles.diffuse_bounces = 2
S.cycles.glossy_bounces = 4
S.cycles.transmission_bounces = 4
S.render.use_persistent_data = True

pref = bpy.context.preferences.addons['cycles'].preferences
try:
    pref.compute_device_type = 'OPTIX'
    pref.refresh_devices()
    for dev in pref.devices:
        dev.use = (dev.type == 'OPTIX')
    if any(d.use for d in pref.devices):
        S.cycles.device = 'GPU'
        S.cycles.denoiser = 'OPTIX'
except Exception as ex:
    print('OPTIX_FALLBACK:', ex, flush=True)

S.view_settings.view_transform = 'AgX'
S.view_settings.look = 'AgX - Medium High Contrast'
S.view_settings.exposure = -0.04

S.render.film_transparent = False
S.render.image_settings.file_format = 'PNG'
S.render.image_settings.color_mode = 'RGB'
S.render.resolution_x = ARGS.width
S.render.resolution_y = ARGS.height
S.render.resolution_percentage = 100

# 5. Seamless 360-degree Orbital Camera
cam_d = bpy.data.cameras.new('TT_Camera')
cam_d.type = 'PERSP'
cam_d.lens = 56.0
cam_d.sensor_width = 36.0
cam_d.clip_start = 1.0
cam_d.clip_end = 15000.0
cam_d.dof.use_dof = True
cam_d.dof.aperture_fstop = 8.0
cam_o = bpy.data.objects.new('TT_Camera', cam_d)
scol.objects.link(cam_o)
S.camera = cam_o

TARGET = V((0.0, 4.0, 4.0))
RADIUS = 955.0
AZ0_DEG = 38.0  # Starts at flagship front-right 3/4 hero angle!


def position_camera_for_u(u):
    """u in [0, 1): seamless C-infinity periodic 360-deg orbit + gentle elevation wave."""
    theta = math.radians(AZ0_DEG) + 2.0 * math.pi * u
    # Note: in Blender world coords, +Y is front (sensor side), -Y is rear (operator display side), +X is right
    # Front-right 3/4 is (+X, +Y) -> x = R*sin(theta), y = R*cos(theta)
    cx = RADIUS * math.sin(theta)
    cy = RADIUS * math.cos(theta)
    cz = 278.0 + 42.0 * math.sin(2.0 * math.pi * u + 0.35)
    cpos = V((cx, cy, cz))
    cam_o.location = cpos
    direction = TARGET - cpos
    cam_o.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
    cam_d.dof.focus_distance = direction.length

    # Position subtle diffuse-only fill slightly left & above camera
    f_theta = theta - math.radians(22.0)
    fpos = V((RADIUS * 0.92 * math.sin(f_theta), RADIUS * 0.92 * math.cos(f_theta), cz + 140.0))
    cam_fill.location = fpos
    cam_fill.rotation_euler = (TARGET - fpos).to_track_quat('-Z', 'Y').to_euler()


# Save separate turntable .blend for future reuse (leaving original PBR studio .blend untouched!)
position_camera_for_u(0.0)
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_OUT), compress=True)
print('SAVED_TT_BLEND:', BLEND_OUT, flush=True)

# 6. Render either 6-angle preview or full 360-degree frame sequence
t_all = time.perf_counter()
if ARGS.mode == 'preview':
    preview_us = [k / 6.0 for k in range(6)]
    times = []
    for idx, u in enumerate(preview_us):
        t0 = time.perf_counter()
        position_camera_for_u(u)
        S.render.filepath = str(FRAMES_DIR / f'preview_{idx:02d}_deg{int(round(u*360)):03d}.png')
        bpy.context.view_layer.update()
        bpy.ops.render.render(write_still=True)
        dt = time.perf_counter() - t0
        times.append(dt)
        print(f'PREVIEW_FRAME {idx+1}/6 ({int(round(u*360))} deg): {dt:.2f}s', flush=True)
    avg_steady = sum(times[1:]) / max(1, len(times) - 1)
    print(f'AVG_STEADY_SEC_PER_FRAME: {avg_steady:.2f}s  EST_210F: {avg_steady*210/60:.2f}m  EST_240F: {avg_steady*240/60:.2f}m', flush=True)
else:
    n_total = ARGS.frames
    f_start = max(0, ARGS.start_frame)
    f_end = n_total if ARGS.end_frame < 0 else min(n_total, ARGS.end_frame)
    for fi in range(f_start, f_end):
        u = fi / float(n_total)
        position_camera_for_u(u)
        out_p = FRAMES_DIR / f'frame_{fi:04d}.png'
        S.render.filepath = str(out_p)
        bpy.context.view_layer.update()
        t0 = time.perf_counter()
        bpy.ops.render.render(write_still=True)
        dt = time.perf_counter() - t0
        if fi % 15 == 0 or fi == f_end - 1:
            elapsed = time.perf_counter() - t_all
            done_n = fi - f_start + 1
            eta = (elapsed / done_n) * (f_end - fi - 1)
            print(f'FULL_FRAME {fi+1}/{n_total} ({dt:.2f}s) | elapsed {elapsed/60:.1f}m | ETA {eta/60:.1f}m', flush=True)

print(f'DONE_TOTAL_SEC: {time.perf_counter() - t_all:.1f}s', flush=True)
