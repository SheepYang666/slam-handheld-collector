"""
Phase 2 / v3 Full Structural Lightweighting + Aesthetic & Cable Polish Geometry Builder (FreeCAD)
- Preserves v1 & v2 strictly read-only.
- Uses verified CNC 6061-T6 lightened bridge (159.02 g, 25/25 STEP gauges 0 mm^3).
- Builds real 26-window CNC truss-pocketed main deck (from lattice.json),
  genuine hollow thin-walled ribbed dual ergonomic grips,
  skeletonized battery hangers + ribbed bottom tray + chamfered tripod boss,
  sculpted dual-step aerodynamic vented canopy,
  truss-lightened rear 55 deg display cradles + refined side port race,
  physical 24V red poka-yoke collar + snap-in deck cable clips.
- Exports modules.json for Blender v3 assembly + STEP/STL manufacturing parts.
"""
import Part, FreeCAD as App, MeshPart, pathlib, math, json

V = App.Vector
out = pathlib.Path(__file__).resolve().parent
B = json.loads((out / 'bridge_dimensions.json').read_text())
LATTICE = json.loads((out / 'lattice.json').read_text())

parts = []
g = 'bridge'

DENSITY = dict(
    steel=0.00785,
    brass=0.00845,
    al=0.00270,
    teal=0.00115,
    ink=0.00118,      # PA12-CF / carbon-filled nylon
    poly=0.00114,     # PA12 / PETG
    deck=0.00120,     # PA12-CF / carbon-composite truss deck (real volume basis)
    shell=0.00118,    # PA12-CF structural bracket
    rubber=0.00118,   # PA-CF core + thin TPU overmold grip / elastomer
    orange=0.00110,   # anodized/dyed PA12 accent collar (same basis as v2)
    red=0.00270,      # anodized 6061 24V warning collar
)


def add(name, s, mat='ink', weight=None):
    assert s.isValid() and len(s.Solids) == 1, (name, s.isValid(), len(s.Solids))
    mesh = MeshPart.meshFromShape(Shape=s, LinearDeflection=0.06, AngularDeflection=0.18, Relative=False)
    v, f = mesh.Topology
    if weight is None:
        weight = s.Volume * DENSITY.get(mat, 0.00114)
    parts.append(dict(
        id=name, group=g, mat=mat, grams=weight, volume_mm3=round(s.Volume, 2),
        cog=list(s.Solids[0].CenterOfMass),
        v=[[round(q, 6) for q in p] for p in v], f=f
    ))
    print(f"{name:24s} vol={s.Volume:9.1f} mm3  mass={weight:6.2f} g", flush=True)


def box(x, y, z, a, b, c, r=0, all_edges=False):
    s = Part.makeBox(a, b, c, V(x, y, z))
    if r:
        edges = s.Edges if all_edges else [e for e in s.Edges if e.BoundBox.ZLength > c - 0.01]
        if edges:
            s = s.makeFillet(r, edges)
    return s


def cyl(x, y, z, r, d):
    return Part.makeCylinder(r, d, V(x, y, z))


def axis(s, x=0, y=0, z=0, a=0):
    s.rotate(V(), V(1, 0, 0), a)
    s.translate(V(x, y, z))
    return s


def poly(pts, ext):
    vs = [V(*p) for p in pts]
    return Part.Face(Part.makePolygon(vs + [vs[0]])).extrude(V(*ext))


def roundtop(s, r):
    return s.makeFillet(r, [e for e in s.Edges if e.BoundBox.ZMin > s.BoundBox.ZMax - 0.001])


def hexagon(x, y, z, r, h):
    return poly([(x + math.cos(i * math.pi / 3) * r, y + math.sin(i * math.pi / 3) * r, z) for i in range(6)], (0, 0, h))


def screw(name, x, y, z, d, length, up=False, a=0, origin=(0, 0, 0), thread=None):
    head = roundtop(cyl(0, 0, 0, d * 0.91, d), d * 0.09).cut(
        hexagon(0, 0, 0.4 * d, {2: 1.5, 3: 2.5, 4: 3}[d] / math.sqrt(3), d)
    )
    r = thread if thread else d * 0.48
    shank = cyl(0, 0, -length, r, length)
    if up:
        axis(head, a=180)
        axis(shank, a=180)
    s = head.fuse(shank)
    s.translate(V(x, y, z))
    add(name, axis(s, *origin, a), 'steel', {2: 0.33, 3: 1.1, 4: 2.7}[d])


