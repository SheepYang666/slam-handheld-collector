from PIL import Image, ImageFont, ImageDraw
from pathlib import Path
import random

r = random.Random(746)
im = Image.new('RGB', (1744, 1096), '#081520')
d = ImageDraw.Draw(im)


def text(x, y, t, size=28, c='#dff6ff', bold=False):
    d.text((x, y), t, font=ImageFont.truetype('C:/Windows/Fonts/' + ('consolab.ttf' if bold else 'consola.ttf'), size), fill=c)


for x in range(0, 1744, 61):
    d.line((x, 0, x, 1096), '#12293a', 1)
for y in range(0, 1096, 61):
    d.line((0, y, 1744, y), '#12293a', 1)


def iso(x, y, z):
    return (650 + x * 23 + y * 19, 580 - x * 10 + y * 11 - z * 26)


for _ in range(62000):
    x = r.uniform(-18, 18)
    y = r.uniform(-13, 13)
    z = r.random() * 0.17
    if r.random() > 0.35:
        if r.random() < 0.5:
            x = r.choice([-17, -7, 7, 17])
            z = r.uniform(0, 6)
            if x in (-7, 7) and abs(y) < 5:
                continue
        else:
            y = r.choice([-12, -4, 4, 12])
            z = r.uniform(0, 4)
            if abs(x) < 4:
                continue
    x1, y1 = iso(x + r.gauss(0, 0.1), y + r.gauss(0, 0.1), z)
    if 12 < x1 < 1334 and 110 < y1 < 968:
        c = r.choice(['#197e93', '#41babc', '#4de3d5', '#9affcd'] if z > 0.5 else ['#154666', '#205e78', '#1f4469'])
        d.ellipse((x1, y1, x1 + 2.6, y1 + 2.6), c)

line = [iso(-14, -8, 0), iso(-10, -8, 0), iso(-9, 0, 0), iso(3, 0, 0), iso(4, 8, 0)]
d.line(line, fill='#ff923f', width=6)
x, y = line[-1]
d.ellipse((x - 15, y - 15, x + 15, y + 15), '#ff923f', '#ffffff', 4)
for a in [30, 60, 90]:
    d.ellipse((x - a, y - a * 0.5, x + a, y + a * 0.5), outline='#a0e9fb', width=2)

d.rectangle((0, 0, 1744, 92), '#0c2130')
d.rectangle((0, 981, 1744, 1096), '#0c2130')
d.rectangle((1350, 117, 1730, 955), '#0d2130')
text(42, 22, 'A / 03    FIELD   SCAN', 43, bold=True)
text(745, 27, 'LIO    /    LOCAL MAP     +    3D', 31, '#70a6b8')
text(1438, 25, 'DEMO   VIEW', 37, '#83ffda', True)
for i, (l, v) in enumerate([('TRACKING', 'NOMINAL'), ('LIDAR', '10.0 Hz'), ('CAMERA', '30.0 fps'), ('SYNC', '0.12 ms'), ('BATTERY', '86 %')]):
    text(1390, 154 + i * 158, l, 28, '#6d9db3')
    text(1390, 194 + i * 158, v, 46, '#82e9dd', True)
text(44, 1019, '00:14:32    /    047.5 m', 36)
text(774, 1019, 'SAMPLE DATA', 32, '#7db7c7')
text(1440, 1019, '●  REC', 36, '#ff9348', True)
im.save(Path(__file__).with_name('display_ui.png'))

im = Image.new('RGB', (800, 1490), '#1c2633')
d = ImageDraw.Draw(im)
d.rounded_rectangle((70, 96, 183, 117), 10, '#ff852f')
d.rounded_rectangle((201, 96, 275, 117), 10, '#ff852f')
text(60, 144, 'A / 03', 153, '#f3f5f8', True)
text(77, 330, 'L I G H T W E I G H T', 46, '#8297aa', True)
for i in range(13):
    d.line((79, 1030 + i * 14, 718 - i * 20, 1030 + i * 14), '#576d80', 4)
text(75, 1260, 'FIELD   POWER', 59, '#bec9d5', True)
im.save(Path(__file__).with_name('battery_label.png'))

im = Image.new('RGB', (1840, 1216), '#202b39')
d = ImageDraw.Draw(im)
text(650, 205, 'A  /  03  ·  LW', 74, '#b1c2cf', True)
d.line((760, 321, 1080, 321), '#ff852f', 9)
im.save(Path(__file__).with_name('rear_mark.png'))
print('GENERATED v3 UI & BADGE TEXTURES')
