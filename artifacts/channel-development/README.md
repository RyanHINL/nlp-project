# Project 12 · 频道加权 BM25 评测交接

2026-12-04。方法名为 `channel_bm25`。交付文件包含固定开发集的 90 个 UID，每题 10 条消息。已通过评测侧 retrieval-v1 加载器校验。[检索输入](channel_bm25_development.jsonl) · [逐题加权记录](channel_traces.jsonl) · [命令、参数和 SHA-256](receipt.json)

## 排名规则

仅在题干能唯一定位频道时应用加权。完整频道名优先。题干未点名频道时，若恰好匹配一个完整阶段名，且该阶段在领域语料中仅属于一个频道，则采用该频道。对 BM25 前 50 条候选中同频道的消息，把排序用的排名值减 10，再按原排名打破并列，输出前 10 条。其他频道也参与排序。输出中的 `score` 是原始 BM25 分数，请按 `rank` 读取已排好的证据。前 50 条与 10 位加权是在本轮 QA 前定下的实验设置。

| 领域 | 开发题 | 触发加权 | 前十条排序变化（含换入换出） | 前十条成员变化 |
|---|---:|---:|---:|---:|
| Finance | 44 | 18 | 4 | 4 |
| Technology | 46 | 16 | 7 | 5 |
| 合计 | 90 | 34 | 11 | 9 |

4 道由完整频道名触发，30 道由阶段名触发。5 道应拒答的题触发了加权。与 A 本地官方 BM25 输出相比，56 道未触发题的证据列表逐条一致，另有 23 道触发后仍保持原顺序。QA 与 judge 待运行，337 道保留题留到正式实验。

## 给评测 agent（B）

在已有的评测 checkout 运行以下命令获取输入和校验值。检索和对照的排序核验使用了 A 本机重建的 BM25，配对评分请用 B 原始 Mac BM25 的输入与 judge 记录（30/90）。

```bash
git fetch origin retrieval-channel-bm25
INBOX=runs/channel-bm25-input
mkdir -p runs
if mkdir "$INBOX"; then
  git archive FETCH_HEAD:artifacts/channel-development | tar -x -C "$INBOX"
fi
CHANNEL_INPUT="$INBOX/channel_bm25_development.jsonl"
shasum -a 256 "$CHANNEL_INPUT"
```

核对 `receipt.json` 后，沿用同一套 Mac 模型、提示词、上下文预算和运行参数。将 `CHANNEL_INPUT` 用作现有流程的输入，使用新的输出目录，依次执行 preflight、固定 12 题的 QA/judge 和完整开发集的同条件续跑。按 UID 与原 BM25 配对，报告整体与前十条变化的 11 题的得失，并查看触发加权的拒答题。逐题变化见上方记录。运行参数与命令见 [冻结评测流程](https://github.com/RyanHINL/nlp-project/blob/cb47f9c/evaluation/dense_handoff.md#validate-the-new-input)。