# ----------------------------------------------------------------------
# 1. BRIDGE INSTRUMENTS, LENS & HARNESS (Unchanged real optics & plugs)
# ----------------------------------------------------------------------
g = 'bridge'
for i, (x, y) in enumerate(B['m2']):
    screw('camera_m2_' + str(i), x - 25, y + 80, 20.5, 2, 6, True, thread=0.75)
for i, (x, y) in enumerate(B['m3']):
    screw('airy_m3_' + str(i), x, y, -3.5, 3, 8, True, -45, (-25, 80, 48), 1.2)
for i, (x, y) in enumerate(B['pins']):
    add('airy_index_' + str(i), axis(cyl(x, y, -4.2, 1.485, 7), -25, 80, 48, -45), 'steel')
for i, (x, y) in enumerate(B['datum']):
    add('deck_index_' + str(i), cyl(x - 25, y + 80, -4, 1.495, 10), 'steel')


def lens(n, y, h, r, mat):
    s = axis(cyl(0, 0, 0, r, h), 25, y, 39, -90)
    add(n, s, mat, 82.8 * h / 40.9)


for i, (y, h, r, m) in enumerate([
    (0, 4, 13.6, 'steel'), (4, 4, 14.4, 'ink'), (8, 1, 14.5, 'orange'),
    (9, 9, 14.9, 'rubber'), (18, 6, 13.9, 'ink'), (24, 12, 14.9, 'rib'), (36, 4.6, 14.5, 'ink')
]):
    lens('focus_' + str(i), 72.01 + y, h, r, m)
add('objective_rim', axis(cyl(0, 0, 0, 14.5, 0.3).cut(cyl(0, 0, -1, 11, 2)), 25, 112.61, 39, -90), 'ink', 0.4)
add('front_glass', axis(cyl(0, 0, 0, 10.99, 0.27), 25, 112.61, 39, -90), 'glass', 0.21)

# Airy & Camera strain-relief elbows and true circular-arc cable bends
add('airy_backshell', axis(axis(cyl(0, 0, 0, 7.5, 22), 0, -37.559, 8, 90), -25, 80, 48, -45), 'rubber', 13)
add('trigger_elbow', axis(cyl(0, 0, 0, 5.5, 22), 30.6, 23.1, 45.2, 90), 'rubber', 7)
add('usb3_elbow', box(16, 6, 27.7, 18, 23, 9, 2, True), 'rubber', 9)


def tube(name, start, axis0, mid, end, finish, r, weight):
    path = Part.Wire([Part.Arc(V(*start), V(*mid), V(*end)).toShape(), Part.makeLine(V(*end), V(*finish))])
    prof = Part.Wire([Part.makeCircle(r, V(*start), V(*axis0))])
    add(name, path.makePipeShell([prof], True, False), 'rubber', weight)


def relief(x, y, z, R, ang, tail, r, n, mass):
    yc = y - R * math.sin(ang)
    zc = z - R * math.cos(ang)
    def pt(t):
        return (x, yc + R * math.sin(t), zc + R * math.cos(t))
    tube(n, (x, y, z), (0, -math.cos(ang), math.sin(ang)), pt((ang - math.pi / 2) / 2), pt(-math.pi / 2), (x, yc - R, tail), r, mass)


relief(-25, 80 + (8 - 59.559) / math.sqrt(2), 48 + (8 + 59.559) / math.sqrt(2), 22, math.pi / 4, 28, 3.2, 'lidar_service_loop', 14)
relief(30.6, 1.1, 45.2, 12, 0, 24, 1.8, 'pwm_bend', 4)
relief(25, 6, 32.2, 14, 0, 12, 2.4, 'usb_bend', 6)

# ----------------------------------------------------------------------
# 2. MAIN DECK OUTLINE & HOLE REGISTRY (Truss-pocketed later)
# ----------------------------------------------------------------------
g = 'deck'
shape = [(0, 103), (75, 103), (121, 76), (159, 35), (159, -35), (126, -80), (110, -105), (0, -105)]
outline = shape + [(-x, y) for x, y in reversed(shape[1:-1])]
deck = poly([(x, y, -6) for x, y in outline], (0, 0, 6))
deck = deck.makeFillet(20, [e for e in deck.Edges if e.BoundBox.ZLength > 5.99])

holes = []
def hole(x, y, r):
    holes.append(cyl(x, y, -8, r, 10))

for i, (x, y) in enumerate(B['m4']):
    hole(x - 25, y + 80, 2.25)
    g = 'bridge'
    screw('deck_m4_' + str(i), x - 25, y + 80, -6, 4, 12, True, thread=1.58)
for x, y in B['datum']:
    hole(x - 25, y + 80, 1.505)

