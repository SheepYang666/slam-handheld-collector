"""
Photorealistic Studio PBR Material Rendering Pipeline for v3 (A / 03 LW)
Opens 04_blender_versions/v3/slam_collector_v3.blend (read-only!), upgrades ALL
materials to physically calibrated micro-surface PBR shaders (calibrated in mm
space since 1 BU = 1 mm), builds curved studio cycloramas + dual flagship lighting
rigs (Bright Nordic Studio & Dark Titanium Pro Studio), renders 4 high-res
128-sample Cycles OptiX perspective/DOF hero shots, and saves a separate
04_blender_versions/v3/slam_collector_v3_pbr_studio.blend.
"""
import bpy, bmesh, math, pathlib
from mathutils import Vector as V

D = pathlib.Path(__file__).resolve().parents[2]
blend_in = D / '04_blender_versions/v3/slam_collector_v3.blend'
blend_out = D / '04_blender_versions/v3/slam_collector_v3_pbr_studio.blend'
out_dir = D / '06_renders_and_media/v3/pbr_studio'
out_dir.mkdir(parents=True, exist_ok=True)

bpy.ops.wm.open_mainfile(filepath=str(blend_in))
S = bpy.context.scene


# ----------------------------------------------------------------------
# 1. PROCEDURAL MICRO-SURFACE PBR MATERIAL UPGRADE (1 BU = 1 mm!)
# ----------------------------------------------------------------------
def clear_and_init_bsdf(mat):
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    out.location = (600, 0)
    bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
    bsdf.location = (260, 0)
    nt.links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])
    return nt, bsdf


def add_micro_noise_pbr(nt, bsdf, base_rgb, color2_rgb=None, metallic=0.0,
                        rough_min=0.35, rough_max=0.45, noise_scale=3.5,
                        detail=8.0, bump_strength=0.12, bump_dist=0.04,
                        aniso_stretch=None, coat=0.0, coat_rough=0.12, ior=1.45,
                        anisotropic=0.0):
    tc = nt.nodes.new('ShaderNodeTexCoord')
    tc.location = (-750, 0)
    mp = nt.nodes.new('ShaderNodeMapping')
    mp.location = (-560, 0)
    if aniso_stretch:
        mp.inputs['Scale'].default_value = aniso_stretch
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])

    noise = nt.nodes.new('ShaderNodeTexNoise')
    noise.location = (-360, 0)
    noise.inputs['Scale'].default_value = noise_scale
    noise.inputs['Detail'].default_value = detail
    noise.inputs['Roughness'].default_value = 0.65
    nt.links.new(mp.outputs['Vector'], noise.inputs['Vector'])

    if color2_rgb is not None:
        mix_c = nt.nodes.new('ShaderNodeMix')
        mix_c.data_type = 'RGBA'
        mix_c.location = (-80, 180)
        mix_c.inputs['A'].default_value = (*base_rgb, 1.0)
        mix_c.inputs['B'].default_value = (*color2_rgb, 1.0)
        nt.links.new(noise.outputs['Fac'], mix_c.inputs['Factor'])
        nt.links.new(mix_c.outputs['Result'], bsdf.inputs['Base Color'])
    else:
        bsdf.inputs['Base Color'].default_value = (*base_rgb, 1.0)

    mr = nt.nodes.new('ShaderNodeMapRange')
    mr.location = (-80, -20)
    mr.inputs['From Min'].default_value = 0.25
    mr.inputs['From Max'].default_value = 0.75
    mr.inputs['To Min'].default_value = rough_min
    mr.inputs['To Max'].default_value = rough_max
    nt.links.new(noise.outputs['Fac'], mr.inputs['Value'])
    nt.links.new(mr.outputs['Result'], bsdf.inputs['Roughness'])

    if bump_strength > 0:
        bump = nt.nodes.new('ShaderNodeBump')
        bump.location = (-40, -240)
        bump.inputs['Strength'].default_value = bump_strength
        bump.inputs['Distance'].default_value = bump_dist
        nt.links.new(noise.outputs['Fac'], bump.inputs['Height'])
        nt.links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])

    bsdf.inputs['Metallic'].default_value = metallic
    bsdf.inputs['IOR'].default_value = ior
    if 'Coat Weight' in bsdf.inputs:
        bsdf.inputs['Coat Weight'].default_value = coat
        bsdf.inputs['Coat Roughness'].default_value = coat_rough
    if 'Anisotropic' in bsdf.inputs:
        bsdf.inputs['Anisotropic'].default_value = anisotropic


