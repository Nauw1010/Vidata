from pathlib import Path

from .base import BaseCollector


class MixkitCollector(BaseCollector):
    source_name = "mixkit"

    def __init__(self, *args, **kwargs):
        raise NotImplementedError("Mixkit auto-collection disabled by default due to license field machine-readability limits.")

    def search(self, query: str, per_page: int, page: int) -> list[dict]:
        return []

    def to_metadata(self, item: dict, request_params: dict) -> dict:
        return {}

    def download(self, item: dict, output_dir: Path) -> Path:
        raise NotImplementedError