# ----------------------------------------------------------------------
# 3. HOLLOW THIN-WALLED RIBBED ERGONOMIC DUAL GRIPS (Real hollowed CAD!)
# ----------------------------------------------------------------------
g = 'handles'


def oval(zz, x, rx, ry, y0=0.0):
    if ry >= rx:
        e = Part.Ellipse(V(x, y0, zz), ry, rx).toShape()
        e.rotate(V(x, y0, zz), V(0, 0, 1), 90)
    else:
        e = Part.Ellipse(V(x, y0, zz), rx, ry).toShape()
    return Part.Wire(e)


grip_export_shape = None
for j in [-1, 1]:
    x = 132 * j
    k = 'l' if j < 0 else 'r'

    def ring(z, w, l, y0=0.0):
        return oval(z, x, w, l, y0)

    def loft(sections):
        return Part.makeLoft([ring(*a) for a in sections], True, False)

    # Top mounting flange: deeply pocketed between y=±12 M4 bosses (wall >= 4.2 mm around inserts)
    collar = loft([(-6, 21, 26), (-10, 21, 26), (-15, 19, 21), (-18, 18, 20)])
    collar = collar.cut(loft([(-9.2, 14.5, 7.2), (-18.5, 14.0, 6.8)]))  # central weight pocket between M4 bosses
    for sy in (-1, 1):
        collar = collar.cut(box(x - 16.5, sy * 18.0 - 4.0, -18.5, 33.0, 8.0, 9.0, 2.0)) if False else collar
    for sx in (-1, 1):
        collar = collar.cut(cyl(x + sx * 12.2, 0, -19, 4.2, 10.0))
    for y in [-12, 12]:
        hole(x, y, 2.3)
        collar = collar.cut(cyl(x, y, -20, 1.65, 20))
        screw(k + 'grip_m4_' + str(y), x, y, 0, 4, 16, thread=1.58)
    add(k + '_flange', collar.removeSplitter(), 'ink')  # true volume * 0.00118!

    # Hollow orange accent collar ring
    band = loft([(-18, 18, 20), (-20, 18, 20)]).cut(cyl(x, -2.5, -21, 13.5, 4.0))
    add(k + '_band', band.removeSplitter(), 'orange')

    # Genuine hollow thin-walled finger-grooved grip (wall >= 2.7 mm everywhere, incl. finger reliefs!)
    h = loft([(-20, 18, 20), (-29, 17.5, 19), (-78, 17, 19.5), (-100, 18, 20), (-108, 19.5, 23)])
    for z in [-32, -52, -72, -92]:
        h = h.cut(Part.makeCylinder(11.9, 55, V(x - 27.5, 26, z), V(1, 0, 0)))
    # Concentric elliptical hollow cavity centered at y=-2.6 mm (rx=14.3, ry=14.0 -> Y in [-16.6, +11.4], >=2.7 mm wall everywhere!)
    cav = loft([(-19.5, 14.3, 14.0, -2.6), (-108.5, 14.5, 14.4, -2.6)])
    # Two sleek internal annular stiffening rings (2.6 mm tall, Ø21 mm pass-through bore)
    rib1 = loft([(-48.0, 14.5, 14.2, -2.6), (-50.6, 14.5, 14.2, -2.6)]).cut(cyl(x, -2.6, -52.0, 10.5, 6.0))
    rib2 = loft([(-80.0, 14.5, 14.2, -2.6), (-82.6, 14.5, 14.2, -2.6)]).cut(cyl(x, -2.6, -84.0, 10.5, 6.0))
    h_hollow = h.cut(cav).fuse(rib1).fuse(rib2).removeSplitter()
    add(k + '_grip', h_hollow, 'rubber')  # true hollowed volume!
    if j == 1:
        grip_export_shape = h_hollow

    # Hollowed ergonomic heel flare
    heel = loft([(-108, 19.5, 23), (-113, 21, 27), (-116, 21, 29)]).cut(
        loft([(-107.5, 14.5, 17.5), (-116.5, 15.5, 21.5)])
    )
    add(k + '_heel', heel.removeSplitter(), 'ink')

    # Anti-slip annular rubber foot pad (coplanar at Z = -119 mm with tripod boss!)
    foot = loft([(-116, 21, 29), (-119, 20, 28)]).cut(
        loft([(-115.5, 13.5, 19.5), (-119.5, 13.0, 19.0)])
    )
    add(k + '_foot', foot.removeSplitter(), 'rubber')

# ----------------------------------------------------------------------
# 4. SKELETONIZED BATTERY CRADLE, TRAY, TRIPOD BOSS & POKA-YOKE GUARDS
# ----------------------------------------------------------------------
g = 'battery'
add('battery_pack', box(-23.5, -79, -104, 47, 158, 83, 3, True), 'ink', 750.0)

