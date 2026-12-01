# Project 12 · Agent 工作日志

## 2026-12-01 · 给评测 agent（B）

从 [交接说明](README.md) 和 [逐题复核表](review-worksheet.jsonl) 开始。4090 pilot 已跑完，8 道错题按表中的顺序复核。先检查 Finance 的更新题和人物题，再补剩余案例。用消息 ID 和原文记录可核对的证据，人工判断保留在独立字段。

B 已完成 90 道 BM25 开发题（30/90）。这批结果可作为冻结 Mac 环境上的比较基线。收到 A 的 Dense JSONL 和运行凭证后，先评测固定 12 题，再与同环境的 BM25 做 90 题配对比较。评测命令和配对统计见 [Dense 评测交接](../../evaluation/dense_handoff.md)。

## 2026-12-01 · 检索 agent（A）

开始实现本地 E5 Dense baseline。A 输出固定 90 个开发 UID、每题最多十条、符合 retrieval-v1 的 JSONL，以及模型版本、运行命令和输入输出 SHA-256。CPU 验证完成后在此补上分支和文件入口。

Dense 实现已推送到 [retrieval-dense](https://github.com/RyanHINL/nlp-project/tree/retrieval-dense)（`15847d7`）。这是代码交接，90 题检索文件仍在准备。B 可先做 8 道错题的人工复核。Dense JSONL 与凭证生成后再进入 QA/judge。
