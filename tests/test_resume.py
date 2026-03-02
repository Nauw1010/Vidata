from pathlib import Path

from video_dataset_pipeline.io import read_jsonl, upsert_jsonl_by_key


def test_upsert_is_idempotent(tmp_path: Path):
    p = tmp_path / "meta.jsonl"
    row = {"video_uid": "pexels:1", "value": 1}
    upsert_jsonl_by_key(p, "video_uid", row)
    upsert_jsonl_by_key(p, "video_uid", row)
    rows = read_jsonl(p)
    assert len(rows) == 1
    assert rows[0]["value"] == 1
