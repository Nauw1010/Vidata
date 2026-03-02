import json
from pathlib import Path

from video_dataset_pipeline.schemas import validate_instance


def test_metadata_schema_accepts_minimal_valid_row():
    row = {
        "video_uid": "pexels:1",
        "source": "pexels",
        "source_video_id": "1",
        "source_url": "https://example.com/v/1",
        "author": "alice",
        "source_tags": ["nature"],
        "license_type": "pexels-license",
        "license_text": "ok",
        "license_url": "https://www.pexels.com/license/",
        "license_status": "approved",
        "downloaded_at": "2026-01-01T00:00:00Z",
        "request_params": {"query": "nature", "page": 1},
        "raw_path": "data/raw/pexels/1.mp4",
        "processed_path": None,
        "duration_raw_sec": 5.1,
        "duration_processed_sec": None,
        "width": 1280,
        "height": 720,
        "fps": 24,
        "video_codec": "h264",
        "audio_codec": "aac",
        "sha256": None,
        "phash": None,
        "is_duplicate": False,
        "duplicate_of": None,
        "status": "downloaded",
        "skip_reason": None,
        "error_message": None,
    }
    validate_instance("metadata", row)


def test_label_examples_all_validate():
    path = Path("docs/label_examples.jsonl")
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        validate_instance("labels", json.loads(line))
