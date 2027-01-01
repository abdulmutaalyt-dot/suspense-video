import json
import math
import subprocess
from PIL import Image, ImageDraw

W, H = 1920, 1080
FPS = 30

with open("work/lipsync.json", "r", encoding="utf-8") as f:
    lip = json.load(f)
with open("cues.json", "r", encoding="utf-8") as f:
    cues = sorted(json.load(f), key=lambda x: x["start"])

def active_cue(t):
    cur = cues[0]
    for c in cues:
        if t >= c["start"]:
            cur = c
    return cur

def make_bg():
    img = Image.new("RGB", (W, H), (22, 32, 54))
    d = ImageDraw.Draw(img)
    for y in range(H):
        k = y / H
        d.line([(0, y), (W, y)], fill=(int(18 + 20 * k), int(26 + 24 * k), int(48 + 30 * k)))
    d.rounded_rectangle([90, 90, 820, 690], radius=38, fill=(44, 66, 102), outline=(18, 22, 34), width=18)
    d.rounded_rectangle([120, 120, 790, 660], radius=26, fill=(58, 86, 128))
    d.ellipse([210, 210, 290, 290], fill=(225, 236, 255))
    d.rounded_rectangle([1180, 420, 1860, 1080], radius=85, fill=(38, 66, 122), outline=(14, 20, 38), width=12)
    d.rounded_rectangle([60, 560, 640, 1080], radius=80, fill=(30, 52, 98), outline=(14, 20, 38), width=12)
    return img

BG = make_bg()

def draw_character(base, speaker, expr, mouth_state, t):
    img = base.copy()
    d = ImageDraw.Draw(img)
    shake = 4 if expr in ("shocked", "scared") else 1
    ox = int(math.sin(t * 26.0) * shake)
    oy = int(math.cos(t * 19.0) * shake)
    cx, cy = W // 2 + ox, H // 2 + 40 + oy

    body_col = (232, 198, 46) if speaker == "girl" else (62, 74, 104)
    d.rounded_rectangle([cx - 330, cy + 190, cx + 330, H + 60], radius=160, fill=body_col, outline=(18, 18, 22), width=14)

    skin = (188, 128, 86) if speaker == "girl" else (168, 112, 74)
    hi = (212, 152, 108) if speaker == "girl" else (190, 134, 94)
    if speaker == "girl":
        d.ellipse([cx - 285, cy - 340, cx + 285, cy + 160], fill=(28, 24, 26), outline=(12, 12, 14), width=12)
    d.ellipse([cx - 245, cy - 260, cx + 245, cy + 230], fill=skin, outline=(18, 16, 18), width=14)
    d.ellipse([cx - 190, cy - 220, cx + 120, cy + 80], fill=hi)

    if speaker == "girl":
        d.chord([cx - 255, cy - 320, cx + 255, cy - 30], start=185, end=355, fill=(28, 24, 26))
        d.ellipse([cx - 14, cy - 172, cx + 14, cy - 144], fill=(195, 28, 36))
    else:
        d.chord([cx - 265, cy - 330, cx + 265, cy - 90], start=180, end=360, fill=(44, 54, 78), outline=(14, 16, 22), width=12)
        d.rounded_rectangle([cx - 240, cy - 155, cx + 240, cy - 110], radius=20, fill=(26, 32, 48))

    eye_r = 88 if expr in ("shocked", "scared", "crying") else 74
    pupil_r = 16 if expr == "shocked" else (24 if expr == "scared" else 34)
    for ex in (cx - 105, cx + 105):
        ey = cy - 42
        d.ellipse([ex - eye_r, ey - eye_r, ex + eye_r, ey + eye_r], fill=(246, 246, 248), outline=(14, 14, 16), width=12)
        d.ellipse([ex - pupil_r - 12, ey - pupil_r - 12, ex + pupil_r + 12, ey + pupil_r + 12], fill=(92, 54, 30))
        d.ellipse([ex - pupil_r, ey - pupil_r, ex + pupil_r, ey + pupil_r], fill=(14, 14, 16))
        d.ellipse([ex - pupil_r + 4, ey - pupil_r - 10, ex - pupil_r + 22, ey - pupil_r + 8], fill=(255, 255, 255))

    tilt = -26 if expr in ("scared", "crying") else (-14 if expr == "shocked" else 0)
    d.line([(cx - 178, cy - 135 - tilt), (cx - 48, cy - 150 + tilt)], fill=(18, 16, 18), width=16)
    d.line([(cx + 48, cy - 150 + tilt), (cx + 178, cy - 135 - tilt)], fill=(18, 16, 18), width=16)

    if expr == "crying":
        drop_off = int((t * 90) % 70)
        for tx in (cx - 148, cx + 148):
            ty = cy + 48 + drop_off
            d.ellipse([tx - 16, ty - 24, tx + 16, ty + 24], fill=(135, 215, 255), outline=(45, 115, 175), width=4)

    if speaker == "driver":
        d.chord([cx - 135, cy + 32, cx - 2, cy + 125], start=180, end=360, fill=(24, 22, 24))
        d.chord([cx + 2, cy + 32, cx + 135, cy + 125], start=180, end=360, fill=(24, 22, 24))

    my = cy + 115
    if mouth_state == 0:
        d.arc([cx - 42, my - 12, cx + 42, my + 26], start=190, end=350, fill=(18, 14, 14), width=10)
    elif mouth_state == 1:
        d.ellipse([cx - 38, my - 18, cx + 38, my + 34], fill=(86, 22, 30), outline=(16, 12, 12), width=10)
        d.chord([cx - 24, my + 4, cx + 24, my + 32], start=0, end=180, fill=(212, 92, 102))
    else:
        d.ellipse([cx - 52, my - 26, cx + 52, my + 56], fill=(86, 22, 30), outline=(16, 12, 12), width=11)
        d.chord([cx - 34, my + 12, cx + 34, my + 52], start=0, end=180, fill=(216, 96, 106))

    return img

proc = subprocess.Popen([
    "ffmpeg", "-y",
    "-f", "rawvideo", "-vcodec", "rawvideo",
    "-s", f"{W}x{H}", "-pix_fmt", "rgb24", "-r", str(FPS),
    "-i", "-",
    "-i", "public/audio/episode.mp3",
    "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
    "-c:a", "aac", "-b:a", "192k", "-shortest",
    "final_episode.mp4"
], stdin=subprocess.PIPE)

for i, m in enumerate(lip["mouth"]):
    t = i / FPS
    cue = active_cue(t)
    frame = draw_character(BG, cue["speaker"], cue["expression"], m, t)
    proc.stdin.write(frame.tobytes())

proc.stdin.close()
proc.wait()
print("Rendered final_episode.mp4")