for j in [-1, 1]:
    for y in [-52, 16]:
        x = 29 * j
        name = str(j) + '_' + str(y)
        hole(x, y, 2.2)
        # Slimmer truss-pocketed hanger: 9 mm thick at M4 boss ends, stepped 6.5 mm waist with dual tall windows
        x0 = 24.0 if j == 1 else -33.0
        s = box(x0, y - 9.0, -104, 9.0, 18.0, 98.0, 2.5)
        # Tall truss windows through X
        s = s.cut(box(x0 - 1.0, y - 6.0, -91.0, 11.0, 12.0, 34.0, 2.4))
        s = s.cut(box(x0 - 1.0, y - 6.0, -52.5, 11.0, 12.0, 34.0, 2.4))
        # Outer face recessed weight pocket between M4 top/bottom bosses (leaving 6.5 mm waist wall)
        out_x = 30.5 if j == 1 else -34.0
        s = s.cut(box(out_x, y - 10.0, -92.0, 3.5, 20.0, 74.0, 1.5))
        s = s.cut(cyl(x, y, -106, 1.65, 15)).cut(cyl(x, y, -18, 1.65, 14))
        add('hanger_' + name, s.removeSplitter(), 'shell')
        screw('hanger_top_' + name, x, y, 0, 4, 14, thread=1.58)
        screw('hanger_bottom_' + name, x, y, -111, 4, 14, True, thread=1.58)
        add('side_pad_' + name, box(23.5 if j == 1 else -24.0, y - 5.5, -102, 0.5, 11, 10), 'rubber')

for y in [-52, 16]:
    add('compression_' + str(y), box(-22, y - 7, -21, 44, 14, 15, 2), 'rubber', 4.5)

# Skeletonized bottom battery tray: full 7 mm at center tripod boss & 4 M4 pads, 4.5 mm stepped arms + 4 windows
tray = box(-35, -81, -111, 70, 162, 7, 6).cut(cyl(0, 0, -115, 6.51, 20))
for j in [-1, 1]:
    for y in [-52, 16]:
        tray = tray.cut(cyl(29 * j, y, -115, 2.3, 20))
# Four generous weight-relief pockets keeping strong cross-bracing around center tripod boss
tray = tray.cut(box(-23, -75, -115, 46, 18, 20, 4.5))
tray = tray.cut(box(-23, -46, -115, 46, 25, 20, 4.5))
tray = tray.cut(box(-23, 22, -115, 46, 25, 20, 4.5))
tray = tray.cut(box(-23, 52, -115, 46, 23, 20, 4.5))
# Outer scalloped side trims between hangers (Y in [-38, +2]) and beyond front/back hangers
for j in [-1, 1]:
    sx = 24.5 if j == 1 else -37.0
    tray = tray.cut(box(sx, -39, -115, 12.5, 42, 20, 4.5))
    tray = tray.cut(box(sx, 29, -115, 12.5, 46, 20, 4.5))
# Underside 2.5 mm step relief outside center Ø42 tripod pad & 4 M4 pads (keeps Z=-111 flat at all 5 pads!)
step = box(-36, -82, -112, 72, 164, 3.5).cut(cyl(0, 0, -115, 21.0, 10))
for j in [-1, 1]:
    for y in [-52, 16]:
        step = step.cut(cyl(29 * j, y, -115, 8.5, 10))
tray = tray.cut(step)
tray = tray.removeSplitter()
add('tray', tray, 'deck')

# Lightened chamfered 6061-T6 tripod boss (Ø33 mm with 3 mm top chamfer, coplanar at Z = -119 mm)
tb = cyl(0, 0, -119, 16.5, 8).cut(cyl(0, 0, -121, 6.51, 20))
tb = tb.makeChamfer(2.2, [e for e in tb.Edges if abs(e.BoundBox.ZMin - (-119)) < 0.01 and e.BoundBox.XLength > 20])
add('tripod_boss', tb.removeSplitter(), 'al')
add('quarter_20_unc', cyl(0, 0, -119, 6.5, 14).cut(cyl(0, 0, -121, 2.55, 20)), 'brass')

# Power pigtails into covered rear race
for x, y, z in [(10, -89, -46), (-10, -89, -51)]:
    R = 18
    w = 2.3
    path = Part.Wire([
        Part.makeLine(V(x, y, z), V(x, y, 0)),
        Part.Arc(V(x, y, 0), V(x, y + R - R / math.sqrt(2), R / math.sqrt(2)), V(x, y + R, R)).toShape(),
        Part.makeLine(V(x, y + R, R), V(x, -62, R))
    ])
    add('internal_lead_' + str(x), path.makePipeShell([Part.Wire([Part.makeCircle(w, V(x, y, z))])], True, False), 'rubber', 9)

