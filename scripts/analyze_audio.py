import json
import subprocess
import numpy as np

AUDIO = "public/audio/episode.mp3"
FPS = 30
SR = 16000

raw = subprocess.check_output([
    "ffmpeg", "-v", "error", "-i", AUDIO,
    "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"
])
samples = np.frombuffer(raw, dtype=np.float32)
step = SR // FPS
rms = []
for i in range(0, len(samples), step):
    chunk = samples[i:i + step]
    rms.append(float(np.sqrt(np.mean(chunk ** 2))) if len(chunk) else 0.0)

peak = max(rms) if rms else 1.0
peak = peak if peak > 1e-6 else 1.0
levels = []
for v in rms:
    n = v / peak
    if n < 0.08:
        levels.append(0)
    elif n < 0.25:
        levels.append(1)
    else:
        levels.append(2)

with open("work/lipsync.json", "w", encoding="utf-8") as f:
    json.dump({"fps": FPS, "frames": len(levels), "mouth": levels}, f)

print(f"Analyzed {len(levels)} frames ({len(levels)/FPS:.1f}s)")
