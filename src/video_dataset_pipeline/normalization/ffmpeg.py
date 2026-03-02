import json
import random
import subprocess
from pathlib import Path


def ffprobe_video(path: Path) -> dict:
    cmd = [
        "ffprobe",
        "-v",
        "error",
        "-show_streams",
        "-show_format",
        "-of",
        "json",
        str(path),
    ]
    out = subprocess.check_output(cmd, text=True)
    return json.loads(out)


def get_duration_sec(path: Path) -> float:
    probe = ffprobe_video(path)
    return float(probe["format"]["duration"])


def normalize_video(input_path: Path, output_path: Path, seed: int = 42, keep_audio: bool = True) -> dict:
    duration = get_duration_sec(input_path)
    if duration < 3.0:
        return {"status": "skipped", "skip_reason": "too_short", "duration": duration}

    start = 0.0
    target_duration = min(5.0, duration)
    if duration > 5.0:
        rnd = random.Random(seed + hash(input_path.name) % 100000)
        start = rnd.uniform(0, max(0.0, duration - 5.0))
        target_duration = 5.0

    output_path.parent.mkdir(parents=True, exist_ok=True)
    cmd = ["ffmpeg", "-y", "-ss", f"{start:.3f}", "-i", str(input_path), "-t", f"{target_duration:.3f}"]
    cmd += ["-vf", "scale=1280:720,fps=24", "-c:v", "libx264", "-pix_fmt", "yuv420p"]
    if keep_audio:
        cmd += ["-c:a", "aac", "-b:a", "128k"]
    else:
        cmd += ["-an"]
    cmd += [str(output_path)]
    subprocess.check_call(cmd)

    probe = ffprobe_video(output_path)
    vstream = next((s for s in probe["streams"] if s.get("codec_type") == "video"), {})
    astream = next((s for s in probe["streams"] if s.get("codec_type") == "audio"), {})
    fps_parts = (vstream.get("avg_frame_rate") or "0/1").split("/")
    fps = float(fps_parts[0]) / max(1.0, float(fps_parts[1]))
    return {
        "status": "normalized",
        "skip_reason": None,
        "duration": float(probe["format"]["duration"]),
        "width": vstream.get("width"),
        "height": vstream.get("height"),
        "fps": fps,
        "video_codec": vstream.get("codec_name"),
        "audio_codec": astream.get("codec_name") if astream else None,
    }