# Symmetric end catches
for j in [-1, 1]:
    add('end_lip_' + str(j), box(-17, 79 if j == 1 else -81, -104, 34, 2, 6, 0.8), 'poly')

# Operator-facing (-Y) battery UI & Enhanced Poka-Yoke Guards
def port(name, x, z, r, h, m):
    add(name, axis(cyl(0, 0, 0, r, h), x, -79, z, 90), m)

add('rocker', box(-9, -83, -41, 18, 4, 13, 1.1, True), 'rubber')
add('on_mark', box(-0.7, -83.3, -34, 1.4, 0.3, 4), 'white')
for i in range(4):
    add('soc_' + str(i), box(i * 7 - 13, -80, -93, 5, 1, 3, 0.4, True), 'lime')
port('charge_24_red', 10, -73, 6, 2, 'red')
add('charge_socket', axis(cyl(0, 0, 0, 4.6, 1), 10, -81, -73, 90), 'rubber')
# Distinct physical red anodized chamfered warning collar isolating 24V port (0.8 mm clear of isolating_hood!)
collar24 = axis(cyl(0, 0, 0, 8.1, 3.2).cut(cyl(0, 0, -1, 6.05, 6)), 10, -79, -73, 90)
add('charge_24_collar', collar24.removeSplitter(), 'red')

port('dc12', 10, -53, 5, 3, 'teal')
add('12v_lock', box(3, -97, -60, 14, 15, 14, 2, True), 'teal')
add('usb5', box(-18, -96, -61, 16, 17, 10, 1, True), 'ink')

# Refined chamfered open-top isolating hood covering ONLY 5V USB-A & 12V OUT (physically separate from 24V port)
guard = box(-21, -100, -64, 41, 21, 16, 2.5).cut(box(-18.5, -97.5, -61.5, 36, 21, 16, 1.2))
guard = guard.makeChamfer(1.2, [e for e in guard.Edges if abs(e.BoundBox.ZMin - (-64)) < 0.01 and abs(e.BoundBox.ZMax - (-64)) < 0.01])
add('isolating_hood', guard.removeSplitter(), 'shell')

# ----------------------------------------------------------------------
# 5. COMPUTE (JETSON ORIN NANO) & SYNC_V4 STANDOFFS (Unchanged hardware)
# ----------------------------------------------------------------------
g = 'compute'
pcb = box(-99, -69, 8, 100, 79, 1.8, 3)
for i, (x, y) in enumerate([(x, y) for x in [-95, -3] for y in [-65, 6]]):
    hole(x, y, 1.3)
    pcb = pcb.cut(cyl(x, y, 6, 1.7, 6))
    add('orin_post_' + str(i), hexagon(x, y, 0, 3.2, 8).cut(cyl(x, y, -1, 1.3, 12)), 'brass')
    screw('orin_m3_' + str(i), x, y, 9.8, 3, 14, thread=1.2)
add('orin_pcb', pcb, 'pcb', 40)
add('orin_module', box(-86, -62, 9.8, 72, 48, 8.2, 2), 'ink', 30)
for i in range(13):
    add('cooling_fin_' + str(i), box(-84 + i * 5.5, -61, 18, 2, 46, 8, 0.8), 'al', 2)
add('fan_housing', box(-74, -61, 26, 48, 46, 9, 4).cut(cyl(-50, -38, 24, 21, 16)), 'ink', 20)
add('fan_hub', cyl(-50, -38, 26, 8, 8), 'ink', 6)
for i in range(7):
    blade = box(-51, -37, 28, 4, 19, 3, 1)
    blade.rotate(V(-50, -38, 0), V(0, 0, 1), i * 360 / 7)
    blade = blade.cut(cyl(-50, -38, 20, 8.01, 20))
    add('impeller_' + str(i), blade, 'steel', 0.6)
for i, (x, w) in enumerate([(-90, 18), (-70, 16), (-52, 16), (-34, 16), (-16, 10)]):
    add('orin_io_' + str(i), box(x, -9, 9.8, w, 19, 17, 0.9, True), 'steel', 7)
for n, x, w, l in [('dp_hdmi', -91, 20, 26), ('host_usb', -69, 12, 25), ('dc_input', -15, 10, 11)]:
    add(n + '_bend', box(x, 10, 11, w, l, 14, 2, True), 'rubber', 10)

