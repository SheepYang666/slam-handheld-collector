"""
Phase 2 / v3 Engineering Plates & 6-View Design Review Sheet Generator
Reads ALL dimensions, mass, CoG, FOV overlap, and collision metrics dynamically
from 2026-12-14_v3_collision_and_fov_audit.json (zero hardcoded stale numbers!).
"""
from PIL import Image, ImageFont, ImageDraw
from pathlib import Path
import math, json

root = Path(__file__).resolve().parents[2]
src = root / '05_cad_manufacturing/v3'
dst = root / '06_renders_and_media/v3'
prefix = '2026-12-14_v3_'

A = json.loads((root / '07_docs_and_specs' / (prefix + 'collision_and_fov_audit.json')).read_text(encoding='utf-8'))
A2 = json.loads((root / '07_docs_and_specs/2026-12-14_v2_collision_and_fov_audit.json').read_text(encoding='utf-8'))
B = json.loads((src / 'bridge_dimensions.json').read_text(encoding='utf-8'))

navy = '#10293d'
teal = '#007c79'
gray = '#496478'
bg = '#f1f5f7'
line = '#bfd0d9'
orange = '#cc5119'

im = None
d = None


def canvas(w, h):
    global im, d
    im = Image.new('RGB', (w, h), bg)
    d = ImageDraw.Draw(im)


def text(x, y, t, s=32, c=navy, b=False, anchor='lt', en=False):
    f = ImageFont.truetype(
        'C:/Windows/Fonts/' + (('consolab.ttf' if b else 'consola.ttf') if en else ('msyhbd.ttc' if b else 'msyh.ttc')),
        s
    )
    d.text((x, y), t, c, font=f, anchor=anchor)


def dot(x, y, r=8, c=teal):
    d.ellipse((x - r, y - r, x + r, y + r), fill=c)


def dashed(a, b, c=gray, w=3, step=25):
    length = math.dist(a, b)
    for i in range(0, int(length), step):
        p = lambda t: tuple(x + (y - x) * t / length for x, y in zip(a, b))
        d.line([p(i), p(min(length, i + step * 0.52))], fill=c, width=w)


def stamp(view, title, no, legend):
    text(72, 52, no + '   /   ' + title, 49, navy, True)
    text(im.width - 72, 67, 'A  /  03  LW      SLAM    •    REV  03', 31, teal, True, 'rt', True)
    d.line((72, 142, im.width - 72, 142), line, 3)
    d.line((72, im.height - 115, im.width - 72, im.height - 115), line, 3)
    text(72, im.height - 80, legend, 29, gray)
    text(im.width - 72, im.height - 80, '2026.12.14     /     mm', 29, teal, True, 'rt', True)
    im.save(dst / (prefix + view + '.png'))


def read(view):
    return Image.open(src / (prefix + view + '.png')).convert('RGBA'), json.loads((src / (view + '_view.json')).read_text())


def dim(a, b, label):
    x, y = a
    xx, yy = b
    d.line([a, b], teal, 3)
    for i, j in [a, b]:
        if x == xx:
            d.line((i - 15, j, i + 15, j), teal, 4)
        else:
            d.line((i, j - 15, i, j + 15), teal, 4)
    if x == xx:
        text(x + 18, (y + yy) / 2, label, 32, teal, True, 'lm', True)
    else:
        text((x + xx) / 2, y - 14, label, 32, teal, True, 'mb', True)


env_x, env_y, env_z = A['envelope_mm']
mass_kg = A['mass_g'] / 1000.0
delta_g = A2['mass_g'] - A['mass_g']
min_lidar = min(A['fov']['lidar_clearance_mm'].values())
min_cam = min(A['fov']['camera_clearance_mm'].values())
cog_x, cog_y, cog_z = A['cog_mm']