def get_mat(name):
    return bpy.data.materials.get(name)


# 1) CNC 6061-T6 Bead-Blasted / Fine-Machined Anodized Aluminum ('al')
m = get_mat('al')
if m:
    nt, bsdf = clear_and_init_bsdf(m)
    add_micro_noise_pbr(
        nt, bsdf,
        base_rgb=(0.66, 0.70, 0.75), color2_rgb=(0.74, 0.78, 0.83),
        metallic=0.94, rough_min=0.17, rough_max=0.27,
        noise_scale=2.2, detail=10.0, bump_strength=0.07, bump_dist=0.025,
        aniso_stretch=(1.0, 4.5, 1.0), coat=0.08, coat_rough=0.15, anisotropic=0.35
    )

# 2) PA12-CF Sintered Carbon-Fiber Reinforced Nylon Truss Deck ('deck')
m = get_mat('deck')
if m:
    nt, bsdf = clear_and_init_bsdf(m)
    add_micro_noise_pbr(
        nt, bsdf,
        base_rgb=(0.016, 0.020, 0.027), color2_rgb=(0.032, 0.039, 0.050),
        metallic=0.05, rough_min=0.48, rough_max=0.62,
        noise_scale=5.2, detail=12.0, bump_strength=0.20, bump_dist=0.055,
        coat=0.0, coat_rough=0.35
    )

# 3) PA12-CF Structural Brackets, Hangers, Cradles, Airy Ribbed Housing ('shell')
m = get_mat('shell')
if m:
    nt, bsdf = clear_and_init_bsdf(m)
    add_micro_noise_pbr(
        nt, bsdf,
        base_rgb=(0.095, 0.120, 0.150), color2_rgb=(0.135, 0.165, 0.200),
        metallic=0.62, rough_min=0.26, rough_max=0.36,
        noise_scale=3.4, detail=9.0, bump_strength=0.10, bump_dist=0.03,
        coat=0.05, coat_rough=0.20
    )

# 4) Sculpted Dual-Step Satin Ceramic-Titanium Vented Canopy ('poly')
m = get_mat('poly')
if m:
    nt, bsdf = clear_and_init_bsdf(m)
    add_micro_noise_pbr(
        nt, bsdf,
        base_rgb=(0.40, 0.43, 0.47), color2_rgb=(0.46, 0.49, 0.53),
        metallic=0.14, rough_min=0.30, rough_max=0.40,
        noise_scale=4.5, detail=10.0, bump_strength=0.09, bump_dist=0.03,
        coat=0.14, coat_rough=0.20
    )

# 5) Dark Matte Anodized Camera / Battery / Orin Body ('ink')
m = get_mat('ink')
if m:
    nt, bsdf = clear_and_init_bsdf(m)
    add_micro_noise_pbr(
        nt, bsdf,
        base_rgb=(0.016, 0.021, 0.029), color2_rgb=(0.030, 0.038, 0.050),
        metallic=0.48, rough_min=0.28, rough_max=0.38,
        noise_scale=3.8, detail=8.0, bump_strength=0.08, bump_dist=0.025,
        coat=0.05, coat_rough=0.22
    )

# 6) Stippled Tactile Elastomer / Soft-Touch TPU Grip & Cables ('rubber')
m = get_mat('rubber')
if m:
    nt, bsdf = clear_and_init_bsdf(m)
    add_micro_noise_pbr(
        nt, bsdf,
        base_rgb=(0.009, 0.011, 0.015), color2_rgb=(0.018, 0.022, 0.029),
        metallic=0.0, rough_min=0.56, rough_max=0.72,
        noise_scale=6.8, detail=11.0, bump_strength=0.25, bump_dist=0.065,
        coat=0.02, coat_rough=0.48
    )

