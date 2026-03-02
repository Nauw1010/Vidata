from dataclasses import dataclass
from pathlib import Path


@dataclass
class PipelineConfig:
    data_root: Path = Path("data")
    metadata_path: Path = Path("metadata.jsonl")
    labels_path: Path = Path("labels.jsonl")
    seed: int = 42
    max_retries: int = 3
    timeout_sec: int = 30
    qps: float = 2.0

    @property
    def raw_root(self) -> Path:
        return self.data_root / "raw"

    @property
    def processed_root(self) -> Path:
        return self.data_root / "processed"
