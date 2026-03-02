from pathlib import Path
import subprocess


def phash_first_frame(video_path: Path) -> str | None:
    try:
        from PIL import Image
        import imagehash
    except ImportError:
        return None

    frame_path = video_path.with_suffix('.frame.jpg')
    cmd = ["ffmpeg", "-y", "-i", str(video_path), "-vf", "select=eq(n\\,0)", "-vframes", "1", str(frame_path)]
    subprocess.check_call(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    img = Image.open(frame_path)
    value = str(imagehash.phash(img))
    frame_path.unlink(missing_ok=True)
    return value