# 7) Anodized Leica/DJI Signature Orange Collar ('orange')
m = get_mat('orange')
if m:
    nt, bsdf = clear_and_init_bsdf(m)
    add_micro_noise_pbr(
        nt, bsdf,
        base_rgb=(0.94, 0.21, 0.025), color2_rgb=(1.0, 0.29, 0.045),
        metallic=0.86, rough_min=0.20, rough_max=0.28,
        noise_scale=3.0, detail=8.0, bump_strength=0.05, bump_dist=0.02,
        coat=0.16, coat_rough=0.12
    )

# 8) Anodized Safety Crimson 24V Warning Collar ('red')
m = get_mat('red')
if m:
    nt, bsdf = clear_and_init_bsdf(m)
    add_micro_noise_pbr(
        nt, bsdf,
        base_rgb=(0.82, 0.022, 0.015), color2_rgb=(0.92, 0.04, 0.025),
        metallic=0.84, rough_min=0.18, rough_max=0.26,
        noise_scale=3.0, detail=8.0, bump_strength=0.05, bump_dist=0.02,
        coat=0.20, coat_rough=0.10
    )

# 9) 304 Brushed Stainless Socket Screws & Connectors ('steel')
m = get_mat('steel')
if m:
    nt, bsdf = clear_and_init_bsdf(m)
    add_micro_noise_pbr(
        nt, bsdf,
        base_rgb=(0.56, 0.60, 0.64), color2_rgb=(0.66, 0.70, 0.74),
        metallic=0.96, rough_min=0.16, rough_max=0.25,
        noise_scale=3.5, detail=8.0, bump_strength=0.04, bump_dist=0.015,
        anisotropic=0.30
    )

# 10) Turned C36000 Brass Standoffs & 1/4"-20 Insert ('brass')
m = get_mat('brass')
if m:
    nt, bsdf = clear_and_init_bsdf(m)
    add_micro_noise_pbr(
        nt, bsdf,
        base_rgb=(0.76, 0.50, 0.14), color2_rgb=(0.86, 0.60, 0.20),
        metallic=0.95, rough_min=0.16, rough_max=0.25,
        noise_scale=4.0, detail=8.0, bump_strength=0.04, bump_dist=0.015,
        anisotropic=0.25
    )

# 11) RoboSense Airy Smoked Glossy IR Optical Dome ('dome')
m = get_mat('dome')
if m:
    nt, bsdf = clear_and_init_bsdf(m)
    bsdf.inputs['Base Color'].default_value = (0.008, 0.018, 0.042, 1.0)
    bsdf.inputs['Metallic'].default_value = 0.22
    bsdf.inputs['Roughness'].default_value = 0.045
    bsdf.inputs['IOR'].default_value = 1.54
    if 'Coat Weight' in bsdf.inputs:
        bsdf.inputs['Coat Weight'].default_value = 1.0
        bsdf.inputs['Coat Roughness'].default_value = 0.025
        bsdf.inputs['Coat IOR'].default_value = 1.56