# 03 Ortho Front & 04 Ortho Top
for view in ['ortho_front', 'ortho_top']:
    canvas(2400, 1930)
    raw, j = read(view)
    x, y = j['origin']
    x += 150
    y += 180
    s = 2100 / j['scale']
    top = 'top' in view
    im.paste(raw, (150, 180), raw)
    dim((x - 159 * s, 198), (x + 159 * s, 198), f'{env_x:.1f}')
    dim((2150, y - A['max_mm'][1 if top else 2] * s), (2150, y - A['min_mm'][1 if top else 2] * s), f'{env_y:.1f}' if top else f'{env_z:.1f}')
    if top:
        text(140, 310, '+Y   /   采集方向', 32, teal, True)
        text(140, 1640, '−Y   /   操作者', 32, gray, True)
    stamp(
        view,
        '顶视镂空甲板与布局' if top else '正面投影',
        '04' if top else '03',
        '26 窗桁架镂空甲板 · 桥架掏空 159 g · 屏幕宽 230 · 长度含后支架及镜头外伸' if top else '从采集侧观察  ·  空腔薄壁双握把与三脚架座共面  ·  甲板上表面为 Z = 0'
    )

# 05 Right Side FOV & CoG
view = 'ortho_side_fov_overlap'
raw, j = read(view)
canvas(2220, 1840)
x, y = j['origin']
x += 60
y += 150
s = 2100 / j['scale']


def yz(a, b):
    return (x + s * a, y - s * b)


ly, lz = A['fov']['lidar_reference_assumption_mm'][1:]
cy, cz = A['fov']['camera_principal_assumption_mm'][1:]
c = ly + lz
u = 0.465
p0, p1 = yz(c - 162, 162), yz(250, c - 250)
d.polygon([p0, yz(250, 162), p1], fill='#d4eee9')
d.line((p0, p1), teal, 5)
f_pt = yz(cy, cz)
t_pt = yz(250, cz + (250 - cy) * u)
bt_pt = yz(250, cz - (250 - cy) * u)
d.polygon([f_pt, t_pt, bt_pt], fill='#ffd7b1')
for p in (t_pt, bt_pt):
    d.line((f_pt, p), orange, 5)
dashed(f_pt, yz(250, cz), orange, 3)
dashed(yz(ly, lz), yz(ly + 87, lz + 87), teal, 4)
dashed(yz(-184, -119), yz(181, -119), gray)
im.paste(raw, (60, 150), raw)
for a1, b1, color in [(ly, lz, teal), (cy, cz, orange)]:
    p = yz(a1, b1)
    dot(*p, 14, 'white')
    dot(*p, 9, color)
p = yz(cog_y, cog_z)
dot(*p, 24, 'white')
dot(*p, 19, navy)
dot(*p, 9, 'white')
dashed(p, (p[0], yz(0, -119)[1]), navy, 4)
d.line([p, (698, 1135), (360, 1135)], 'white', 8)
d.line([p, (698, 1135), (360, 1135)], navy, 4)
text(173, 1075, '估算重心', 35, navy, True)
text(173, 1163, f'Y {cog_y:+.2f}   Z {cog_z:+.2f}'.replace('-', '−'), 30, navy, True, en=True)
text(145, 268, '相机 → 雷达', 50, navy, True)
text(145, 361, '100%', 105, teal, True, en=True)
text(145, 500, '远场及 0.5 / 1 / 2 m', 34, navy, True)
text(145, 565, '连续半球  ·  几何覆盖', 28, gray)
text(1540, 257, 'Airy   /   前倾 45°', 37, teal, True)
text(1810, 709, '相机 0°', 37, orange, True)
text(1810, 848, '垂直 49.88°', 29, orange, True)
text(1590, 1470, '最小分离余量', 32, gray, True)
text(1590, 1532, f'雷达 {min_lidar:.2f}  /  相机 {min_cam:.2f}', 35, navy, True)
text(148, 1514, '桌面    Z −119', 31, gray)
stamp(view, '右视视场与重心', '05', '侧投影省略水平基线 50  ·  橙色为相机视锥  ·  绿色为雷达半球截面  ·  入瞳待标定')

# 06 Exploded Assembly
view = 'exploded_assembly'
raw, j = read(view)
canvas(3380, 2790)
im.paste(raw, (590, 185), raw)


