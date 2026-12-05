# Project 12 团队交接

## 2026-12-05 · 337 道正式题的问答和判分已完成

A 已用 B 的正式入口复验两份原始检索文件。B 在开发集冻结的 Mac 环境中对两种方法逐题独立问答和判分，共完成 1,348 次真实请求。按官方规则，本地 judge 给原 BM25 **86/337**，给频道加权 BM25 **83/337**。双方都对 81 题，仅原版对 5 题，仅加权版对 2 题，双方都错 249 题。55 道输入变化题包含了全部 7 道判分变化。Dense 的评测范围为开发集 90 题。[A 的输入复验](https://github.com/RyanHINL/nlp-project/blob/e01b5e1d251820d787515eb0999788cb2a0ba6e4/docs/ddy-pilot/WORKLOG.md) · [正式结果、7 题清单与复核包校验值](../evaluation/formal_results.md)

写报告时可分别引用开发集与正式集的数据。要检查哪条检索证据改变了回答，可从正式报告中的 7 个 UID 开始，在 B 的 Mac 上的 `results/formal-mac-001-review.zip` 中按 UID 对照两组原始请求、回答与判分。人工意见另行记录。

## 2026-12-04 · 频道加权 BM25 已完成问答与评测

A 在 `0ce92f0` 实现频道加权，在 `c059610` 交付 90 题的检索结果。B 已用冻结的 Mac 配置完成同批 90 题的独立问答和判分。按官方规则汇总，原 BM25 为 **30/90**，频道加权为 **31/90**，E5 Dense 为 **26/90**。34 道触发题中有 11 道实际改变前十条，在这 11 道上从 **4/11 到 5/11**。79 道相同输入的独立对照中，原始回答与判分全部相同；5 道触发的拒答题两组均判对。[频道加权结果与复现命令](../evaluation/channel_bm25_development.md) · [A 的检索凭证](https://github.com/RyanHINL/nlp-project/tree/c0596100bfba43941049f9ff98770d07c9738873/artifacts/channel-development)

**报告前请一起核对两题。** 唯一增分的 `Finance/term_ambiguity/term_ambiguity_29` 得到了正确日期，但升至第 1 条的 `Finance/Msg_24223` 将交付指派给 IT，明确点名 Finance Ops 的 `Finance/Msg_18798` 仍在两组前十之外。两组均判对的 `Technology/user_implicit/user_implicit_4` 新回答加入了其他成员的上线和回滚安排。请按原文分别记录对日期和发言归属的人工意见。双方可以据此写完方法与结果，并决定正式评测采用哪些已冻结的方法。337 道保留题仍未运行。[逐题证据与待人审说明](../evaluation/channel_cases.md)

## 2026-12-04 · BM25 和 Dense 开发集结果已齐

A 的 Dense 检索交付在 `retrieval-dense` 的 `aa326d6`。B 已在 `qa-eval` 的 `f7b7237` 提交配对结果。两种方法使用同一批 90 道开发题、每题原排序前 10 条消息，以及同一套 Mac 上的 Qwen2.5-7B-Instruct BF16 问答和评判配置。两边均有 90 份回答和 90 份判分。复核和写报告现在就能开始，无需开点动实例。[A 的检索文件和运行凭证](https://github.com/RyanHINL/nlp-project/tree/aa326d6c9083a90e835c2baa948757fbc4384b6b/artifacts/dense-development) · [B 的评测命令和冻结配置](../evaluation/dense_handoff.md)

**可直接写进报告的结果。** 按官方规则汇总，本地 judge 给 BM25 **30/90（33.33%）**，给 Dense **26/90（28.89%）**。按同一题配对，双方都对 15 题，仅 BM25 对 15 题，仅 Dense 对 11 题，双方都错 49 题。Finance 的判对数从 16/44 到 17/44，Technology 从 14/46 到 9/46。这些是开发集自动评分。两种方法判分不同的 26 题已有原文核对笔记，人工裁决仍待填写。[分题型结果与配对案例](../evaluation/dense_development.md) · [BM25 基线与失败分析](../evaluation/bm25_development.md)

### 请两人一起确认的三题

| 问题 UID | 可核对的证据 | 需要回答的问题 |
|---|---|---|
| `Finance/term_ambiguity/term_ambiguity_28` | 两种方法的第 2 条均为 `Finance/Msg_23218`，20:52 仍称变更在进行。只有 Dense 取得 22:07 的冻结决定 `Finance/Msg_23861`，排第 3。 | 较晚消息是否改变了同一项变更的状态？可作为 Dense 找到关键更新的例子。 |
| `Technology/multi_hop/multi_hop_24` | BM25 第 7 条 `Technology/Msg_27529` 给出例外流程负责人和最后获批的 schema hash。Dense 前十条均未来自题目指定的项目阶段。 | 该消息是否同时支持所需的两项信息？可作为 BM25 保留项目上下文的例子。 |
| `Finance/term_ambiguity/term_ambiguity_43` | Dense 第 1 条 `Finance/Msg_10725`、最终回答和参考答案均指出由 Finance Ops 决定，judge 却称答案漏掉该角色。 | 请比对完整答案中的其余要求，单列“同意判分／疑似误判／暂不能确定”及理由，保留自动评分原值。 |

GitHub 上的结果报告足够核对以上摘要。需要完整上下文时，请向 B 取已校验的 `results/dense-real-development-001-review.zip`（保存在 B 的 Mac）。解压后，`paired/paired-review.jsonl` 有 90 题笔记；`dense/input.jsonl` 和 `bm25/input.jsonl` 可按 UID 查看双方实际收到的全部消息。压缩包 SHA256 见[结果报告末尾](../evaluation/dense_development.md#reproduce-and-inspect)。

### 下一步分工

- **A 写检索方法，双方选一项改动。** 可先讨论在问题明确点名频道时，用频道匹配调整候选排名，检验能否找回同频道的关键消息。配对报告还列出 BM25 与 Dense 的排名融合，可作互补性对照；融合本身不使用说话人或群组信息。选定方案后，A 交付同一批 90 UID 的 top-10 检索文件、方法名及校验值，B 沿用冻结配置进行配对评测。
- **B 写结果与失败分析，双方补人工意见。** 另有一份独立的 4090 BM25 pilot（4/12）。有 8 道自动判错题待人审，可从 `Finance/knowledge_update/knowledge_update_10` 第 1 条 `Finance/Msg_3764` 的归档对象，以及 `Finance/user_implicit/user_implicit_8` 第 6 条 `Finance/Msg_12092` 的发言归属开始。按表内 UID 和 case hash 填写独立的 `review` 字段。4090 pilot 单列报告。[4090 逐题复核表](https://github.com/RyanHINL/nlp-project/blob/f5a6e432fb8360095e57a876e3220d084831bfd6/docs/ddy-pilot/review-worksheet.jsonl)
- **正式评测前由 B 准备入口。** 现有入口覆盖 sample、pilot 和 development。按此前交接，下一步先用模拟记录离线验证正式入口的 UID 完整性、断点续跑、分组统计和参考答案隔离。337 道保留题仍未运行；双方选定方法并冻结正式配置后再安排。[团队原工作日志](https://github.com/RyanHINL/nlp-project/blob/f5a6e432fb8360095e57a876e3220d084831bfd6/docs/ddy-pilot/WORKLOG.md)

---

以下保留项目启动时的分工和通用交接约定。

## A：你／retrieval 分支
已完成：官方 BM25、固定数据、输出格式。
下一项：本地 embedding 下载与缓存、Dense Retrieval，输出相同 JSONL。保持 content-only baseline。先不要随意设计复杂图或根据测试集调参。

## B：队友／qa-eval 分支
已完成输入：两个真实 BM25 开发样例；可用 CPU 命令重建全部 90 个开发结果。
下一项：本地模型接口、官方 QA/judge 提示词与评分流程。先跑少量开发问题，验证解析和评分，再批量运行。question/answer 从原始文件按 uid 连接，answer 仅供 judge。

## 共同
先检查每类至少 2 个开发案例，区分检索缺证据和回答错误；再选一种小改进。共同写报告，A 写方法，B 写结果与失败分析。最终相互检查。

## 每次交接只写这些
- 分支和 commit
- 修改的模块及接口影响
- 运行命令和配置
- 结果位置（HPC 路径）与是否完整
- 测试结果、已知限制、下一步

不要传 SSH 私钥/密码，不复制整个 agent 聊天作为唯一交接。HPC 使用各自 checkout，共享只读模型缓存；正式 GPU 作业统一登记，避免重复运行。