# 12) Hikrobot 6mm Lens Multi-Coated Emerald-Sapphire AR Convex Optical Lens ('glass')
m = get_mat('glass')
if m:
    nt, bsdf = clear_and_init_bsdf(m)
    # Detect thin optical axis on front_glass so radial UV works regardless of mesh orientation
    scale_vec = (2.0, 0.0, 2.0)
    fg = bpy.data.objects.get('front_glass')
    if fg is not None and fg.type == 'MESH' and len(fg.data.vertices) > 0:
        verts = [v.co for v in fg.data.vertices]
        spans = [max(v[i] for v in verts) - min(v[i] for v in verts) for i in range(3)]
        thin_axis = spans.index(min(spans))
        sv = [2.0, 2.0, 2.0]
        sv[thin_axis] = 0.0
        scale_vec = tuple(sv)

    tc = nt.nodes.new('ShaderNodeTexCoord')
    tc.location = (-1080, 0)

    v_sub = nt.nodes.new('ShaderNodeVectorMath')
    v_sub.operation = 'SUBTRACT'
    v_sub.location = (-880, 0)
    v_sub.inputs[1].default_value = (0.5, 0.5, 0.5)
    nt.links.new(tc.outputs['Generated'], v_sub.inputs[0])

    v_mul = nt.nodes.new('ShaderNodeVectorMath')
    v_mul.operation = 'MULTIPLY'
    v_mul.location = (-680, 0)
    v_mul.inputs[1].default_value = scale_vec
    nt.links.new(v_sub.outputs['Vector'], v_mul.inputs[0])

    v_len = nt.nodes.new('ShaderNodeVectorMath')
    v_len.operation = 'LENGTH'
    v_len.location = (-480, 0)
    nt.links.new(v_mul.outputs['Vector'], v_len.inputs[0])

    # Deep multi-element optical cavity + inner retaining rings
    cr_col = nt.nodes.new('ShaderNodeValToRGB')
    cr_col.location = (-240, 220)
    el = cr_col.color_ramp.elements
    el[0].position = 0.00; el[0].color = (0.0005, 0.0015, 0.0040, 1.0)  # deep dark aperture pupil
    el[1].position = 0.36; el[1].color = (0.0010, 0.0030, 0.0070, 1.0)
    e2 = cr_col.color_ramp.elements.new(0.42); e2.color = (0.004, 0.028, 0.040, 1.0)  # aperture diaphragm step
    e3 = cr_col.color_ramp.elements.new(0.68); e3.color = (0.002, 0.018, 0.030, 1.0)  # deep curved meniscus cavity
    e4 = cr_col.color_ramp.elements.new(0.86); e4.color = (0.008, 0.070, 0.088, 1.0)  # AR emerald-sapphire ring
    e5 = cr_col.color_ramp.elements.new(0.93); e5.color = (0.004, 0.005, 0.007, 1.0)  # inner matte black retaining bezel
    nt.links.new(v_len.outputs['Value'], cr_col.inputs['Fac'])
    nt.links.new(cr_col.outputs['Color'], bsdf.inputs['Base Color'])

    # Convex spherical meniscus normal via procedural dome height h = 1 - r^2
    m_sq = nt.nodes.new('ShaderNodeMath')
    m_sq.operation = 'MULTIPLY'
    m_sq.location = (-280, -140)
    nt.links.new(v_len.outputs['Value'], m_sq.inputs[0])
    nt.links.new(v_len.outputs['Value'], m_sq.inputs[1])

    m_dome = nt.nodes.new('ShaderNodeMath')
    m_dome.operation = 'SUBTRACT'
    m_dome.use_clamp = True
    m_dome.location = (-100, -140)
    m_dome.inputs[0].default_value = 1.0
    nt.links.new(m_sq.outputs['Value'], m_dome.inputs[1])

    bump_lens = nt.nodes.new('ShaderNodeBump')
    bump_lens.location = (80, -180)
    bump_lens.inputs['Strength'].default_value = 0.90
    bump_lens.inputs['Distance'].default_value = 2.6
    nt.links.new(m_dome.outputs['Value'], bump_lens.inputs['Height'])
    nt.links.new(bump_lens.outputs['Normal'], bsdf.inputs['Normal'])
    if 'Coat Normal' in bsdf.inputs:
        nt.links.new(bump_lens.outputs['Normal'], bsdf.inputs['Coat Normal'])

    # Subtle AR emerald-sapphire coat tint shifting with viewing angle
    lw = nt.nodes.new('ShaderNodeLayerWeight')
    lw.location = (-280, 420)
    lw.inputs['Blend'].default_value = 0.35
    mix_coat = nt.nodes.new('ShaderNodeMix')
    mix_coat.data_type = 'RGBA'
    mix_coat.location = (-60, 420)
    mix_coat.inputs['A'].default_value = (0.28, 0.88, 0.80, 1.0)  # emerald AR sheen
    mix_coat.inputs['B'].default_value = (0.42, 0.62, 1.00, 1.0)  # sapphire glancing AR sheen
    nt.links.new(lw.outputs['Facing'], mix_coat.inputs['Factor'])

    bsdf.inputs['Metallic'].default_value = 0.08
    bsdf.inputs['Roughness'].default_value = 0.018
    bsdf.inputs['IOR'].default_value = 1.46
    if 'Coat Weight' in bsdf.inputs:
        bsdf.inputs['Coat Weight'].default_value = 0.78
        bsdf.inputs['Coat Roughness'].default_value = 0.015
        bsdf.inputs['Coat IOR'].default_value = 1.54
    if 'Coat Tint' in bsdf.inputs:
        nt.links.new(mix_coat.outputs['Result'], bsdf.inputs['Coat Tint'])

