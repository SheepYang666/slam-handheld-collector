"""
Turntable 360 Preview Sheet Composer & 1080p H.264 MP4 Encoder with Minimalist Flagship HUD.

Uses Pillow + imageio_ffmpeg (bundled libx264 ffmpeg.exe) to:
1) --preview-sheet : compose 3x2 contact sheet from 6 preview angles for visual QA.
2) --encode        : overlay ultra-clean minimalist corner HUD + live 360-deg azimuth dial
                     onto each 1920x1080 frame and pipe directly into ffmpeg libx264 yuv420p
                     (+faststart, CRF 18) for web/mobile/desktop-universal MP4 playback.
"""
import argparse
import math
import os
import subprocess
from pathlib import Path

import imageio_ffmpeg
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = ROOT / '06_renders_and_media' / 'v3' / 'turntable_360'


def load_font(size, bold=False):
    candidates = (
        [r'C:\Windows\Fonts\msyhbd.ttc', r'C:\Windows\Fonts\msyh.ttc', r'C:\Windows\Fonts\simhei.ttf']
        if bold else
        [r'C:\Windows\Fonts\msyh.ttc', r'C:\Windows\Fonts\msyhbd.ttc', r'C:\Windows\Fonts\simhei.ttf']
    )
    for fp in candidates:
        if os.path.exists(fp):
            return ImageFont.truetype(fp, size)
    return ImageFont.load_default()


def load_mono(size):
    for fp in [r'C:\Windows\Fonts\consolab.ttf', r'C:\Windows\Fonts\consola.ttf', r'C:\Windows\Fonts\segoeuib.ttf']:
        if os.path.exists(fp):
            return ImageFont.truetype(fp, size)
    return load_font(size, bold=True)


def compose_preview_sheet(frames_dir: Path, out_png: Path, from_full: bool = False):
    if from_full:
        all_f = sorted(frames_dir.glob('frame_*.png'))
        if len(all_f) < 6:
            raise RuntimeError(f'Expected >=6 full frames in {frames_dir}, found {len(all_f)}')
        step = len(all_f) / 6.0
        files = [all_f[int(round(k * step)) % len(all_f)] for k in range(6)]
    else:
        files = sorted(frames_dir.glob('preview_*.png'))
    if len(files) < 6:
        raise RuntimeError(f'Expected 6 preview frames in {frames_dir}, found {len(files)}')
    tw, th = 960, 540
    pad = 24
    header_h = 92
    cap_h = 44
    W = pad * 4 + tw * 3
    H = header_h + pad * 2 + (th + cap_h) * 2 + pad
    canvas = Image.new('RGB', (W, H), (14, 17, 22))
    draw = ImageDraw.Draw(canvas)

    f_title = load_font(34, bold=True)
    f_sub = load_font(19, bold=False)
    f_cap = load_font(20, bold=True)
    f_badge = load_mono(18)

    draw.text((pad, 20), 'A / 03 LW  360° 环绕展示影棚 · 六方位布光与取景校验', fill=(238, 242, 248), font=f_title)
    draw.text((pad, 62), 'Cycles OptiX 1920×1080 · 56 mm f/8 浅景深 · 对称六柔光箱 + 倒角钛灰圆台 · 零裁切 & 全向无死角验证', fill=(154, 166, 182), font=f_sub)
    badge = '360° PREVIEW QA  /  6 KEYFRAMES'
    bw = draw.textlength(badge, font=f_badge)
    draw.text((W - pad - bw, 32), badge, fill=(76, 198, 208), font=f_badge)

    labels = [
        '01  +0° 前右 3/4 主视角（CNC 桥架 + 雷达 + 相机）',
        '02  +60° 右侧轮廓（双握把 + 45°/0° FOV 净空）',
        '03  +120° 操作后右 3/4（防眩屏显 + 红环 24V 隔离）',
        '04  +180° 操作后左 3/4（10.1" UI + 电量灯 + 12V 锁扣）',
        '05  +240° 左侧走线与风罩（DP/HDMI 护槽 + 电池侧）',
        '06  +300° 前左 3/4（Sync V4 PCB + 铜柱 + AR 镜头）',
    ]

    for i, fp in enumerate(files[:6]):
        r, c = divmod(i, 3)
        x = pad + c * (tw + pad)
        y = header_h + pad + r * (th + cap_h + pad)
        im = Image.open(fp).convert('RGB').resize((tw, th), Image.Resampling.LANCZOS)
        canvas.paste(im, (x, y))
        draw.rectangle([x, y, x + tw - 1, y + th - 1], outline=(46, 54, 66), width=1)
        draw.text((x + 4, y + th + 10), labels[i], fill=(214, 222, 232), font=f_cap)

    out_png.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_png, optimize=True)
    print('SAVED_PREVIEW_SHEET:', out_png, flush=True)


