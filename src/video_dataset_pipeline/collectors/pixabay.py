from pathlib import Path

from .base import BaseCollector


class PixabayCollector(BaseCollector):
    source_name = "pixabay"

    def __init__(self, *args, **kwargs):
        raise NotImplementedError("Pixabay collector requires API-specific implementation and license mapping.")

    def search(self, query: str, per_page: int, page: int) -> list[dict]:
        return []

    def to_metadata(self, item: dict, request_params: dict) -> dict:
        return {}

    def download(self, item: dict, output_dir: Path) -> Path:
        raise NotImplementedError
