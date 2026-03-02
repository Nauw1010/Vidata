# Vidata: 免费短视频数据集采集与标注流水线

本仓库实现一个可复现的数据工程流水线，用于从公开免费视频平台收集短视频并生成训练用元数据/标签。

## 当前实现状态

- ✅ 设计文档（schema 优先）
- ✅ Pexels 端到端流程（下载→规范化→metadata）
- ✅ CLI 命令：`collect`, `normalize`, `dedup`, `tag`, `export`
- ✅ 断点续跑/幂等（下载、转码、标注）
- ✅ 文件级 hash 去重 + 可选 pHash
- ✅ 标签 JSON Schema + 10 条样例
- ⚠️ 其他平台（Pixabay/Mixkit/Videvo）为可选扩展骨架，默认未开启自动化

## 快速开始

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e .[test]
```

> `normalize`/`dedup(phash)` 需要 `ffmpeg` 与 `ffprobe`。

### 1) 采集（Pexels）

```bash
export PEXELS_API_KEY=your_key
vidata collect --source pexels --query "nature" --target-count 20 --per-page 20
```

输出：
- 原始视频：`data/raw/pexels/*.mp4`
- 元信息：`metadata.jsonl`

### 2) 规范化

```bash
vidata normalize
```

规范化规则：
- `<3s` 丢弃；`>5s` 按固定 seed 可复现随机裁 5 秒。
- 输出统一：`1280x720, 24fps, H.264`，音频默认 AAC 保留。

### 3) 去重

```bash
vidata dedup
# 可选感知去重
vidata dedup --enable-phash
```

### 4) 标签

```bash
# 默认 dry-run，便于离线联调
vidata tag --dry-run
```

### 5) 导出

```bash
vidata export --output exports/final_manifest.jsonl
```

## 配置项（当前版本）

`src/video_dataset_pipeline/config.py`:
- `seed`：裁剪随机种子（保证可复现）
- `max_retries`/`timeout_sec`/`qps`
- `data_root`, `metadata_path`, `labels_path`

## Schema

- Metadata: `schemas/metadata.schema.json`
- Labels: `schemas/labels.schema.json`
- 标签样例：`docs/label_examples.jsonl`

## 合规策略（默认严格）

- 仅允许可自动判定许可状态为 `approved` 的资源下载。
- 许可字段不明确（`unknown`）默认跳过，并写入 `skip_reason=license_unknown`。
- 每条样本记录 provenance：source、原始 URL、视频 ID、作者、tags、license 文本/URL、请求参数、下载时间。

## 扩展新 source

1. 继承 `collectors/base.py::BaseCollector`
2. 实现：
   - `search(query, per_page, page)`
   - `to_metadata(item, request_params)`
   - `download(item, output_dir)`
3. 在 `cli collect` 中接入并增加 license 判定映射。

## 扩展新标签器

1. 继承 `tagging/base.py::BaseTagger`
2. 实现 `tag_video(video_uid, video_path)` 返回符合 `labels.schema.json` 的 dict
3. 在 `cli tag` 命令中注入新的 tagger

## 测试

```bash
pytest -q
```

覆盖：
- schema 校验
- normalize 输出参数
- 断点续跑（upsert 幂等）

## 设计文档

详见 `docs/design.md`。
