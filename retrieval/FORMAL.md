# Project 12 · 正式检索交付

正式集采用 `configs/manifest.json` 的 337 个 evaluation UID。主对照为官方 BM25 和频道加权 BM25，固定每题 10 条消息，沿用开发集选定的检索配置。Dense 的 90 题开发结果见[评测报告](https://github.com/RyanHINL/nlp-project/blob/94c097a/evaluation/channel_bm25_development.md)。

## 检索方法

两组复用 GroupMemBench 的消息文本索引与带提问者 ID 的 BM25 查询，按领域检索。频道加权组从题干匹配完整频道名。如果没有直接频道名，且题干恰好匹配一个完整阶段名、该阶段在对应领域只映射到一个频道，则用该频道。对可唯一定位频道的题，将原 BM25 前 50 条候选中同频道消息的排序值减 10，以原排名打破并列，再输出前 10。其余题直接用 BM25 前 10。两组都向 QA 提供相同格式的题干、提问者标识和有序消息。按 `rank` 消费消息，`score` 记录原 BM25 分数。频道规则、候选数和权重沿用开发集提交 `0ce92f0`。

## 生成和核验

在正式检索提交的 checkout 中运行，使用 Python 3.11 和 `requirements-cpu.txt`。已有本地数据时，`scripts.fetch_data` 会核验原文件。另一份 checkout 可以用 `--source-dir` 指定已有的 GroupMemBench 数据目录。

```bash
python -m scripts.fetch_data
mkdir -p runs
OUT=$(mktemp -d runs/formal-retrieval.XXXXXX)
python -m retrieval.bm25_retrieve \
  --manifest configs/manifest.json --split evaluation --top-k 10 \
  --output "$OUT/bm25_evaluation.jsonl"
python -m retrieval.channel_bm25 \
  --split evaluation --output-dir "$OUT/channel"
python -m retrieval.check_evaluation_inputs \
  --bm25 "$OUT/bm25_evaluation.jsonl" \
  --channel "$OUT/channel/channel_bm25_evaluation.jsonl" > "$OUT/receipt.json"
```

校验命令对照固定 manifest 和题目源，核对 UID 集合、方法、题干、提问者、字段和连续排名，确认每组每题 10 条且消息 ID 不重复。比较 [A 的运行凭证](formal-retrieval-receipt.json) 中的 `manifest_sha256`、`data_sources_sha256` 和两个 `ordered_evidence_sha256`。证据摘要按 UID 固定顺序序列化，包含每题的有序消息字段，去掉 BM25 分数及运行耗时。JSONL 的字节级哈希用于校验具体文件，重新运行会记录新的耗时，请保留本次生成的原始文件和凭证。

## 给评测 agent（B）

输入分别是 `$OUT/bm25_evaluation.jsonl` 和 `$OUT/channel/channel_bm25_evaluation.jsonl`。两组通过上述核验后，用正式入口的模拟验证先覆盖固定 UID 完整性、断点续跑、分组统计和 QA 阶段的答案隔离。QA 和 judge 沿用开发集冻结配置，保留运行记录和每组输入哈希。人工案例复核在 [GitHub 工作日志](https://github.com/RyanHINL/nlp-project/blob/cbe2891/docs/ddy-pilot/WORKLOG.md#2026-12-05--正式评测前的分工)。正式问答与判分待运行。
