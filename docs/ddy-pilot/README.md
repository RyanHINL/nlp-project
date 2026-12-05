# Project 12 交接 · 4090 pilot 与 Dense baseline

2026-12-01。4090 上固定 12 道开发题的 BM25 → Qwen2.5-7B BF16 → Qwen judge 流程已完成。两个阶段各成功 12 次，模型评委判对 4/12。人审待做。队友已经完成 [90 题 Mac BM25 基线](../../evaluation/bm25_development.md)（30/90）和机器辅助证据初筛。本次复核优先解决关键争议。

## 队友负责的交付

1. 从 [逐题复核表](review-worksheet.jsonl) 开始，先看下面的前两题，再看剩余六道 4090 错题。复制为 `docs/ddy-pilot/reviewed-cases.jsonl`，保留 UID、case hash、原答案和官方判分。只填写 `review` 字段。
2. 每题给一个主要判断和对应的消息证据。将 `status` 改为 `reviewed`，按评测模块的规则填写 `category`、`explanation` 和 `evidence`。先核对 top-10 的完整原文；判定漏检时还要找到 top-10 外的支持消息。用 `python -m scripts.fetch_data` 恢复官方语料，通过题目域和 `msg_node` 查询。表里是定位用的截断摘录。
3. 将复核结果和一段简短结论提交到队友自己的分支。结论列出复核分母、主要错误类别的数量、支持检索改进的 2–3 个实例、仍有争议的评委判分。官方评分保持原值，人审结论单独记录。
4. 收到 A 的 Dense 检索文件后，按 [Dense 开发集交接](../../evaluation/dense_handoff.md) 核对 UID、排名、设置和哈希。若沿用已完成的 Mac BM25，Dense 问答与评分也使用同一套冻结的 Mac 部署。若改用 4090，则在 4090 上跑同批 BM25 和 Dense，单独报告。先跑相同的 12 题，通过后做 90 道开发题的逐题对照。

| 顺序 | 题目 UID | 优先核对的证据 |
|---|---|---|
| 1 | `Finance/knowledge_update/knowledge_update_10` | 查 rank 1 的 Msg_3764，核对批准者和归档对象。Mac pilot 判对，4090 pilot 判错，比较实际答案与理由。 |
| 2 | `Finance/user_implicit/user_implicit_8` | 查提问者在 rank 6 的 Msg_12092，与 rank 1 及其他发言区分。检查是否属于回答归属错误。 |
| 3 | `Finance/temporal/temporal_32` | 查原对话 Msg_22075，核对日期和 top-10 的证据。 |
| 4 | `Finance/term_ambiguity/term_ambiguity_41` | 查原对话 Msg_21394 与回复 Msg_21702，核对 owner 的提交日期。 |
| 5 | `Technology/knowledge_update/knowledge_update_13` | 查 rank 1 的 Msg_3148，核对评委是否正确解释了显式批准规则。 |
| 6 | `Technology/temporal/temporal_16` | 查 rank 1 的 Msg_19501，判断时间戳和 Thursday 是否足以回答。 |
| 7 | `Technology/user_implicit/user_implicit_25` | 比较 rank 9 的 Msg_28553 与原对话 Msg_24664、Msg_27584。 |
| 8 | `Technology/term_ambiguity/term_ambiguity_5` | 比较 rank 5 的 Msg_7644 与原对话 Msg_14460，核对项目群和日期。 |

证据填写示例使用 `domain`、`msg_node`、`quote`，以及 `source: retrieved` 时对应的 `rank`，或使用 `source: conversation`。类别见 [评测说明](../../evaluation/README.md)。参考答案仅用于离线复核或 judge，表格不能用作检索或回答模型的输入。

## A 的下一份交付

A 负责实现单一固定 embedding 的 Dense、仅用消息正文建立索引、沿用现有查询构造、输出 90 条开发题的 retrieval-v1 JSONL，每题最多 10 条。交付时附文件 SHA-256、embedding 和 tokenizer revision、数据清单哈希、生成命令与检索代码 commit。可以先 CPU 检查数据、接口和少量 embedding。B 的复核可同时进行。现阶段只用开发题，337 道保留题等两种 baseline 和改进方法设置冻结后再跑。

这一轮 4090 分数用于迁移和诊断。两套运行时不同，4/12 与 5/12 的差值不用于估计检索效果。逐题文件仅包含开发样例与复核需要的字段，完整模型请求和技术日志保留在各自实验包中。