def phase_label_for_deg(deg):
    d = deg % 360.0
    if d < 38 or d >= 265:
        return '传感器共基座 · 6061-T6 CNC 桥架 + Airy 45° + 6mm AR 镜头'
    elif d < 80:
        return '右侧人机轮廓 · 45°/0° 视场 100% 几何重叠 + 轻量化双握把'
    elif d < 205:
        return '操作侧透视 · 10.1" 防眩屏显 + 红环 24V 隔离 + 12V 安全锁扣'
    else:
        return '左侧与风罩 · 26 窗 PA12-CF 镂空甲板 + 内藏走线护槽'


def overlay_minimal_hud(img_rgb: Image.Image, frame_idx: int, total_frames: int, fonts: dict) -> Image.Image:
    W, H = img_rgb.size
    sc = H / 1080.0
    u = frame_idx / float(total_frames)
    deg = u * 360.0

    base = img_rgb.convert('RGBA')
    ov = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    # Top-left minimal flagship title (scales cleanly for 1080p / 2K / 4K)
    x0, y0 = int(round(56 * sc)), int(round(44 * sc))
    d.text((x0, y0), 'A / 03 LW', fill=(244, 247, 252, 238), font=fonts['title'])
    w_tag = d.textlength('A / 03 LW', font=fonts['title'])
    # Tiny orange vertical accent tick
    d.rectangle(
        [x0 + w_tag + 18 * sc, y0 + 6 * sc, x0 + w_tag + 21 * sc, y0 + 34 * sc],
        fill=(244, 102, 34, 235),
    )
    d.text((x0 + w_tag + 34 * sc, y0 + 5 * sc), '多传感器 SLAM 手持数据采集器', fill=(216, 224, 236, 224), font=fonts['sub'])
    res_tag = '2K QHD' if W >= 2500 else '1080p'
    d.text(
        (x0, y0 + 44 * sc),
        f'6061-T6 CNC 桥架  ·  PA12-CF 镂空甲板  ·  2.69 kg  ·  Cycles PBR {res_tag}',
        fill=(154, 168, 186, 186),
        font=fonts['meta'],
    )

    # Top-right sleek 360 compass dial + live angle readout
    cx, cy, r_dial = W - int(round(82 * sc)), int(round(74 * sc)), int(round(24 * sc))
    w_ring = max(2, int(round(2 * sc)))
    w_arc = max(3, int(round(3 * sc)))
    d.ellipse([cx - r_dial, cy - r_dial, cx + r_dial, cy + r_dial], outline=(140, 158, 178, 90), width=w_ring)
    if deg > 0.5:
        d.arc([cx - r_dial, cy - r_dial, cx + r_dial, cy + r_dial], start=-90, end=-90 + deg, fill=(72, 206, 214, 235), width=w_arc)
    ang_rad = math.radians(-90.0 + deg)
    dx, dy = cx + r_dial * math.cos(ang_rad), cy + r_dial * math.sin(ang_rad)
    dot_r = 3.5 * sc
    d.ellipse([dx - dot_r, dy - dot_r, dx + dot_r, dy + dot_r], fill=(245, 250, 255, 250))

    deg_txt = f'{int(round(deg)) % 360:03d}°'
    d.text((cx - r_dial - 78 * sc, cy - 22 * sc), '360° ORBIT', fill=(138, 154, 172, 180), font=fonts['micro'])
    d.text((cx - r_dial - 76 * sc, cy - 4 * sc), deg_txt, fill=(236, 243, 250, 235), font=fonts['mono'])

    # Bottom-center sleek frosted pill + phase label + ultra-thin hairline progress bar
    lbl = phase_label_for_deg(deg)
    lw = d.textlength(lbl, font=fonts['phase'])
    pill_w = max(int(round(470 * sc)), int(lw) + int(round(64 * sc)))
    px0 = (W - pill_w) // 2
    py0 = H - int(round(72 * sc))
    py1 = H - int(round(18 * sc))
    d.rounded_rectangle(
        [px0, py0, px0 + pill_w, py1],
        radius=int(round(16 * sc)),
        fill=(10, 14, 20, 178),
        outline=(158, 178, 202, 58),
        width=max(1, int(round(1 * sc))),
    )
    d.text(((W - lw) / 2.0, py0 + 8 * sc), lbl, fill=(234, 241, 249, 240), font=fonts['phase'])
    bar_w = pill_w - int(round(64 * sc))
    bx0 = (W - bar_w) // 2
    by = py1 - int(round(12 * sc))
    bh = max(3, int(round(3 * sc)))
    d.rounded_rectangle([bx0, by, bx0 + bar_w, by + bh], radius=max(2, bh // 2), fill=(140, 156, 176, 85))
    fill_w = max(int(round(4 * sc)), int(round(bar_w * u)))
    d.rounded_rectangle([bx0, by, bx0 + fill_w, by + bh], radius=max(2, bh // 2), fill=(72, 206, 214, 240))

    return Image.alpha_composite(base, ov).convert('RGB')


def encode_mp4(frames_dir: Path, out_mp4: Path, fps: int = 30, crf: int = 17):
    files = sorted(frames_dir.glob('frame_*.png'))
    if not files:
        raise RuntimeError(f'No frame_*.png files found in {frames_dir}')
    first = Image.open(files[0]).convert('RGB')
    W, H = first.size
    sc = H / 1080.0
    n_total = len(files)

    fonts = {
        'title': load_mono(int(round(34 * sc))),
        'sub': load_font(int(round(25 * sc)), bold=True),
        'meta': load_font(int(round(16 * sc)), bold=False),
        'micro': load_mono(int(round(12 * sc))),
        'mono': load_mono(int(round(24 * sc))),
        'phase': load_font(int(round(18 * sc)), bold=False),
    }

    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        ffmpeg_exe, '-y',
        '-f', 'rawvideo',
        '-vcodec', 'rawvideo',
        '-pix_fmt', 'rgb24',
        '-s', f'{W}x{H}',
        '-r', str(fps),
        '-i', '-',
        '-c:v', 'libx264',
        '-preset', 'slow',
        '-crf', str(crf),
        '-pix_fmt', 'yuv420p',
        '-movflags', '+faststart',
        str(out_mp4),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    for idx, fp in enumerate(files):
        im = Image.open(fp).convert('RGB')
        if im.size != (W, H):
            im = im.resize((W, H), Image.Resampling.LANCZOS)
        framed = overlay_minimal_hud(im, idx, n_total, fonts)
        proc.stdin.write(framed.tobytes())
        if idx % 30 == 0 or idx == n_total - 1:
            print(f'ENCODED_HUD_FRAME {idx+1}/{n_total}', flush=True)
    proc.stdin.close()
    stdout, stderr = proc.communicate()
    if proc.returncode != 0:
        raise RuntimeError(f'ffmpeg failed ({proc.returncode}): {stderr.decode("utf-8", "ignore")[-1000:]}')
    size_mb = out_mp4.stat().st_size / (1024 * 1024)
    print(f'SAVED_MP4: {out_mp4} ({W}x{H}, {size_mb:.2f} MB, {n_total} frames @ {fps} fps = {n_total/fps:.2f}s)', flush=True)


def encode_gif_from_mp4(src_mp4: Path, out_gif: Path, width: int = 960, fps: int = 15):
    """Two-pass palettegen/paletteuse seamless loop GIF with Lanczos downscale & subtle Bayer dithering."""
    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    out_gif.parent.mkdir(parents=True, exist_ok=True)
    vf = (
        f'fps={fps},scale={width}:-1:flags=lanczos,split[s0][s1];'
        f'[s0]palettegen=max_colors=256:stats_mode=diff[p];'
        f'[s1][p]paletteuse=dither=bayer:bayer_scale=3:diff_mode=rectangle'
    )
    cmd = [
        ffmpeg_exe, '-y',
        '-i', str(src_mp4),
        '-vf', vf,
        '-loop', '0',
        str(out_gif),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(f'ffmpeg GIF failed ({res.returncode}): {res.stderr[-1000:]}')
    size_mb = out_gif.stat().st_size / (1024 * 1024)
    print(f'SAVED_GIF: {out_gif} ({width}px wide @ {fps} fps, {size_mb:.2f} MB)', flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--preview-sheet', action='store_true')
    ap.add_argument('--final-sheet', action='store_true')
    ap.add_argument('--encode', action='store_true')
    ap.add_argument('--gif', action='store_true')
    ap.add_argument('--frames-dir', type=str, default='')
    ap.add_argument('--out-mp4', type=str, default='')
    ap.add_argument('--out-gif', type=str, default='')
    ap.add_argument('--fps', type=int, default=30)
    ap.add_argument('--crf', type=int, default=17)
    ap.add_argument('--gif-width', type=int, default=960)
    ap.add_argument('--gif-fps', type=int, default=15)
    args = ap.parse_args()

    default_full = Path(os.environ.get('TEMP', str(OUT_DIR))) / 'slam_v3_tt_frames'
    mp4_path = Path(args.out_mp4) if args.out_mp4 else (OUT_DIR / '2026-12-14_v3_turntable_360_1080p.mp4')
    gif_path = Path(args.out_gif) if args.out_gif else (OUT_DIR / '2026-12-14_v3_turntable_360.gif')

    if args.preview_sheet:
        fdir = Path(args.frames_dir) if args.frames_dir else (OUT_DIR / '_preview_frames')
        compose_preview_sheet(fdir, OUT_DIR / '2026-12-14_v3_turntable_6angle_preview.png', from_full=False)
    if args.final_sheet:
        fdir = Path(args.frames_dir) if args.frames_dir else default_full
        compose_preview_sheet(fdir, OUT_DIR / '2026-12-14_v3_turntable_6angle_preview.png', from_full=True)
    if args.encode:
        fdir = Path(args.frames_dir) if args.frames_dir else default_full
        encode_mp4(fdir, mp4_path, fps=args.fps, crf=args.crf)
    if args.gif:
        encode_gif_from_mp4(mp4_path, gif_path, width=args.gif_width, fps=args.gif_fps)


if __name__ == '__main__':
    main()
