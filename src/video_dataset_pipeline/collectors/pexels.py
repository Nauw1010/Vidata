import hashlib
import json
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from .base import BaseCollector


class PexelsCollector(BaseCollector):
    source_name = "pexels"
    api_url = "https://api.pexels.com/videos/search"
    license_text = "Pexels License via official API terms"
    license_url = "https://www.pexels.com/license/"

    def __init__(self, api_key: str, timeout_sec: int = 30):
        self.api_key = api_key
        self.timeout_sec = timeout_sec

    def search(self, query: str, per_page: int, page: int) -> list[dict]:
        params = urlencode({"query": query, "per_page": per_page, "page": page})
        req = Request(f"{self.api_url}?{params}", headers={"Authorization": self.api_key})
        with urlopen(req, timeout=self.timeout_sec) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        return data.get("videos", [])

    def _select_file(self, item: dict) -> dict | None:
        files = item.get("video_files", [])
        if not files:
            return None
        return sorted(files, key=lambda x: abs((x.get("width") or 1280)-1280)+abs((x.get("height") or 720)-720))[0]

    def to_metadata(self, item: dict, request_params: dict) -> dict:
        video_id = str(item.get("id")) if item.get("id") is not None else None
        uid_base = video_id or hashlib.sha1(str(item).encode("utf-8")).hexdigest()[:16]
        file_obj = self._select_file(item)
        source_url = item.get("url") or (file_obj or {}).get("link")
        license_status = "approved" if self.license_url and source_url else "unknown"
        return {
            "video_uid": f"pexels:{uid_base}", "source": "pexels", "source_video_id": video_id,
            "source_url": source_url, "author": (item.get("user") or {}).get("name"),
            "source_tags": item.get("tags", []) if isinstance(item.get("tags"), list) else [],
            "license_type": "pexels-license", "license_text": self.license_text,
            "license_url": self.license_url, "license_status": license_status,
            "downloaded_at": datetime.now(timezone.utc).isoformat(), "request_params": request_params,
            "raw_path": None, "processed_path": None, "duration_raw_sec": item.get("duration"),
            "duration_processed_sec": None, "width": (file_obj or {}).get("width"), "height": (file_obj or {}).get("height"),
            "fps": None, "video_codec": None, "audio_codec": None, "sha256": None, "phash": None,
            "is_duplicate": False, "duplicate_of": None, "status": "discovered", "skip_reason": None, "error_message": None,
        }

    def download(self, item: dict, output_dir: Path) -> Path:
        file_obj = self._select_file(item)
        if not file_obj:
            raise ValueError("Pexels item has no downloadable file")
        out = output_dir / f"{item.get('id')}.mp4"
        if out.exists():
            return out
        output_dir.mkdir(parents=True, exist_ok=True)
        req = Request(file_obj["link"])
        with urlopen(req, timeout=self.timeout_sec) as resp, out.open("wb") as f:
            f.write(resp.read())
        time.sleep(0.01)
        return out
