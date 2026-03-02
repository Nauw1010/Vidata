from pathlib import Path

from .base import BaseCollector


class VidevoCollector(BaseCollector):
    source_name = "videvo"

    def __init__(self, *args, **kwargs):
        raise NotImplementedError("Videvo collector requires per-item license verification implementation.")

    def search(self, query: str, per_page: int, page: int) -> list[dict]:
        return []

    def to_metadata(self, item: dict, request_params: dict) -> dict:
        return {}

    def download(self, item: dict, output_dir: Path) -> Path:
        raise NotImplementedError