# 13) Satin Emerald PCB Solder Mask ('pcb')
m = get_mat('pcb')
if m:
    nt, bsdf = clear_and_init_bsdf(m)
    add_micro_noise_pbr(
        nt, bsdf,
        base_rgb=(0.012, 0.14, 0.095), color2_rgb=(0.018, 0.18, 0.12),
        metallic=0.18, rough_min=0.22, rough_max=0.30,
        noise_scale=3.0, detail=6.0, bump_strength=0.04, bump_dist=0.015,
        coat=0.45, coat_rough=0.14
    )

# 14) 10.1" Display Anti-Glare Coated Screen Glass (preserve packed UI texture!)
m = get_mat('ui')
if m and m.use_nodes:
    bsdf = m.node_tree.nodes.get('Principled BSDF')
    if bsdf:
        bsdf.inputs['Roughness'].default_value = 0.28
        bsdf.inputs['Emission Strength'].default_value = 0.65
        if 'Coat Weight' in bsdf.inputs:
            bsdf.inputs['Coat Weight'].default_value = 0.45
            bsdf.inputs['Coat Roughness'].default_value = 0.10
            bsdf.inputs['Coat IOR'].default_value = 1.50

# 15) Battery & Rear Screen Printed Decals (add subtle matte coat)
for mname in ('battery_label', 'rear_mark'):
    m = get_mat(mname)
    if m and m.use_nodes:
        bsdf = m.node_tree.nodes.get('Principled BSDF')
        if bsdf:
            bsdf.inputs['Roughness'].default_value = 0.36
            if 'Coat Weight' in bsdf.inputs:
                bsdf.inputs['Coat Weight'].default_value = 0.12
                bsdf.inputs['Coat Roughness'].default_value = 0.25

# 16) Teal 12V Lock Connector & Glowing Green SOC LEDs
m = get_mat('teal')
if m:
    nt, bsdf = clear_and_init_bsdf(m)
    add_micro_noise_pbr(
        nt, bsdf, base_rgb=(0.01, 0.42, 0.43), color2_rgb=(0.02, 0.49, 0.50),
        metallic=0.25, rough_min=0.24, rough_max=0.32, noise_scale=4.0, bump_strength=0.06
    )