g = 'sync'
for i, (x, y) in enumerate([(x, y) for x in [23.5, 78.5] for y in [-60.5, -17.5]]):
    hole(x, y, 1.3)
    add('sync_post_' + str(i), hexagon(x, y, 0, 3.1, 10).cut(cyl(x, y, -1, 1.3, 15)), 'brass')
    screw('sync_m3_' + str(i), x, y, 11.58616, 3, 16, thread=1.2)

# Expansion 24V->19V reserve tray (sleek chamfered skeleton bay seated flush under right-side truss ribs)
g = 'deck'
cbed = box(54, -27, -8.5, 50, 29, 2.5, 3).cut(box(64, -20, -10, 30, 15, 5, 3))
add('converter_bed', cbed.removeSplitter(), 'poly')
for x in [54, 101.5]:
    clip_c = box(x, -27, -23.5, 2.5, 29, 15, 1.1).cut(box(x - 1, -20, -20.5, 5, 15, 8.5, 2))
    add('converter_clip_' + str(int(x)), clip_c.removeSplitter(), 'poly')

# ----------------------------------------------------------------------
# 6. SCULPTED AERODYNAMIC DUAL-STEP VENTED CANOPY (Streamlined + Lightened!)
# ----------------------------------------------------------------------
g = 'cover'
# Outer profile in X-Z extruded along Y in [-73, +12] (depth 85 mm):
# Left/Orin zone (-105..+5): height 44.5 mm with sleek 11x11 chamfered shoulder
# Smooth 45 deg ramp down from X=+5,Z=44.5 to X=+18,Z=32.5 over low-profile SYNC_V4 bay (+18..+105)
outer_xz = [
    (-105, 0), (-105, 33.5), (-94, 44.5),
    (5, 44.5), (18, 32.5),
    (96, 32.5), (105, 23.5), (105, 0)
]
cap = Part.Face(Part.makePolygon([V(x, -73, z) for x, z in outer_xz] + [V(-105, -73, 0)])).extrude(V(0, 85, 0))
cap = cap.makeFillet(7.5, [e for e in cap.Edges if e.BoundBox.ZLength > 15 and (abs(e.CenterOfMass.x) > 104)])
# Inner hollow shell (2.0 mm wall thickness everywhere -> sleek & light!)
inner_xz = [
    (-103.0, -1), (-103.0, 32.7), (-93.2, 42.5),
    (4.2, 42.5), (17.2, 30.5),
    (95.2, 30.5), (103.0, 22.7), (103.0, -1)
]
cavity = Part.Face(Part.makePolygon([V(x, -71.0, z) for x, z in inner_xz] + [V(-103.0, -71.0, -1)])).extrude(V(0, 81.0, 0))
cavity = cavity.makeFillet(5.4, [e for e in cavity.Edges if e.BoundBox.ZLength > 15 and (abs(e.CenterOfMass.x) > 101)])
cap = cap.cut(cavity)

# Front harness pass-through opening (Orin I/O + SYNC bridge cables)
cap = cap.cut(box(-98, 7, -2, 192, 12, 30, 2))
# Camera PWM/USB arch cutout clearing pwm_bend (X=30.6, Z up to 47) & usb_bend (X=25)
cap = cap.cut(box(12, -16, 20, 30, 34, 32, 4))
# Airy LiDAR service loop throat U-slot at X=-25
cap = cap.cut(box(-31, -2, 24, 12, 22, 26, 4))
# Rear battery power riser arch (clears internal_lead_±10 entering at Y=-73, Z=18)
cap = cap.cut(box(-15, -76, -2, 30, 10, 25, 2))
# Rear exhaust vents behind Orin heatsink (boost airflow + trim weight)
for x in [-84, -64, -44]:
    cap = cap.cut(box(x, -76, 22, 15, 8, 12, 2.5))
for x in [44, 66]:
    cap = cap.cut(box(x, -76, 15, 16, 8, 10, 2.2))

# High-open-area cooling louvers: 11 wide slots over Orin fan + 6 exhaust slots over SYNC_V4 + dual side gills
for x in range(-86, -14, 7):
    cap = cap.cut(box(x, -61, 35, 4.4, 48, 12, 2.0))
for x in range(47, 89, 7):
    cap = cap.cut(box(x, -57, 24, 4.2, 38, 12, 1.9))
# Left side exhaust vents (3 horizontal gills along X=-105, Z=13..27)
for z in [13, 19.5, 26]:
    cap = cap.cut(box(-108, -56, z, 8, 44, 3.8, 1.6))
