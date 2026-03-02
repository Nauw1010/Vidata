import argparse
import json
from pathlib import Path

from .collectors.pexels import PexelsCollector
from .config import PipelineConfig
from .dedup.file_hash import sha256_file
from .dedup.perceptual import phash_first_frame
from .io import append_jsonl, read_jsonl, upsert_jsonl_by_key
from .normalization.ffmpeg import normalize_video
from .schemas import validate_instance
from .tagging.openai_tagger import OpenAITagger


def cmd_collect(args):
    cfg = PipelineConfig()
    if args.source != "pexels":
        raise ValueError("Only pexels is implemented")
    if not args.api_key:
        raise ValueError("--api-key required")
    collector = PexelsCollector(api_key=args.api_key, timeout_sec=cfg.timeout_sec)
    existing = {r["video_uid"] for r in read_jsonl(cfg.metadata_path)}
    downloaded, page = 0, 1
    while downloaded < args.target_count:
        items = collector.search(args.query, args.per_page, page)
        if not items:
            break
        for item in items:
            meta = collector.to_metadata(item, {"query": args.query, "page": page, "per_page": args.per_page})
            if meta["video_uid"] in existing:
                continue
            if meta["license_status"] != "approved":
                meta["status"] = "skipped"
                meta["skip_reason"] = "license_unknown"
            else:
                out = collector.download(item, cfg.raw_root / "pexels")
                meta["raw_path"] = str(out)
                meta["status"] = "downloaded"
                downloaded += 1
            validate_instance("metadata", meta)
            upsert_jsonl_by_key(cfg.metadata_path, "video_uid", meta)
            existing.add(meta["video_uid"])
            if downloaded >= args.target_count:
                break
        page += 1


def cmd_normalize(args):
    cfg = PipelineConfig()
    rows = read_jsonl(cfg.metadata_path)
    for row in rows:
        if row.get("status") in {"normalized", "tagged"} and row.get("processed_path") and Path(row["processed_path"]).exists():
            continue
        raw = row.get("raw_path")
        if not raw or not Path(raw).exists():
            continue
        out = cfg.processed_root / f"{row['video_uid'].replace(':', '_')}.mp4"
        result = normalize_video(Path(raw), out, seed=cfg.seed)
        if result["status"] == "skipped":
            row["status"] = "skipped"
            row["skip_reason"] = result["skip_reason"]
        else:
            row.update({"processed_path": str(out), "duration_processed_sec": result["duration"], "width": result["width"],
                        "height": result["height"], "fps": result["fps"], "video_codec": result["video_codec"],
                        "audio_codec": result["audio_codec"], "status": "normalized"})
        validate_instance("metadata", row)
        upsert_jsonl_by_key(cfg.metadata_path, "video_uid", row)


def cmd_dedup(args):
    cfg = PipelineConfig()
    rows = read_jsonl(cfg.metadata_path)
    seen_hash, seen_phash = {}, {}
    for row in rows:
        p = row.get("processed_path")
        if not p or not Path(p).exists():
            continue
        digest = sha256_file(Path(p))
        row["sha256"] = digest
        if digest in seen_hash:
            row["is_duplicate"] = True
            row["duplicate_of"] = seen_hash[digest]
        else:
            seen_hash[digest] = row["video_uid"]
        if args.enable_phash and not row.get("is_duplicate"):
            ph = phash_first_frame(Path(p))
            row["phash"] = ph
            if ph and ph in seen_phash:
                row["is_duplicate"] = True
                row["duplicate_of"] = seen_phash[ph]
            elif ph:
                seen_phash[ph] = row["video_uid"]
        validate_instance("metadata", row)
        upsert_jsonl_by_key(cfg.metadata_path, "video_uid", row)


def cmd_tag(args):
    cfg = PipelineConfig()
    meta = read_jsonl(cfg.metadata_path)
    existing = {r["video_uid"] for r in read_jsonl(cfg.labels_path)}
    tagger = OpenAITagger(dry_run=args.dry_run)
    buf = []
    for row in meta:
        if row.get("status") not in {"normalized", "tagged"} or not row.get("processed_path"):
            continue
        uid = row["video_uid"]
        if uid in existing and not args.force:
            continue
        label = tagger.tag_video(uid, Path(row["processed_path"]))
        validate_instance("labels", label)
        buf.append(label)
        row["status"] = "tagged"
        upsert_jsonl_by_key(cfg.metadata_path, "video_uid", row)
    if buf:
        append_jsonl(cfg.labels_path, buf)


def cmd_export(args):
    cfg = PipelineConfig()
    rows = [r for r in read_jsonl(cfg.metadata_path) if r.get("status") in {"normalized", "tagged"} and not r.get("is_duplicate") and r.get("license_status")=="approved" and r.get("processed_path")]
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")


def main():
    parser = argparse.ArgumentParser(prog="vidata")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("collect")
    p.add_argument("--source", default="pexels")
    p.add_argument("--query", default="nature")
    p.add_argument("--target-count", type=int, default=20)
    p.add_argument("--per-page", type=int, default=20)
    p.add_argument("--api-key", default=None)
    p.set_defaults(func=cmd_collect)

    p = sub.add_parser("normalize")
    p.set_defaults(func=cmd_normalize)

    p = sub.add_parser("dedup")
    p.add_argument("--enable-phash", action="store_true")
    p.set_defaults(func=cmd_dedup)

    p = sub.add_parser("tag")
    p.add_argument("--dry-run", action="store_true", default=True)
    p.add_argument("--force", action="store_true")
    p.set_defaults(func=cmd_tag)

    p = sub.add_parser("export")
    p.add_argument("--output", type=Path, default=Path("exports/final_manifest.jsonl"))
    p.set_defaults(func=cmd_export)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