# ----------------------------------------------------------------------
# 2. CLEAN STUDIO CYCLORAMA & DUAL LIGHTING RIGS (LIGHT & DARK TITANIUM)
# ----------------------------------------------------------------------
# Remove old flat floor & lights from 'studio' collection
if 'studio' in bpy.data.collections:
    scol = bpy.data.collections['studio']
    for obj in list(scol.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
else:
    scol = bpy.data.collections.new('studio')
    S.collection.children.link(scol)


def create_curved_floor(name, mat):
    """Smooth large studio disc/bowl floor at Z = -119.0 mm (coplanar with feet)."""
    me = bpy.data.meshes.new(name + '_me')
    bm = bmesh.new()
    # Concentric rings: flat out to R=900 mm, then smooth cyclorama sweep up to Z=+1400 mm at R=2800 mm
    segs = 64
    profile = [
        (0.0, -119.0), (450.0, -119.0), (950.0, -119.0),
        (1350.0, -90.0), (1750.0, 40.0), (2150.0, 320.0),
        (2480.0, 760.0), (2720.0, 1380.0)
    ]
    rings = []
    center_v = bm.verts.new((0.0, 0.0, -119.0))
    for r, z in profile[1:]:
        ring = []
        for i in range(segs):
            ang = 2.0 * math.pi * i / segs
            ring.append(bm.verts.new((r * math.cos(ang), r * math.sin(ang), z)))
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


mat_cyc_light = bpy.data.materials.new('Cyc_LightNordic')
nt, bsdf = clear_and_init_bsdf(mat_cyc_light)
bsdf.inputs['Base Color'].default_value = (0.78, 0.81, 0.85, 1.0)
bsdf.inputs['Roughness'].default_value = 0.72
if 'Specular IOR Level' in bsdf.inputs:
    bsdf.inputs['Specular IOR Level'].default_value = 0.25

mat_cyc_dark = bpy.data.materials.new('Cyc_DarkTitanium')
nt, bsdf = clear_and_init_bsdf(mat_cyc_dark)
add_micro_noise_pbr(
    nt, bsdf, base_rgb=(0.016, 0.021, 0.029), color2_rgb=(0.022, 0.028, 0.038),
    metallic=0.15, rough_min=0.26, rough_max=0.34, noise_scale=0.06, detail=5.0,
    bump_strength=0.02, bump_dist=0.02, coat=0.22, coat_rough=0.18
)

cyc_obj = create_curved_floor('StudioCyclorama', mat_cyc_light)


def add_studio_light(name, pos, target, size_x, size_y, power_w, rgb, spread_deg=110.0):
    ld = bpy.data.lights.new(name, 'AREA')
    ld.shape = 'RECTANGLE'
    ld.size = size_x
    ld.size_y = size_y
    ld.energy = power_w * 1e6  # scene scale_length=0.001 (1 BU = 1 mm)
    ld.color = rgb
    if hasattr(ld, 'spread'):
        ld.spread = math.radians(spread_deg)
    lo = bpy.data.objects.new(name, ld)
    scol.objects.link(lo)
    lo.location = pos
    direction = V(target) - V(pos)
    lo.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
    return lo


lights_light = [
    add_studio_light('L_KeyWarm',   (-460,  480, 560), (0, 15, 20), 500, 340, 5.4, (1.0, 0.95, 0.89), 92),
    add_studio_light('L_Overhead',  (  30,  110, 780), (0, 15, 10), 700, 300, 3.8, (0.94, 0.97, 1.0), 100),
    add_studio_light('L_RimCool',   ( 520, -280, 420), (0,  0, 30), 320, 500, 4.2, (0.82, 0.91, 1.0), 82),
    add_studio_light('L_FrontFill', ( 450,  540, 180), (0, 20,  0), 440, 320, 1.8, (0.88, 0.94, 1.0), 110),
    add_studio_light('L_BackFill',  (-560, -340, 520), (0, -35, 10), 420, 300, 2.8, (0.92, 0.96, 1.0), 95),
]

lights_dark = [
    add_studio_light('D_KeySculpt', (-440,  460, 520), (0, 25, 25), 400, 250, 3.6, (1.0, 0.94, 0.88), 68),
    add_studio_light('D_TopStrip',  (  20,  120, 720), (0, 20, 20), 640, 140, 2.4, (0.86, 0.94, 1.0), 58),
    add_studio_light('D_RimRight',  ( 540, -240, 340), (0, 10, 15), 220, 480, 5.2, (0.66, 0.86, 1.0), 55),
    add_studio_light('D_RimOrange', (-560, -240, 240), (0, -20, -10), 200, 420, 2.5, (1.0, 0.82, 0.65), 60),
    add_studio_light('D_LowBounce', ( 320,  520,  90), (0, 20, -15), 320, 200, 0.55, (0.78, 0.88, 1.0), 80),
]


def set_studio_mood(mode):
    is_dark = (mode == 'dark')
    cyc_obj.data.materials[0] = mat_cyc_dark if is_dark else mat_cyc_light
    for l in lights_light:
        l.hide_render = is_dark
        l.hide_viewport = is_dark
    for l in lights_dark:
        l.hide_render = not is_dark
        l.hide_viewport = not is_dark
    w = S.world.node_tree.nodes['Background']
    if is_dark:
        w.inputs[0].default_value = (0.010, 0.015, 0.024, 1.0)
        w.inputs[1].default_value = 0.12
        S.view_settings.look = 'AgX - High Contrast'
        S.view_settings.exposure = -0.15
    else:
        w.inputs[0].default_value = (0.78, 0.83, 0.90, 1.0)
        w.inputs[1].default_value = 0.36
        S.view_settings.look = 'AgX - Medium High Contrast'
        S.view_settings.exposure = -0.05


# ----------------------------------------------------------------------
# 3. CYCLES OPTIX HIGH-QUALITY PRODUCT PHOTOGRAPHY RENDERING
# ----------------------------------------------------------------------
S.render.engine = 'CYCLES'
S.cycles.samples = 128
S.cycles.use_adaptive_sampling = True
S.cycles.adaptive_threshold = 0.012
S.cycles.use_denoising = True
S.cycles.max_bounces = 8
S.cycles.diffuse_bounces = 3
S.cycles.glossy_bounces = 4
S.cycles.transmission_bounces = 4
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
S.render.film_transparent = False
S.render.image_settings.file_format = 'PNG'
S.render.image_settings.color_mode = 'RGB'
S.render.resolution_x = 2400
S.render.resolution_y = 1600
S.render.resolution_percentage = 100

cam_d = bpy.data.cameras.new('PBR_Camera')
cam_d.type = 'PERSP'
cam_d.sensor_width = 36.0
cam_d.clip_start = 1.0
cam_d.clip_end = 15000.0
cam_o = bpy.data.objects.new('PBR_Camera', cam_d)
scol.objects.link(cam_o)
S.camera = cam_o


def render_pbr_shot(fname, mood, cam_pos, target, lens_mm, fstop=None, focus_pt=None):
    set_studio_mood(mood)
    cam_d.lens = lens_mm
    cam_o.location = V(cam_pos)
    direction = V(target) - V(cam_pos)
    cam_o.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
    if fstop is not None:
        cam_d.dof.use_dof = True
        cam_d.dof.aperture_fstop = fstop
        fp = V(focus_pt) if focus_pt is not None else V(target)
        cam_d.dof.focus_distance = (fp - V(cam_pos)).length
    else:
        cam_d.dof.use_dof = False
    S.render.filepath = str(out_dir / fname)
    bpy.context.view_layer.update()
    bpy.ops.render.render(write_still=True)
    print('RENDERED_PBR:', S.render.filepath, flush=True)


# Shot 1: Bright Nordic Studio — Full Uncropped Front-Right 3/4 Product Launch Hero (56 mm lens, f/8)
render_pbr_shot(
    '2026-12-14_v3_pbr_studio_light_hero.png', 'light',
    cam_pos=(500, 680, 305), target=(0, 4, 14),
    lens_mm=56.0, fstop=8.0, focus_pt=(5, 78, 46)
)

# Shot 2: Dark Titanium Flagship Studio — Dramatic Full Uncropped Front-Right 3/4 Hero (56 mm lens, f/7.1)
render_pbr_shot(
    '2026-12-14_v3_pbr_studio_dark_hero.png', 'dark',
    cam_pos=(490, 660, 275), target=(0, 4, 14),
    lens_mm=56.0, fstop=7.1, focus_pt=(5, 78, 46)
)

# Shot 3: Operator Side Rear-Right 3/4 Product Shot — Bright Studio Full Frame (54 mm lens, f/8)
render_pbr_shot(
    '2026-12-14_v3_pbr_operator_back_3q.png', 'light',
    cam_pos=(455, -675, 265), target=(0, -18, 10),
    lens_mm=54.0, fstop=8.0, focus_pt=(10, -82, 10)
)

# Shot 4: Macro Close-Up — CNC 6061-T6 Sensor Bridge + Airy Smoked Dome + 6mm AR Lens (82 mm macro, f/4.8)
render_pbr_shot(
    '2026-12-14_v3_pbr_macro_cnc_bridge.png', 'light',
    cam_pos=(225, 345, 175), target=(2, 58, 40),
    lens_mm=82.0, fstop=4.8, focus_pt=(12, 74, 42)
)

# Save separate PBR studio .blend (leaving original slam_collector_v3.blend untouched!)
set_studio_mood('light')
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(blend_out), compress=True)
print('SAVED_PBR_BLEND:', blend_out, flush=True)