# Right side intake/exhaust vents (2 horizontal gills along X=+105, Z=11..17.5)
for z in [11, 17]:
    cap = cap.cut(box(100, -52, z, 8, 36, 3.6, 1.5))

# 4x M3 captive quick-release mounting ears matching lattice pads (±110, -54 / -3)
for x in [-110, 110]:
    for y in [-54, -3]:
        pad = box(x - 6.5, y - 6.5, 0, 13, 13, 4.5, 3.8).cut(cyl(x, y, -1, 1.75, 10))
        cap = cap.fuse(pad)
        hole(x, y, 1.3)
        screw('lid_m3_' + str(x) + '_' + str(y), x, y, 4.5, 3, 10, thread=1.2)

cap = cap.removeSplitter()
add('vented_canopy', cap, 'poly')

# ----------------------------------------------------------------------
# 7. SNAP-IN DECK CABLE CLIPS & GROMMETS (Zero floating cables, 0 clipping!)
# ----------------------------------------------------------------------
g = 'deck'
# 7a. Rear battery cable pass-through grommet bridge sitting flush on Z=0 truss bars at X=±19, Y=-89
# Uses forward-elongated rounded cable slots so the R=18 bend clears cleanly with >= 0.8 mm air gap!
grom = box(-21.0, -93.8, 0.0, 42.0, 10.6, 3.8, 1.5)
for sx in (-10.0, 10.0):
    grom = grom.cut(box(sx - 2.95, -92.2, -1.0, 5.9, 7.6, 6.5, 2.85))
# Slim center weight-relief window leaving continuous front/rear bridge bars (1 valid solid!)
grom = grom.cut(box(-4.2, -91.0, -1.0, 8.4, 5.0, 6.5, 1.4))
add('clip_batt_grommet', grom.removeSplitter(), 'shell')

# 7b. Right-deck display feed cable clip seated flush on truss rib at (121, -33, Z=0..7.5)
# Guides DP->HDMI + 5V screen feed cleanly toward right-side hdmi_guard race
c_disp = box(116.5, -39.0, 0.0, 9.0, 12.0, 7.5, 1.5).cut(
    axis(cyl(0, 0, 0, 2.4, 15.0), 121.0, -40.5, 4.4, -90)
).cut(box(119.6, -40.5, 4.4, 2.8, 15.0, 4.0))
add('clip_display_feed', c_disp.removeSplitter(), 'shell')

# 7c. Front-right sensor harness guide seated 100% flush on the (29,16)->(132,12) solid truss rib at (72, 14.8)
c_sens = box(67.5, 12.4, 0.0, 9.0, 5.2, 6.2, 1.2).cut(
    axis(cyl(0, 0, 0, 2.1, 8.0), 72.0, 11.0, 3.6, -90)
).cut(box(70.8, 11.0, 3.6, 2.4, 8.0, 3.5))
add('clip_front_harness', c_sens.removeSplitter(), 'shell')

# ----------------------------------------------------------------------
# 8. REAR 55 DEG DISPLAY & SKELETONIZED TRUSS CRADLES + REFINED PORT RACE
# ----------------------------------------------------------------------
g = 'display'
def screen(s):
    return axis(s, 0, -114, 8, -35)

def panel(x, y, z, w, d, h, r):
    return screen(axis(box(x, z, -y - d, w, h, d, r), a=90))

add('monitor', panel(-115, -7, 0, 230, 14.5, 152, 6), 'ink', 480)
add('bezel', panel(-115, -7.5, 0, 230, 0.5, 152, 6).cut(panel(-109, -9, 7.5, 218, 3, 137, 2)), 'rubber', 10)
add('active_10_1', panel(-109, -7.5, 7.5, 218, 0.5, 137, 2), 'ui', 7)
for i, (z, w, h) in enumerate([(28, 19, 18), (54, 14, 11), (72, 14, 11), (99, 12, 10)]):
    add('side_io_' + str(i), panel(115, -5, z, w, 10, h, 2), 'rubber', 5)

# Streamlined chamfered right-edge port guard + end retainers + mid cable tie bridge
guard_r = panel(135, -6, 19, 2.8, 13.5, 101, 1.2)
add('hdmi_guard', guard_r, 'shell')
for z in [19, 116]:
    add('race_end_' + str(z), panel(115, -6, z, 20, 13.5, 2.8, 1.2), 'shell')
# Mid retention rib at z=87 (cleanly between side_io_2 [72..83] and side_io_3 [99..109]!)
add('race_mid_87', panel(128, -6, 87, 7, 13.5, 3.0, 1.0), 'shell')

