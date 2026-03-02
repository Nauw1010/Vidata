from abc import ABC, abstractmethod
from pathlib import Path


class BaseTagger(ABC):
    @abstractmethod
    def tag_video(self, video_uid: str, video_path: Path) -> dict:
        raise NotImplementedError
