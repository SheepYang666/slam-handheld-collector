"""
Phase 2 / v3 Blender Assembly, Full Pairwise BVH Zero-Clipping Audit,
504,873-Ray FOV Overlap Audit, 39-Tool-Access Check & Cycles Rendering
"""
import bpy, bmesh, numpy as np, math, json, sys, itertools, pathlib, os
from mathutils import Vector as V, Matrix as M
from mathutils.bvhtree import BVHTree

bpy.ops.wm.read_factory_settings(use_empty=True)
S = bpy.context.scene
S.unit_settings.system = 'METRIC'
S.unit_settings.scale_length = 0.001

D = pathlib.Path(__file__).resolve().parents[2]
cad = D / '05_cad_manufacturing/v3'
imgs = D / '06_renders_and_media/v3'
docs = D / '07_docs_and_specs'
imgs.mkdir(parents=True, exist_ok=True)
prefix = '2026-12-14_v3_'

B = json.loads((cad / 'bridge_dimensions.json').read_text())
cfg = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []

cols = {}
def col(g):
    if g not in cols:
        c = bpy.data.collections.new(g)
        S.collection.children.link(c)
        cols[g] = c
    return cols[g]


def mat(name, c, metal=0, rough=0.36):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.diffuse_color = (*c, 1)
    p = m.node_tree.nodes.get('Principled BSDF')
    p.inputs['Base Color'].default_value = (*c, 1)
    p.inputs['Metallic'].default_value = metal
    p.inputs['Roughness'].default_value = rough
    return m


mats = {k: mat(k, c, mt, r) for k, c, mt, r in [
    ('ink', (0.028, 0.039, 0.055), 0.40, 0.31),
    ('steel', (0.24, 0.29, 0.34), 0.75, 0.31),
    ('al', (0.52, 0.59, 0.67), 0.76, 0.24),
    ('teal', (0.008, 0.37, 0.38), 0.30, 0.27),
    ('poly', (0.50, 0.57, 0.62), 0.25, 0.30),
    ('orange', (1.0, 0.225, 0.028), 0.34, 0.26),
    ('red', (0.85, 0.025, 0.012), 0.45, 0.24),
    ('white', (0.88, 0.90, 0.90), 0.0, 0.29),
    ('lime', (0.12, 1.0, 0.29), 0.0, 0.19),
    ('deck', (0.060, 0.086, 0.118), 0.58, 0.31),
    ('rubber', (0.016, 0.022, 0.031), 0.0, 0.48),
    ('rib', (0.045, 0.054, 0.060), 0.46, 0.30),
    ('pcb', (0.014, 0.12, 0.10), 0.26, 0.36),
    ('brass', (0.70, 0.39, 0.09), 0.66, 0.25),
    ('glass', (0.005, 0.042, 0.084), 0.59, 0.099),
    ('dome', (0.012, 0.026, 0.057), 0.60, 0.135),
    ('ui', (0.013, 0.085, 0.13), 0.20, 0.26),
    ('studio', (0.60, 0.67, 0.73), 0.0, 0.80),
    ('shell', (0.18, 0.23, 0.28), 0.62, 0.25),
]}


def emission(m, color, strength):
    p = m.node_tree.nodes['Principled BSDF']
    p.inputs['Emission Color'].default_value = (*color, 1)
    p.inputs['Emission Strength'].default_value = strength


emission(mats['lime'], (0.18, 1.0, 0.32), 1.7)

# Tangent-space ribbing on focus ring
n = mats['rib'].node_tree
tex = n.nodes.new('ShaderNodeTexWave')
tex.inputs['Scale'].default_value = 23
tex.wave_type = 'RINGS'
tex.rings_direction = 'Y'
bump = n.nodes.new('ShaderNodeBump')
bump.inputs['Strength'].default_value = 0.5
bump.inputs['Distance'].default_value = 0.45
n.links.new(tex.outputs['Fac'], bump.inputs['Height'])
n.links.new(bump.outputs[0], n.nodes['Principled BSDF'].inputs['Normal'])

O = {}
items = {}
tr = {}


