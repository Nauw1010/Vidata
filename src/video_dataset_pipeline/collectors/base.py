from abc import ABC, abstractmethod
from pathlib import Path


class BaseCollector(ABC):
    source_name: str

    @abstractmethod
    def search(self, query: str, per_page: int, page: int) -> list[dict]:
        raise NotImplementedError

    @abstractmethod
    def to_metadata(self, item: dict, request_params: dict) -> dict:
        raise NotImplementedError

    @abstractmethod
    def download(self, item: dict, output_dir: Path) -> Path:
        raise NotImplementedError
