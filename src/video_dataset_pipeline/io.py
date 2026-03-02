import json
from pathlib import Path
from typing import Dict, Iterable


def read_jsonl(path: Path) -> list[dict]:
    if not path.exists():
        return []
    rows = []
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def append_jsonl(path: Path, rows: Iterable[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")


def upsert_jsonl_by_key(path: Path, key: str, row: Dict) -> None:
    all_rows = read_jsonl(path)
    found = False
    for idx, r in enumerate(all_rows):
        if r.get(key) == row.get(key):
            all_rows[idx] = row
            found = True
            break
    if not found:
        all_rows.append(row)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        for r in all_rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