def part(name, g, style, grams, cog, v, f):
    assert name not in O, name
    me = bpy.data.meshes.new(name)
    me.from_pydata(v, [], f)
    me.update()
    o = bpy.data.objects.new(name, me)
    col(g).objects.link(o)
    o.data.materials.append(mats[style])
    o['grams'] = grams
    o['module'] = g
    me.set_sharp_from_angle(angle=0.48)
    me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), dtype=bool))
    O[name] = o
    items[name] = dict(module=g, mass_g=round(grams, 4), cog_mm=list(cog), triangles=len(f))
    va = np.array(v, dtype=float)
    fa = np.array(f, dtype=np.int32)
    tr[name] = (va, fa, va.min(0), va.max(0))
    return o


for p in json.loads((cad / 'modules.json').read_text()):
    part(p['id'], p['group'], p['mat'], p['grams'], p['cog'], p['v'], p['f'])


def glb(path, name, g, style, grams, coord, rot, cog):
    prev = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(D / '03_converted_meshes' / path), merge_vertices=True)
    bpy.context.view_layer.update()
    imported = set(bpy.data.objects) - prev
    verts = []
    faces = []
    k = 0
    for o in sorted(imported, key=lambda a: a.name):
        if o.type != 'MESH':
            continue
        me = o.data
        v = np.empty(3 * len(me.vertices), dtype='f')
        me.vertices.foreach_get('co', v)
        tf = np.asarray(o.matrix_world)
        v = ((v.reshape(-1, 3) @ tf[:3, :3].T + tf[:3, 3])) @ np.asarray(rot).T + coord
        me.calc_loop_triangles()
        f = np.empty(len(me.loop_triangles) * 3, dtype=np.int32)
        me.loop_triangles.foreach_get('vertices', f)
        verts.append(v)
        faces.append(f.reshape(-1, 3) + k)
        k += len(v)
    for o in imported:
        bpy.data.objects.remove(o, do_unlink=True)
    v = np.concatenate(verts)
    f = np.concatenate(faces)
    print(name, v.min(0), v.max(0), len(f), flush=True)
    o = part(name, g, style, grams, cog, v.tolist(), f.tolist())
    if name == 'airy':
        o.data.materials.append(mats['dome'])
        o.data.materials.append(mats['ink'])
        h = (v[:, 1] + v[:, 2] - 128) / math.sqrt(2)
        h = h[f].mean(axis=1)
        o.data.polygons.foreach_set('material_index', np.where(h > 38.135, 1, np.where(h < 2, 2, 0)).astype(np.int32))
    if name == 'sync_v4':
        o.data.materials.append(mats['steel'])
        o.data.materials.append(mats['ink'])
        h = v[f, 2].mean(axis=1)
        o.data.polygons.foreach_set('material_index', np.where(h > 13, 1, np.where(h > 11.6, 2, 0)).astype(np.int32))


def rx(a):
    return M.Rotation(math.radians(a), 3, 'X')


glb('sensors/camera_hikrobot_mv_cs020.glb', 'camera', 'bridge', 'ink', 80, [25, 54, 39], M.Identity(3), [25, 46, 39])
glb('sensors/lidar_robosense_airy.glb', 'airy', 'bridge', 'shell', 230, [-25, 80.004477, 48.004477], rx(-45) @ M.Rotation(math.pi, 3, 'Z'), [-25, 100, 68])
glb('sensors/sync_simplesensorsync_v4.glb', 'sync_v4', 'sync', 'pcb', 45, [20, -64, 10], rx(-90), [60, -38, 15])
glb('components/cnc_lidar_camera_bridge_v3.glb', 'cnc', 'bridge', 'al', B['mass_g'], [-25, 80, 0], rx(-90), np.array(B['centroid']) + [-25, 80, 0])

# ----------------------------------------------------------------------
# FULL PAIRWISE WORLD-SPACE BVH ZERO-CLIPPING AUDIT
# ----------------------------------------------------------------------
eps = 0.002
trees = {}