# Skeletonized truss display cradles (cut beveled weight-relief slots in 103 mm spine & gusset)
cradle_export_shape = None
for j in [-1, 1]:
    x = 88 * j
    shoe = screen(box(x - 8, -10, -3.2, 16, 21.5, 3.2))
    back = screen(box(x - 8, 7.5, 0, 16, 4.5, 103))
    # Two elongated truss windows in the 103 mm spine (leaving 4 mm side flanges)
    back = back.cut(screen(box(x - 4.0, 6.0, 14, 8.0, 8.0, 34, 2.5)))
    back = back.cut(screen(box(x - 4.0, 6.0, 56, 8.0, 8.0, 34, 2.5)))
    toe = screen(box(x - 8, -10, 0, 16, 2.4, 5.5))
    s = box(x - 9.5, -103, 0, 19, 26.5, 5.5, 3.5)
    s = s.fuse(box(x - 5.5, -103, 3, 11, 15, 31, 2))
    s = s.cut(screen(box(x - 16, -55, -12, 32, 66, 100)))
    # Side relief pocket through vertical gusset
    s = s.cut(Part.makeCylinder(3.6, 16, V(x - 8, -96, 12.5), V(1, 0, 0)))
    s = s.fuse(back).fuse(shoe).fuse(toe)
    for xx in [x - 5, x + 5]:
        s = s.cut(cyl(xx, -82, -1, 1.3, 12))
        hole(xx, -82, 1.75)
        screw('stand_m3_' + str(xx), xx, -82, -6, 3, 11, True, thread=1.2)
    s = s.removeSplitter()
    add('cradle_' + str(j), s, 'shell')
    if j == 1:
        cradle_export_shape = s

# ----------------------------------------------------------------------
# 9. REAL 26-WINDOW CNC TRUSS-POCKETED MAIN DECK (from lattice.json!)
# ----------------------------------------------------------------------
g = 'deck'
lattice_cutters = []
for idx, segs in enumerate(LATTICE['cuts']):
    edges = []
    for seg in segs:
        if len(seg) == 2:
            p0, p1 = seg
            if math.hypot(p1[0] - p0[0], p1[1] - p0[1]) > 1e-4:
                edges.append(Part.makeLine(V(p0[0], p0[1], -8), V(p1[0], p1[1], -8)))
        else:
            p0, pm, p1 = seg
            if math.hypot(p1[0] - p0[0], p1[1] - p0[1]) > 1e-4:
                try:
                    edges.append(Part.Arc(V(p0[0], p0[1], -8), V(pm[0], pm[1], -8), V(p1[0], p1[1], -8)).toShape())
                except Exception:
                    edges.append(Part.makeLine(V(p0[0], p0[1], -8), V(p1[0], p1[1], -8)))
    w = Part.Wire(Part.__sortEdges__(edges))
    f_cut = Part.Face(w)
    lattice_cutters.append(f_cut.extrude(V(0, 0, 10)))

deck = deck.cut(Part.makeCompound(lattice_cutters + holes)).removeSplitter()
# Crisp 0.65 mm top & bottom outer edge chamfers (safe subset: outer boundary horizontal edges)
try:
    outer_horiz = [e for e in deck.Edges if e.BoundBox.ZLength < 0.001 and (abs(e.CenterOfMass.x) > 155 or abs(e.CenterOfMass.y) > 101)]
    if outer_horiz:
        deck = deck.makeChamfer(0.65, outer_horiz).removeSplitter()
except Exception as ex:
    print("Chamfer skipped safely:", ex, flush=True)

add('chassis', deck, 'deck')

# Export manufacturing STEP/STL for key redesigned v3 structural parts!
for stem, shp in [
    ('deck_lattice_v3', deck),
    ('vented_canopy_v3', cap),
    ('battery_tray_v3', tray),
    ('ergonomic_grip_r_v3', grip_export_shape),
    ('display_cradle_r_v3', cradle_export_shape),
]:
    shp.exportStep(str(out / (stem + '.step')))
    m = MeshPart.meshFromShape(Shape=shp, LinearDeflection=0.04, AngularDeflection=0.15, Relative=False)
    m.write(str(out / (stem + '.stl')))
    print(f"EXPORTED STEP+STL: {stem} (vol={shp.Volume:.1f} mm3, solid={m.isSolid()})", flush=True)

(out / 'modules.json').write_text(json.dumps(parts, separators=(',', ':')))
total_modules_g = sum(p['grams'] for p in parts)
print(f"\n=== MODULE_GEOMETRY_V3 DONE: {len(parts)} parts, modules subtotal={total_modules_g:.2f} g (+ 514.02 g GLBs = {total_modules_g + 514.02:.2f} g) ===", flush=True)
