import shutil
import subprocess
from pathlib import Path

import pytest

from video_dataset_pipeline.normalization.ffmpeg import normalize_video, ffprobe_video


@pytest.mark.skipif(shutil.which("ffmpeg") is None or shutil.which("ffprobe") is None, reason="ffmpeg/ffprobe not installed")
def test_normalize_output_spec(tmp_path: Path):
    src = tmp_path / "in.mp4"
    dst = tmp_path / "out.mp4"
    cmd = [
        "ffmpeg", "-y", "-f", "lavfi", "-i", "testsrc=size=640x360:rate=30",
        "-f", "lavfi", "-i", "sine=frequency=1000",
        "-t", "6", "-c:v", "libx264", "-c:a", "aac", str(src)
    ]
    subprocess.check_call(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    result = normalize_video(src, dst, seed=42)
    assert result["status"] == "normalized"
    probe = ffprobe_video(dst)
    v = next(s for s in probe["streams"] if s.get("codec_type") == "video")
    assert v["codec_name"] == "h264"
    assert int(v["width"]) == 1280
    assert int(v["height"]) == 720
    assert 4.8 <= float(probe["format"]["duration"]) <= 5.1