def tree(n):
    if n not in trees:
        v, f, *_ = tr[n]
        trees[n] = BVHTree.FromPolygons(v.tolist(), f.tolist(), all_triangles=True, epsilon=0.0)
    return trees[n]


def crossing(a, b, pairs):
    if not pairs:
        return []
    i, j = np.array(pairs).T
    A = tr[a][0][tr[a][1][i]]
    B_arr = tr[b][0][tr[b][1][j]]

    def sides(x, y):
        n_v = np.cross(x[:, 1] - x[:, 0], x[:, 2] - x[:, 0])
        n_v /= np.maximum(np.linalg.norm(n_v, axis=1)[:, None], 1e-14)
        d = ((y - x[:, 0, None, :]) * n_v[:, None, :]).sum(2)
        return (d.min(1) < -eps) & (d.max(1) > eps)

    r = sides(A, B_arr) & sides(B_arr, A)

    def chord(x, y, d_v):
        n_v = np.cross(y[1] - y[0], y[2] - y[0])
        n_v /= np.linalg.norm(n_v)
        h = (x - y[0]) @ n_v
        a_l = []
        for k in range(3):
            if h[k] * h[k - 1] <= 0 and h[k] != h[k - 1]:
                a_l.append(((h[k] * x[k - 1] - h[k - 1] * x[k]) / (h[k] - h[k - 1])) @ d_v)
        return min(a_l), max(a_l)

    hits = []
    for k in np.flatnonzero(r):
        x, y = A[k], B_arr[k]
        d_v = np.cross(np.cross(x[1] - x[0], x[2] - x[0]), np.cross(y[1] - y[0], y[2] - y[0]))
        dn = np.linalg.norm(d_v)
        if dn < 1e-12:
            continue
        d_v /= dn
        l, h = chord(x, y, d_v)
        m, nn = chord(y, x, d_v)
        if min(h, nn) - max(l, m) > eps:
            if not hits:
                print('INTERSECT', a, b, flush=True)
            hits.append(k)
    return hits


