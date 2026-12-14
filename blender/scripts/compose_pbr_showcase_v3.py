"""
Compose 2x2 Flagship PBR Material Showcase Poster with Material Swatch Legend
Outputs: 06_renders_and_media/v3/pbr_studio/2026-12-14_v3_pbr_material_showcase.png
"""
from PIL import Image, ImageDraw, ImageFont
from pathlib import Path

out_dir = Path(__file__).resolve().parents[2] / "media"

W, H = 3680, 2740
im = Image.new("RGB", (W, H), "#0e1319")
d = ImageDraw.Draw(im)

f_title = ImageFont.truetype("C:/Windows/Fonts/msyhbd.ttc", 62)
f_sub = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", 31)
f_cap = ImageFont.truetype("C:/Windows/Fonts/msyhbd.ttc", 34)
f_en = ImageFont.truetype("C:/Windows/Fonts/consolab.ttf", 34)
f_sw = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", 25)

# Top Header
d.text((76, 46), "A / 03 LW   多传感器 SLAM 手持采集器 · 影棚级 PBR 材质渲染", "#eef4f8", font=f_title)
d.text((W - 76, 62), "CYCLES PBR STUDIO   /   2026.12.14", "#47d1c6", font=f_en, anchor="rt")
d.text((76, 132), "真实微表面着色（喷砂 6061 阳极铝 · SLS 烧结颗粒 PA12-CF · 细皮纹 TPU · 熏黑光学球罩 · 绿蓝多层 AR 镀膜镜片 · 54–82 mm 浅景深透视）", "#8ea3b5", font=f_sub)
d.line((76, 192, W - 76, 192), "#243240", 3)

# 2x2 High-Res Tiles
tiles = [
    ("2026-12-14_v3_pbr_studio_light_hero.png",  "01  浅色影棚主图  /  56 mm f/8 · 喷砂铝桥架 + PA12-CF 镂空甲板"),
    ("2026-12-14_v3_pbr_studio_dark_hero.png",   "02  暗钛黑旗舰光效  /  56 mm f/7.1 · 轮廓勾光 + 金属阳极质感"),
    ("2026-12-14_v3_pbr_operator_back_3q.png",   "03  操作侧透视主图  /  54 mm f/8 · 防眩屏玻璃 + 红环 24V 隔离"),
    ("2026-12-14_v3_pbr_macro_cnc_bridge.png",   "04  CNC 铝桥架微距  /  82 mm f/4.8 · 6061 掏空腔 + AR 镀膜镜头"),
]

tw, th = 1732, 1110
pad_x, pad_y = 76, 224
gap_x, gap_y = 64, 86

for idx, (fname, caption) in enumerate(tiles):
    col = idx % 2
    row = idx // 2
    x0 = pad_x + col * (tw + gap_x)
    y0 = pad_y + row * (th + gap_y)
    src = Image.open(out_dir / fname).convert("RGB")
    src = src.resize((tw, int(tw * src.height / src.width)), Image.Resampling.LANCZOS)
    if src.height > th - 48:
        crop_y = (src.height - (th - 48)) // 2
        src = src.crop((0, crop_y, tw, crop_y + th - 48))
    im.paste(src, (x0, y0))
    d.rectangle((x0, y0, x0 + tw, y0 + src.height), outline="#263646", width=2)
    d.text((x0 + 4, y0 + src.height + 14), caption, "#dce8f2", font=f_cap)

# Bottom Material Swatch Strip
y_sw = H - 118
d.line((76, y_sw - 22, W - 76, y_sw - 22), "#243240", 3)
swatches = [
    ("#b3bcc7", "6061-T6 喷砂阳极铝"),
    ("#1d2631", "SLS 碳纤尼龙 PA12-CF"),
    ("#adb3b8", "哑光钛灰 PA12 风罩"),
    ("#15191f", "细皮纹软触 TPU 95A"),
    ("#0d1c34", "熏黑红外光学球罩"),
    ("#197c78", "多层 AR 镀膜镜片"),
    ("#e8420c", "阳极橙饰环"),
    ("#cf140f", "阳极红 24V 警示环"),
]
sx = 76
for hex_c, label in swatches:
    d.rounded_rectangle((sx, y_sw + 4, sx + 38, y_sw + 42), 8, fill=hex_c, outline="#4c6275", width=2)
    d.text((sx + 52, y_sw + 8), label, "#b2c4d4", font=f_sw)
    sx += 445

out_file = out_dir / "2026-12-14_v3_pbr_material_showcase.png"
im.save(out_file)
print("SAVED_SHOWCASE:", out_file)