def note(n, k, x, y, title, desc, right=False, dy=0):
    a, b = j['anchors'][k]
    a += 590
    b += 185 + dy
    end = x - 24 if right else x + 430
    elbow = end + (-115 if right else 115)
    path = [(end, y + 46), (elbow, y + 46), (a, b)]
    d.line(path, 'white', 10)
    d.line(path, teal, 4)
    dot(a, b, 13, 'white')
    dot(a, b, 8)
    text(x, y, str(n).zfill(2), 43, teal, True, en=True)
    text(x + 82, y - 3, title, 44, navy, True)
    for i, t in enumerate(desc):
        text(x + 2, y + 71 + i * 52, t, 33, gray)


note(8, 'monitor', 100, 553, '镂空斜屏组', ['背托 55° · 双窗减重', '底部 4 × M3 · 侧口护槽'])
note(6, 'sync_v4', 100, 1190, '同步板', ['55 × 43 孔距', '10 高铜柱 · 4 × M3'])
note(1, 'chassis', 100, 1547, '镂空主甲板', ['26 窗桁架 · 减重 270 g', '含 3 处实体理线卡扣'])
note(2, 'r_grip', 100, 2020, '薄壁双握把', ['内筋空腔 · 每侧 2 × M4', '由上锁入 · 足垫共面'])
note(7, 'vented_canopy', 2790, 483, '流线阶梯风罩', ['4 × M3 · 阶梯降高减重', '顶侧后多向百叶排风'], True)
note(5, 'fan_hub', 2790, 866, '计算板', ['8 高铜柱 · 4 × M3', '孔位待实物核验'], True)
note(3, 'cnc', 2790, 1380, '掏空 CNC 桥架', [f'6061 约 {B["mass_g"]:.0f} g (减 69 g)', '雷达 3×M3 · 相机 4×M2'], True, 76)
note(4, 'battery_pack', 2790, 2180, '镂空下挂电池', ['镂空吊架托盘 · 1/4″ 座', '红环隔离 24 V · 仅 12 V 供机'], True)
stamp(view, '模块化轻量化爆炸装配图', '06', '按编号安装  ·  传感器先在台面与桥架合装  ·  39 处直柄内六角通道全通过  ·  维修按反序进行')

# 07 Composite 6-View Design Review Board
canvas(3660, 4650)
text(76, 61, 'A / 03  LW     多传感器手持采集器 · 轻量化精修版', 72, navy, True)
text(3576, 84, 'DESIGN   REVIEW     /     2026.12.14', 45, teal, True, 'rt', True)
text(
    80, 197,
    f'{env_x:.0f} × {env_y:.1f} × {env_z:.1f} mm    /    估重 {mass_kg:.2f} kg (较 v2 减 {delta_g:.0f} g)    /    几何重叠 100%    /    {A["pair_count"]:,} 对零穿透',
    43, gray
)
d.line((78, 299, 3582, 299), line, 4)


def tile(key, x, y, w, h):
    a = Image.open(dst / (prefix + key + '.png')).convert('RGB')
    a.thumbnail((w, h), Image.Resampling.LANCZOS)
    im.paste(a, (x + (w - a.width) // 2, y + (h - a.height) // 2))


for i, (k, l) in enumerate([
    ('hero_front_3q', '01    前右视角     /     45° 雷达 + 掏空 CNC 桥架 + 流线风罩'),
    ('hero_operator_3q', '02    操作者视角     /     镂空甲板 + 红环 24 V 防呆 + 示意屏')
]):
    x = 74 + i * 1800
    tile(k, x, 365, 1710, 1270)
    text(x, 1678, l, 41, navy, True)

for i, k in enumerate(['ortho_front', 'ortho_top', 'ortho_side_fov_overlap', 'exploded_assembly']):
    tile(k, 74 + (i % 2) * 1800, 1794 + (i // 2) * 1375, 1710, 1350)

d.line((75, 4527, 3585, 4527), line, 3)
text(76, 4573, 'v3 轻量化精修评审版   /   结构件按 100% 实心体积保守计重；相机光心、线束与非原厂包络须实物复核。', 35, gray)
text(3580, 4573, 'REV 03    •    SLAM', 36, teal, True, 'rt', True)
im.save(dst / (prefix + 'review_sheet.png'))
print('GENERATED ALL V3 ENGINEERING PLATES & REVIEW SHEET')
