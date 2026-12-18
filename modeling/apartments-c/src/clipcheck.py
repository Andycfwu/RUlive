import subprocess, numpy as np, json
from pathlib import Path

report = {}
for key in ["Door", "Access", "Detail", "Inside"]:
    file = "previews/" + key + ".mp4"
    buf = subprocess.check_output(
        ["ffmpeg", "-v", "error", "-i", file, "-f", "rawvideo", "-pix_fmt", "gray", "-"]
    )
    frames = np.frombuffer(buf, "uint8").reshape(-1, 500, 800)
    assert len(frames) == 24
    diffs = np.mean(abs(np.diff(frames.astype("int16"), axis=0)), axis=(1, 2))
    assert diffs.min() > 0.05 and frames.std(axis=(1, 2)).min() > 5
    report[key] = {
        "frames": len(frames),
        "fps": 12,
        "minimum_mean_frame_change": round(float(diffs.min()), 3),
        "max_mean_frame_change": round(float(diffs.max()), 3),
    }
Path("motion.json").write_text(json.dumps(report, indent=2))