def contains(a, b):
    v = tr[a][0]
    lo, hi = tr[b][2:]
    idx = np.where(((v > lo + eps) & (v < hi - eps)).all(1))[0]
    if len(idx) == 0:
        return False
    for i in idx[::max(1, len(idx) // 50)]:
        p = V(v[i])
        if tree(b).find_nearest(p, eps)[0] is not None:
            continue
        inside = True
        for u in [(1, 0.213, 0.371), (-0.23, -1, 0.37), (0.19, 0.331, -1)]:
            d = V(u).normalized()
            q = p
            num = 0
            for _ in range(90):
                h = tree(b).ray_cast(q, d)
                if h[0] is None:
                    break
                num += 1
                q = h[0] + d * 0.00035
            if num % 2 == 0:
                inside = False
                break
        if inside:
            return list(p)
    return False


def pairtest(a, b):
    v, f, l, h = tr[a]
    w, k, m, n = tr[b]
    ov = np.minimum(h, n) - np.maximum(l, m)
    if ov.min() < -eps:
        return 'separate', 0, None
    if ov.min() <= eps:
        return 'boundary_only', 0, None
    pairs = tree(a).overlap(tree(b))
    hits = crossing(a, b, pairs)
    if hits:
        i, j = pairs[hits[0]]
        return 'crossing', len(pairs), [len(hits), v[f[i]].mean(0).tolist(), w[k[j]].mean(0).tolist()]
    pin = contains(a, b) or contains(b, a)
    if pin:
        return 'inside', len(pairs), pin
    return ('contact' if pairs else 'clear'), len(pairs), None


auditfile = docs / (prefix + 'collision_and_fov_audit.json')


def runaudit():
    bad = []
    pairs = []
    for a, b in itertools.combinations(O, 2):
        r, k, e = pairtest(a, b)
        pairs.append([a, b, r, k])
        if e:
            bad.append([a, b, r, e])
            print('CLIP', a, b, r, e, flush=True)
    total = sum(i['mass_g'] for i in items.values())
    cg = sum(np.array(i['cog_mm']) * i['mass_g'] for i in items.values()) / total
    low = np.min([t[2] for t in tr.values()], 0)
    high = np.max([t[3] for t in tr.values()], 0)
    by_mod = {}
    for nm, meta in items.items():
        by_mod[meta['module']] = round(by_mod.get(meta['module'], 0.0) + meta['mass_g'], 2)
    result = dict(
        coordinates='deck top, +X operator right, +Y forward, +Z up, mm',
        parts=items, count=len(O), pair_count=len(pairs),
        illegal_count=len(bad), illegal=bad, mesh_epsilon_mm=eps,
        method='Assembly-level rigid items. World AABB rejection / triangle BVH mutual plane straddles / three-ray containment probes, threaded cores, coincident seats allowed. OEM internal shells treated as a single purchased part.',
        envelope_mm=list(high - low), min_mm=list(low), max_mm=list(high),
        mass_g=round(total, 2), mass_by_module_g=by_mod, cog_mm=list(cg),
        pair_fields=['a', 'b', 'classification', 'bvh_candidates'], pairs=pairs
    )
    print('RESULT', len(O), len(pairs), 'illegal=', len(bad), 'mass_g=', round(total, 2), 'cog=', [round(x, 2) for x in cg], 'env=', [round(x, 2) for x in (high - low)], flush=True)
    print('BY_MODULE:', by_mod, flush=True)
    return result


def optics():
    n = np.array([0, 1, 1]) / math.sqrt(2)
    L = np.array([-25, 80.004477, 48.004477]) + 45.32 * n
    C = np.array([25, 102.91, 39])
    tx, ty = np.array([1624, 1240]) * 0.0045 / 12
    lidar = {}
    cam = {}
    for name, (v, f, l, h) in tr.items():
        if name != 'airy':
            lidar[name] = float(((L - v) @ n).min())
        if not (name.startswith('focus_') or name in ('objective_rim', 'front_glass', 'camera')):
            x, y, z = (v - C).T
            planes = [-y] + [(a - y * b) / math.hypot(1, b) for a, b in [(x, tx), (-x, tx), (z, ty), (-z, ty)]]
            cam[name] = float(np.maximum.reduce([d[f].min(axis=1) for d in planes]).min())
    print('plane margins', sorted(lidar.items(), key=lambda x: x[1])[:5], sorted(cam.items(), key=lambda x: x[1])[:5], flush=True)
    u, v = np.meshgrid(np.linspace(-tx, tx, 813), np.linspace(-ty, ty, 621))
    points = np.stack((u.ravel(), np.ones(u.size), v.ravel()), axis=1)
    norm = np.linalg.norm(points, axis=1)
    ray = points / norm[:, None]
    wt = 1 / norm ** 3
    sweep = {}
    for ang in [-5, -3, 0, 3, 5]:
        proj = (ray @ np.asarray(rx(ang)).T) @ n
        sweep[ang] = {}
        for depth in [0, 500, 1000, 2000]:
            d = proj if not depth else proj * depth + (C - L) @ n
            sweep[ang][str(depth) if depth else 'infinity'] = dict(
                solid_angle_percent=100 * float(wt[d >= 0].sum() / wt.sum()),
                pixel_percent=100 * float((d >= 0).mean()),
                min_dot_or_mm=float(d.min())
            )
    rad = math.hypot(6.64, 7.5)
    dn = (L - C) @ n
    trans = math.sqrt(np.linalg.norm(L - C) ** 2 - dn ** 2)
    return dict(
        airy_axial_mm=45.32, airy_transverse_radius_mm=rad,
        baseline_radial_bounds_mm=[math.hypot(dn, trans - rad), math.hypot(dn, trans + rad)],
        camera_principal_assumption_mm=list(C), lidar_reference_assumption_mm=list(L),
        baseline_mm=float(np.linalg.norm(L - C)), image=[1624, 1240], focal_mm=6, pixel_um=4.5,
        hv_deg=list(np.degrees(2 * np.arctan([tx, ty]))), pitch_deg=0, ray_count=len(ray),
        overlap_vs_pitch_deg=sweep,
        method='3D pinhole rays at Euclidean range mm. Far is unit vector dot. Margins use mesh separating planes in mm. Airy full continuous hemisphere, does not imply per-frame or per-pixel returns.',
        lidar_clearance_mm=lidar, camera_clearance_mm=cam
    )


def toolsweep():
    order = ['deck', 'handles', 'bridge', 'battery', 'compute', 'sync', 'cover', 'display']
    report = {}
    for name, o in list(O.items()):
        if not any(t in name for t in ['m2_', 'm3_', 'm4_', 'hanger_top', 'hanger_bottom']):
            continue
        g = items[name]['module']
        down = name.startswith(('camera_m', 'deck_m', 'hanger_bottom', 'stand_m'))
        d = np.array([0.0, 0.0, -1.0 if down else 1.0])
        if name.startswith('airy_m'):
            d = np.array([0.0, -1.0, -1.0]) / math.sqrt(2)
        v = tr[name][0]
        c = np.array(items[name]['cog_mm'])
        p = c + ((v @ d).max() - c @ d + 0.03) * d
        r = 0.91 if 'm2' in name else (1.51 if 'm3' in name else 1.8)
        a = np.array([1.0, 0.0, 0.0])
        b = np.cross(d, a)
        vv = [p + d * h + r * (a * math.cos(q * math.pi / 16) + b * math.sin(q * math.pi / 16)) for h in [0, 180] for q in range(32)]
        ff = [t for i in range(32) for t in [(i, (i + 1) % 32, 32 + i), (32 + i, (i + 1) % 32, 32 + (i + 1) % 32)]]
        ff += [(k, i + k, i + k + 1) for i in range(1, 31) for k in (0, 32)]
        vv = np.array(vv)
        tr['_tool'] = (vv, np.array(ff), vv.min(0), vv.max(0))
        trees.pop('_tool', None)
        hits = []
        for target in O:
            g2 = items[target]['module']
            if name == target or order.index(g2) > order.index(g):
                continue
            if name.startswith(('camera_m', 'airy_m')) and g2 != 'bridge':
                continue
            if target in ('trigger_elbow', 'usb3_elbow', 'airy_backshell', 'lidar_service_loop', 'usb_bend', 'pwm_bend') and g in ('battery', 'bridge'):
                continue
            if pairtest('_tool', target)[2]:
                hits.append(target)
        tr.pop('_tool')
        if hits:
            print('KEY_BLOCKED', name, hits, flush=True)
        report[name] = dict(shank_radius=r, dir=list(d), blocked=hits)
    return dict(order=order, connectors='Fit sensor plugs after cassette screws, before canopy.', stroke_mm=180, checks=report)


if 'reuse' in cfg:
    res = json.loads(auditfile.read_text())
else:
    res = runaudit()
    res['fov'] = optics()
    res['tools'] = toolsweep()
    res['stability'] = dict(
        table_z=-119, feet_centres=[[-132, 0], [132, 0]],
        fore_aft_margin_mm=28 - abs(res['cog_mm'][1]),
        static_tilt_estimate_deg=math.degrees(math.atan2(28 - abs(res['cog_mm'][1]), res['cog_mm'][2] + 119))
    )
    res['limitations'] = [
        'Pinhole entrance pupil assumed 10 mm behind glass. Airy Appendix E optical center height 45.32, orbit bound sqrt(6.64^2+7.5^2).',
        'FOV result is geometric only, excludes scan timing, discrete beams, reflectivity and scene occlusion.',
        'Tool check uses straight keys at assembly stage. Elbows are reserve geometry, not a fully routed harness. CAD/mesh uncertainty, assumed masses and hardware tolerances need bench validation.'
    ]
    auditfile.write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding='utf-8')
    blocked_keys = [k for k, v in res['tools']['checks'].items() if v['blocked']]
    if res['illegal_count'] or blocked_keys or min(res['fov']['lidar_clearance_mm'].values()) < 0 or min(res['fov']['camera_clearance_mm'].values()) < 0:
        raise ValueError(f"AUDIT FAILED: illegal={res['illegal_count']}, blocked_keys={blocked_keys}")

if 'audit' in cfg:
    sys.exit(0)

# UI artwork & decals packed cleanly
screen = O['active_10_1'].data
uv = screen.uv_layers.new(name='lcd')
for loop in screen.loops:
    p = rx(35) @ (screen.vertices[loop.vertex_index].co - V((0, -114, 8)))
    uv.data[loop.index].uv = ((p.x + 109) / 218, (p.z - 7.5) / 137)
n = mats['ui'].node_tree
image = n.nodes.new('ShaderNodeTexImage')
image.image = bpy.data.images.load(str(pathlib.Path(__file__).with_name('display_ui.png')))
image.image.pack()
p = n.nodes['Principled BSDF']
for k in ['Base Color', 'Emission Color']:
    n.links.new(image.outputs[0], p.inputs[k])
p.inputs['Emission Strength'].default_value = 0.47
p.inputs['Roughness'].default_value = 0.39
p.inputs['Specular IOR Level'].default_value = 0.045

for name, label in [('battery_pack', 'battery_label'), ('monitor', 'rear_mark')]:
    me = O[name].data
    material = mat(label, (0.022, 0.031, 0.044), 0.16, 0.41)
    me.materials.append(material)
    n = material.node_tree
    image = n.nodes.new('ShaderNodeTexImage')
    image.image = bpy.data.images.load(str(pathlib.Path(__file__).with_name(label + '.png')))
    image.image.pack()
    n.links.new(image.outputs[0], n.nodes['Principled BSDF'].inputs['Base Color'])
    uv = me.uv_layers.new(name=label)
    for face in me.polygons:
        if face.normal.y > 0.78:
            face.material_index = 1
            for idx in face.loop_indices:
                p = me.vertices[me.loops[idx].vertex_index].co
                uv.data[idx].uv = (0.5 - p.x / 47, (p.z + 104) / 83) if name == 'battery_pack' else (0.5 - p.x / 230, (rx(35) @ (p - V((0, -114, 8)))).z / 152)

S.render.engine = 'CYCLES'
S.cycles.samples = 36
S.cycles.tile_size = 4096
S.cycles.use_denoising = True
S.cycles.max_bounces = 5
S.cycles.diffuse_bounces = 2
pref = bpy.context.preferences.addons['cycles'].preferences
try:
    pref.compute_device_type = 'OPTIX'
    pref.refresh_devices()
    for dev in pref.devices:
        dev.use = (dev.type == 'OPTIX')
    if any(d.use for d in pref.devices):
        S.cycles.device = 'GPU'
        S.cycles.denoiser = 'OPTIX'
except Exception as e:
    print(e)

S.view_settings.view_transform = 'AgX'
S.view_settings.look = 'AgX - Medium High Contrast'
S.world = bpy.data.worlds.new('Studio')
S.world.use_nodes = True
w = S.world.node_tree.nodes['Background']
w.inputs[0].default_value = (0.68, 0.78, 0.95, 1)
w.inputs[1].default_value = 0.44


def area(name, pos, size, power, rgb):
    data = bpy.data.lights.new(name, 'AREA')
    data.energy = power * 1e6
    data.shape = 'DISK'
    data.size = size
    data.color = rgb
    o = bpy.data.objects.new(name, data)
    col('studio').objects.link(o)
    o.location = pos
    o.rotation_euler = (-V(pos)).to_track_quat('-Z', 'Y').to_euler()


area('Softbox', (-320, 310, 540), 420, 5.2, (1, 0.93, 0.85))
area('Key', (380, 220, 360), 310, 3.2, (0.78, 0.89, 1))
area('Strip', (-90, -410, 360), 270, 5.0, (0.86, 0.94, 1))
area('Fill', (210, -490, 50), 320, 1.4, (0.72, 0.86, 1))

floor = bpy.data.meshes.new('floor')
floor.from_pydata([(-3500, -3500, -119), (3500, -3500, -119), (3500, 3500, -119), (-3500, 3500, -119)], [], [(0, 1, 2, 3)])
ground = bpy.data.objects.new('floor', floor)
col('studio').objects.link(ground)
floor.materials.append(mats['studio'])

cam = bpy.data.cameras.new('Studio camera')
ca = bpy.data.objects.new('Review camera', cam)
col('studio').objects.link(ca)
S.camera = ca
cam.type = 'ORTHO'
cam.clip_end = 10000
cam.clip_start = 1
S.render.image_settings.file_format = 'PNG'
S.render.image_settings.color_mode = 'RGB'
S.render.resolution_percentage = 100

vectors = {
    'hero_front_3q': (0.72, 1.0, 0.48),
    'hero_operator_3q': (0.66, -1.0, 0.37),
    'ortho_side_fov_overlap': (1.0, 0.0, 0.0),
    'ortho_front': (0.0, 1.0, 0.0),
    'ortho_top': (0.0, 0.0, 1.0),
    'exploded_assembly': (0.64, 1.0, 0.62),
}
explode = {
    'display': (70, -95, 195),
    'bridge': (-85, 145, 153),
    'handles': (0, 0, -86),
    'deck': (0, 0, 0),
    'battery': (0, 0, -175),
    'compute': (-18, -12, 94),
    'sync': (45, 0, 80),
    'cover': (-125, -15, 222),
}


def setup(view):
    isex = view.startswith('exploded')
    istop = view == 'ortho_top'
    hero = view.startswith('hero')
    ground.hide_render = not hero
    S.render.film_transparent = not hero
    S.render.image_settings.color_mode = 'RGB' if hero else 'RGBA'
    for name, o in O.items():
        o.location = explode[items[name]['module']] if isex else (0, 0, 0)
    eye = V(vectors[view]).normalized()
    q = eye.to_track_quat('Z', 'Y') if not istop else M.Identity(3).to_quaternion()
    ca.rotation_euler = q.to_euler()
    A = np.asarray(q.to_matrix())
    bounds = []
    anchors = {}
    for name, o in O.items():
        xy = (tr[name][0] + tuple(o.location)) @ A
        bounds.append(xy.min(0))
        bounds.append(xy.max(0))
        anchors[name] = list((np.array(items[name]['cog_mm']) + tuple(o.location)) @ A)
    l = np.min(bounds, 0)
    h = np.max(bounds, 0)
    center = (l + h) * 0.5
    width, height = (2100, 1560) if not isex else (2200, 2400)
    scale = max(h[0] - l[0], (h[1] - l[1]) * width / height) * (1.19 if hero else 1.15)
    if view.startswith('ortho_side'):
        scale = 525
        center[0] = -5
    ca.location = q @ V(center) + eye * 1100
    cam.ortho_scale = scale * max(1, height / width)
    S.render.resolution_x = width
    S.render.resolution_y = height
    if 'proof' in cfg:
        S.render.resolution_percentage = 45
        S.cycles.samples = 8
    def proj(a):
        return [width / 2 + (a[0] - center[0]) * width / scale, height / 2 - (a[1] - center[1]) * width / scale]
    (cad / (view + '_view.json')).write_text(json.dumps(dict(width=width, height=height, scale=scale, origin=proj([0, 0]), anchors={k: proj(a) for k, a in anchors.items()})))
    S.render.filepath = str((imgs if hero else cad) / (prefix + view + '.png'))
    bpy.context.view_layer.update()


for o in bpy.data.objects:
    o.select_set(False)
setup('hero_front_3q')
for screen_area in bpy.context.screen.areas:
    if screen_area.type == 'VIEW_3D':
        space = screen_area.spaces.active
        space.clip_end = 20000
        space.clip_start = 0.1
        space.region_3d.view_distance = 570
        space.region_3d.view_rotation = ca.rotation_euler.to_quaternion()
        space.overlay.show_overlays = False
        space.shading.color_type = 'MATERIAL'

if 'save' in cfg:
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(pathlib.Path(__file__).with_name('slam_collector_v3.blend')), compress=True)
for view in vectors:
    if 'all' not in cfg and view not in cfg:
        continue
    setup(view)
    bpy.ops.render.render(write_still=True)
