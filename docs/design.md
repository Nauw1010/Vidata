# 免费短视频数据集采集与标注流水线设计文档

## 1. 目标与阶段

本项目目标是在合规前提下，从 Pexels、Pixabay、Mixkit、Videvo 收集公开视频，并构建 5000 条、每条 3–5 秒、统一编码规格的数据集。

交付分阶段：
1. **设计先行**（本文件）：目录结构、数据流、schema、平台字段可得性、合规风险。
2. **Pexels E2E Demo**：先跑通下载 20 条 → 规范化 → metadata。
3. 扩展其他平台（以官方 API + license 可判定为前提）。
4. 接入 dedup 与可插拔标签器。

## 2. 目录结构

```text
.
├─ docs/
│  └─ design.md
├─ schemas/
│  ├─ metadata.schema.json
│  └─ labels.schema.json
├─ data/
│  ├─ raw/<source>/
│  └─ processed/
├─ src/video_dataset_pipeline/
│  ├─ cli.py
│  ├─ config.py
│  ├─ models.py
│  ├─ io.py
│  ├─ collectors/
│  │  ├─ base.py
│  │  ├─ pexels.py
│  │  ├─ pixabay.py
│  │  ├─ mixkit.py
│  │  └─ videvo.py
│  ├─ normalization/ffmpeg.py
│  ├─ dedup/
│  │  ├─ file_hash.py
│  │  └─ perceptual.py
│  ├─ tagging/
│  │  ├─ base.py
│  │  └─ openai_tagger.py
│  └─ schemas.py
├─ tests/
│  ├─ test_schema_validation.py
│  ├─ test_normalize.py
│  └─ test_resume.py
└─ README.md
```

## 3. 数据流

1. `collect`
   - 读取 source 配置与查询参数。
   - 调官方 API 检索视频条目。
   - **先验 license 检查**：必须可自动判定为免费可用/可商用/无需额外署名（或平台标准免费许可可商用）。
   - 通过后下载到 `data/raw/<source>/`。
   - 逐条写入/更新 `metadata.jsonl`（状态为 `downloaded`）。
   - 断点续跑：若 `video_uid` 已存在且原始文件存在则跳过。
2. `normalize`
   - 输入 raw 视频。
   - 时长 <3 秒：丢弃并记录 `skip_reason=too_short`。
   - 时长 >5 秒：用固定 seed 的中段随机裁剪到 5 秒（可复现）。
   - 输出到 `data/processed/`，统一参数：`1280x720, 24fps, H.264`，音频默认保留 AAC。
   - 更新 metadata（状态 `normalized` + 输出参数）。
3. `dedup`
   - 必选：文件 hash 去重（SHA256）。
   - 可选：感知去重（首帧 pHash；可扩展 embedding）。
   - 标记重复样本，导出保留列表。
4. `tag`
   - 对 processed 视频逐条产出结构化标签 `labels.jsonl`。
   - 支持 dry-run（不调用模型，输出规则化占位标签）。
   - 标签器可插拔（默认 OpenAI 兼容后端）。
5. `export`
   - 按过滤条件导出最终清单（如非重复、已标注、合规完整）。

## 4. 统一 Metadata Schema（先定义后实现）

定义见：`schemas/metadata.schema.json`。

关键字段：
- 唯一主键：`video_uid`（`<source>:<platform_video_id|hash>`）
- provenance：`source`, `source_video_id`, `source_url`, `author`, `source_tags`
- 合规：`license_type`, `license_text`, `license_url`, `license_status`（`approved/rejected/unknown`）
- 抓取上下文：`downloaded_at`, `request_params`
- 处理结果：`raw_path`, `processed_path`, `duration_raw_sec`, `duration_processed_sec`, `status`, `skip_reason`
- 去重：`sha256`, `phash`, `is_duplicate`, `duplicate_of`

## 5. Labels Schema（先定义后实现）

定义见：`schemas/labels.schema.json`。

字段覆盖用户要求：`caption`, `scene`, `location_type`, `time_of_day`, `weather`, `primary_subjects`, `secondary_objects`, `actions`, `camera_motion`, `shot_type`, `style`, `text_in_video`, `sensitive_content`, `confidence`, `model_info`。

约束：
- 枚举字段有严格 enum + `unknown` 兜底。
- 文本字段可空规则明确（`text_in_video` 可空字符串）。
- `confidence` 为 `[0,1]` 浮点。

## 6. 各平台字段可得性与合规策略

### Pexels（优先）
- 可得：视频 ID、URL、作者、tags（部分接口）、视频文件列表、时长。
- license：平台条款通常在 API 文档/站点统一描述，不一定每条资源独立字段。
- 策略：配置中显式指定 `license_policy=pexels_free_api_terms`，并将条款 URL 写入 metadata；若 API 响应无法确认资源属于可用集合则跳过。

### Pixabay（可选扩展）
- 可得：ID、pageURL、user、tags、duration。
- license：通常有 Pixabay License（平台级）。
- 策略：仅在 API 返回字段可映射到已知 Pixabay License 时下载；否则跳过。

### Mixkit（可选）
- 自动化接口能力有限，字段标准化程度较弱。
- license：多为站点说明文本，若无法通过官方 API 稳定获取 machine-readable 字段。
- 策略：默认禁用自动采集；可手工白名单导入，metadata 标记来源与人工审核。

### Videvo（可选）
- 不同资源可能有不同许可层级（含需署名/付费素材）。
- 策略：只有在条目级许可字段明确满足“免费商用且无需额外限制”才允许；否则默认跳过。

## 7. 合规风险与默认策略（严格）

- **默认拒绝**：任何 `license` 信息不明确、抓取失败、字段缺失导致无法判断时，直接 `skip`。
- 日志与统计输出 `skip_reason`（如 `license_unknown`, `license_restricted`, `duration_too_short`）。
- metadata 中保留原始条款文本/URL，便于追溯审计。

## 8. 断点续跑与幂等

- 下载幂等：按 `video_uid` + 文件存在性判断。
- 转码幂等：若 `processed_path` 已存在且 ffprobe 参数符合目标编码，则跳过。
- 标注幂等：若 labels 中已有 `video_uid` 且非 `--force` 则跳过。

## 9. 配置与可扩展

- 全局配置支持：并发、重试、速率限制、seed、输出目录、API keys。
- 新 source 扩展点：实现 `BaseCollector.search()` 与 `BaseCollector.download()`。
- 新标签器扩展点：实现 `BaseTagger.tag_video()`。

