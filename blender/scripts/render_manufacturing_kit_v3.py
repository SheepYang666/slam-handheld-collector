"""
Phase 3 Manufacturing Kit Knolling Visual Renderer (Cycles GPU)
Imports the REAL exported .stl files from 05_cad_manufacturing/v3_release/
arranged cleanly into 3 process zones:
  1) CNC 6061-T6 Aluminum (P01-P03)
  2) SLS / FDM PA12-CF Structural (P04-P12)
  3) PETG / PA12 Functional + TPU Elastomer (P13-P27)
Outputs 06_renders_and_media/v3/2026-12-14_v3_manufacturing_kit_overview.png
"""
import bpy, json, math, pathlib
from mathutils import Vector as V

D = pathlib.Path(__file__).resolve().parents[2]
rel = D / '05_cad_manufacturing/v3_release'
out_dir = D / '06_renders_and_media/v3'
manifest = json.loads((rel / 'release_manifest_v3.json').read_text(encoding='utf-8'))

bpy.ops.wm.read_factory_settings(use_empty=True)
S = bpy.context.scene
S.unit_settings.system = 'METRIC'
S.unit_settings.scale_length = 0.001


def make_mat(name, rgb, metal=0.0, rough=0.35):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes['Principled BSDF']
    p.inputs['Base Color'].default_value = (*rgb, 1.0)
    p.inputs['Metallic'].default_value = metal
    p.inputs['Roughness'].default_value = rough
    return m


mat_al = make_mat('CNC_Al6061', (0.64, 0.70, 0.77), 0.82, 0.22)
mat_red = make_mat('CNC_Red24V', (0.86, 0.03, 0.02), 0.55, 0.24)
mat_pa = make_mat('PA12_CF', (0.068, 0.092, 0.122), 0.35, 0.34)
mat_petg = make_mat('PETG_Func', (0.56, 0.62, 0.67), 0.15, 0.32)
mat_orange = make_mat('PETG_Orange', (1.0, 0.24, 0.03), 0.25, 0.28)
mat_tpu = make_mat('TPU_95A', (0.018, 0.024, 0.032), 0.0, 0.55)
mat_floor = make_mat('Mat_StudioFloor', (0.86, 0.89, 0.92), 0.0, 0.85)


def pick_mat(sku, folder):
    if sku == 'P03':
        return mat_red
    if folder == '01_cnc_aluminum':
        return mat_al
    if folder == '02_3d_print_pa12_cf':
        return mat_pa
    if sku == 'P24':
        return mat_orange
    if sku in ('P25', 'P26', 'P27'):
        return mat_tpu
    return mat_petg


def import_stl(stl_path, name, loc, mat):
    bpy.ops.wm.stl_import(filepath=str(stl_path))
    obj = bpy.context.active_object
    obj.name = name
    # STL is already normalized (centered XY, ZMin=0) in mm!
    obj.location = loc
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    obj.data.set_sharp_from_angle(angle=0.52)
    for poly in obj.data.polygons:
        poly.use_smooth = True
    return obj


# Clean 3-row knolling grid (mm)
# Row 1 (Y = +195): Zone 1 CNC (left) + P04 Lattice Deck (center) + P13 Vented Canopy (right)
# Row 2 (Y = -20):  Zone 2 PA12-CF Structural (P05-P12)
# Row 3 (Y = -185): Zone 3 Functional PETG & TPU (P14-P27)
placements = {
    # Row 1 (Main hero parts)
    'P01': (-295,  210, 0),
    'P02': (-295,  110, 0),
    'P03': (-235,  110, 0),
    'P04': ( -25,  165, 0),
    'P13': ( 265,  165, 0),
    # Row 2 (PA12-CF Structural: Tray, Hangers, Cradles, Grips)
    'P05': (-295,  -45, 0),
    'P06': (-175,  -15, 0),
    'P07': (-175,  -85, 0),
    'P08': ( -65,  -25, 0),
    'P09': (  35,  -25, 0),
    'P10': ( 135,  -15, 0),
    'P11': ( 225,  -35, 0),
    'P12': ( 315,  -35, 0),
    # Row 3 (Functional PETG, Clips & TPU)
    'P14': (-325, -185, 0),
    'P15': (-265, -185, 0),
    'P16': (-180, -185, 0),
    'P17': (-105, -185, 0),
    'P18': ( -65, -185, 0),
    'P19': ( -10, -185, 0),
    'P20': (  45, -185, 0),
    'P21': (  85, -185, 0),
    'P22': ( 145, -185, 0),
    'P23': ( 205, -185, 0),
    'P24': ( 255, -185, 0),
    'P25': ( 315, -185, 0),
    'P26': ( 315, -115, 0),
    'P27': ( 255, -115, 0),
}

for e in manifest['parts']:
    sku = e['sku']
    stl_path = rel / e['folder'] / (e['stem'] + '.stl')
    m = pick_mat(sku, e['folder'])
    x, y, z = placements[sku]
    import_stl(stl_path, sku + '_' + e['stem'], (x, y, z), m)

# Ground plane
floor_me = bpy.data.meshes.new('floor')
floor_me.from_pydata([(-2000, -2000, -0.2), (2000, -2000, -0.2), (2000, 2000, -0.2), (-2000, 2000, -0.2)], [], [(0, 1, 2, 3)])
floor_obj = bpy.data.objects.new('floor', floor_me)
S.collection.objects.link(floor_obj)
floor_me.materials.append(mat_floor)

# Studio lighting & Cycles GPU
S.render.engine = 'CYCLES'
S.cycles.samples = 32
S.cycles.use_denoising = True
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
    print(ex)

S.view_settings.view_transform = 'AgX'
S.view_settings.look = 'AgX - Medium High Contrast'
S.world = bpy.data.worlds.new('KitWorld')
S.world.use_nodes = True
bg = S.world.node_tree.nodes['Background']
bg.inputs[0].default_value = (0.85, 0.88, 0.92, 1.0)
bg.inputs[1].default_value = 0.55


def add_light(name, pos, size, power, rgb):
    ld = bpy.data.lights.new(name, 'AREA')
    ld.energy = power * 1e6
    ld.shape = 'DISK'
    ld.size = size
    ld.color = rgb
    lo = bpy.data.objects.new(name, ld)
    S.collection.objects.link(lo)
    lo.location = pos
    lo.rotation_euler = (-V(pos)).to_track_quat('-Z', 'Y').to_euler()


add_light('Key', (-450, -350, 950), 750, 12.0, (1.0, 0.95, 0.90))
add_light('Fill', (600, 350, 800), 850, 8.0, (0.82, 0.90, 1.0))

# Elevated 3/4 Orthographic Knolling Camera
cam_d = bpy.data.cameras.new('KitCam')
cam_d.type = 'ORTHO'
cam_d.ortho_scale = 880.0
cam_d.clip_start = 1.0
cam_d.clip_end = 10000.0
cam_o = bpy.data.objects.new('KitCam', cam_d)
S.collection.objects.link(cam_o)
S.camera = cam_o
eye = V((0.0, -0.58, 1.0)).normalized()
cam_o.rotation_euler = eye.to_track_quat('Z', 'Y').to_euler()
cam_o.location = V((15.0, 12.0, 20.0)) + eye * 1600.0

raw_png = rel / '_kit_raw.png'
S.render.resolution_x = 2400
S.render.resolution_y = 1480
S.render.resolution_percentage = 100
S.render.image_settings.file_format = 'PNG'
S.render.filepath = str(raw_png)
bpy.ops.render.render(write_still=True)
print('RENDERED_KIT_RAW:', raw_png)
