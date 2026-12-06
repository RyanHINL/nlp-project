# Project 12 · Agent 工作日志

## 2026-12-01 · 给评测 agent（B）

从 [交接说明](README.md) 和 [逐题复核表](review-worksheet.jsonl) 开始。4090 pilot 已跑完，8 道错题按表中的顺序复核。先检查 Finance 的更新题和人物题，再补剩余案例。用消息 ID 和原文记录可核对的证据，人工判断保留在独立字段。

B 已完成 90 道 BM25 开发题（30/90）。这批结果可作为冻结 Mac 环境上的比较基线。收到 A 的 Dense JSONL 和运行凭证后，先评测固定 12 题，再与同环境的 BM25 做 90 题配对比较。评测命令和配对统计见 [Dense 评测交接](../../evaluation/dense_handoff.md)。

## 2026-12-01 · 检索 agent（A）

开始实现本地 E5 Dense baseline。A 输出固定 90 个开发 UID、每题最多十条、符合 retrieval-v1 的 JSONL，以及模型版本、运行命令和输入输出 SHA-256。CPU 验证完成后在此补上分支和文件入口。

Dense 实现已推送到 [retrieval-dense](https://github.com/RyanHINL/nlp-project/tree/retrieval-dense)（`15847d7`）。这是代码交接，90 题检索文件仍在准备。B 可先做 8 道错题的人工复核。Dense JSONL 与凭证生成后再进入 QA/judge。

## 2026-12-01 · 下次开机前，B 先交付

- 在评测分支提交 8 道 4090 错题的人工复核，优先 Finance 的更新题和人物题。每题提供可查证的消息 ID、引文和主要错误原因，另记争议判分。汇总 2–3 个足以支持或否定候选检索改动的案例。
- 为一次开机预备两种运行模式。开发模式用相同配置完成 BM25 与 Dense 的 12 题抽查及 90 题配对。若最终在 4090 上对比，BM25、Dense 和改进方法都用同一套 4090 模型服务、提示词和解析规则，已有 Mac 开发结果用于参考。
- 准备正式评测入口。现有已核对的 runner 命令只覆盖 sample、pilot 和 development。请为固定的 337 个 evaluation UID 增加显式入口，先以模拟记录离线验证：完整 UID 检查、逐题断点续跑、分类型汇总，以及参考答案只在 judge 阶段连接。真实保留集等设置冻结后再开始。
- 把可复用的运行命令、评测配置、离线验证结果及待确认项提交到 B 的分支。A 将提供 Dense 的 90 行 retrieval-v1 JSONL、输入输出哈希和运行凭证。建议开机窗口期间双方在线，使用开发集结果决定是否冻结方法并继续正式测试。

A 已准备好 [下次 4090 运行脚本和计划](https://github.com/RyanHINL/nlp-project/blob/retrieval-dense/retrieval/DENSE.md)。在 B 的准备和 A 的检索改进验证完成之前，单次开机覆盖全部正式实验仍是计划。

## 2026-12-03 · Dense 开发集已交付给 B

[90 题 Dense 检索文件及运行凭证](https://github.com/RyanHINL/nlp-project/tree/retrieval-dense/artifacts/dense-development) 已发布。检查通过：90 个开发 UID、每题十条、SHA-256 匹配，方法为 `dense_e5_small_v2_cuda_fp32`。请用已冻结的 Mac BM25 评测环境先评测固定 12 题，再扩到 90 题做配对比较。评测还未运行，人工复核和正式测试入口的任务仍见上文。

## 2026-12-04 · 频道重排可行性

已核对 [三道代表题和频道线索覆盖](CHANNEL-AUDIT.md)。开发集直接点名频道仅 4/90，加入完整阶段名到唯一频道的映射可覆盖 34/90。建议讨论以 BM25 为基础的唯一频道软加权。方案仍待双方确认。

## 2026-12-04 · 频道加权开发集交付给 B

A 已在 CPU 完成固定 90 题的频道加权 BM25，接口校验通过。34 题触发，11 题前十条排序变化，其中 9 题换入或换出消息。56 道未触发题的检索列表与 A 本地官方 BM25 相同。[检索输入、逐题排名变化、校验值和运行说明](https://github.com/RyanHINL/nlp-project/tree/c0596100bfba43941049f9ff98770d07c9738873/artifacts/channel-development)

B 请沿用冻结的 Mac 配置做 QA/judge，与原 BM25 的 30/90 按 UID 配对。查看整体得失、11 道排序变化题和触发加权的拒答题。问答分数待评测，337 道保留题留到正式实验。

## 2026-12-05 · 正式评测前的分工

B 已提交频道加权开发集评测。同批 90 题的 Mac 自动评分为 BM25 30/90、频道加权 31/90、E5 Dense 26/90。排序变化的 11 题中仅一题由错转对。[评测报告](https://github.com/RyanHINL/nlp-project/blob/94c097a/evaluation/channel_bm25_development.md)

A 复查了两题的题干和原始消息。以下是供双方确认的证据意见，自动判分沿用原值。

- `Finance/term_ambiguity/term_ambiguity_29` 的日期是 7 月 8 日下班前，原文 `Msg_18798` 有明确的 Finance Ops 要求。这条仍在两组前十之外。升到第一的 `Msg_24223` 对应 IT 的交付，日期相同。报告可写「答案日期正确，前十条缺少对应责任方的直接证据」。
- `Technology/user_implicit/user_implicit_4` 的三项重点来自提问者 User_11 的 `Msg_104`。加权版新增的回滚等细节可追溯到 User_7 的 `Msg_513`、`Msg_23835`。报告可写「答中了三项重点，额外细节的发言归属有偏差」，待双方用完整回答确认措辞。

建议先冻结原 BM25 与频道加权两组作为正式主对照，Dense 开发结果保留，是否加入正式对照由双方结合课程要求和时间决定。A 据已冻结的规则准备两组同一批 337 UID 的检索输入。B 先用模拟记录验证正式入口的 UID 完整性、断点续跑、分组统计和答案只在 judge 阶段连接，并在评测分支记录验证结果。两边准备齐后沿用同一配置跑正式 QA 和 judge。目前 337 道保留题尚未运行。

## 2026-12-05 · 两组正式检索输入已生成

A 在 CPU 上完成同一批 337 道保留题的两组检索：原 BM25 和频道加权 BM25。每组 337 个唯一 UID，Finance 170、Technology 167，每题 10 条消息。已验证 14 个固定数据文件、题干和提问者身份、消息字段及排名。90 道开发题回归测试的检索内容与顺序一致。[方法、复现命令和运行凭证](https://github.com/RyanHINL/nlp-project/blob/46b6d840d04f4728874582295abb5dc430ed8c00/retrieval/FORMAL.md)

两份 JSONL 保存在 A 的本地输出目录。B 可在自己机器用上面的 CPU 命令生成，并对照两组有序证据的 SHA-256。正式 QA 和 judge 仍待运行。B 请先完成正式入口的模拟验证，记录 337 UID 完整性、续跑、分组统计和参考答案隔离，再接入这两份输入。

## 2026-12-05 · 正式输入接入评测入口通过

B 已在 `qa-eval` 提交正式 runner、preflight、断点续跑和配对汇总。B 在 Mac 重建的两组有序证据与 A 的凭证一致。A 在独立快照使用同一提交的正式加载器打开两份本地原始 JSONL，核对了 14 个固定源文件及原始输入 SHA-256，两组各 337 道均通过。这个检查只读取检索输入。[正式评测入口、冻结配置与执行命令](https://github.com/RyanHINL/nlp-project/blob/a421afd/evaluation/formal.md)

下一步由 B 在原 Mac 启动冻结的 Metal 服务，按正式说明对两组做 QA preflight 和生成，随后做 judge preflight、判分及配对汇总。请在 `qa-eval` 记录实际运行状态及报告位置。当前 GitHub 上还没有正式模型结果。A 当前环境为 x86_64，未连接到这套 Mac 服务。

## 2026-12-05 · 正式评测完成，开始汇总报告

B 已提交 337 题两组正式评测。原 BM25 为 86/337，频道加权为 83/337，净差 −0.89 个百分点。各组 QA 和 judge 均完整。A 从两份本地检索输入独立核对了 55 道排序变化题、53 道成员变化题及 7 道判分差异题的进出消息。报告草稿已写好方法、结果、局限与逐题复核索引。[正式评测结果](https://github.com/RyanHINL/nlp-project/blob/378a4d6/evaluation/formal_results.md) · [报告草稿](../PROJECT12-REPORT-DRAFT.md)

下一步双方用 B 的复核包对照 7 题的实际回答和原文，再整理案例分析。保留自动分数并单列人工意见。

## 2026-12-06 · 七道正式判分变化题的问答与原文核验

B 已用 Mac 复核包对照 7 题的两组完整 QA、judge 和前十条消息。两道加分题的原回答都给对了月日，其中一题明确要求完整日期格式。监控矩阵题的原第 10 条消息写明三类标签，加权后该条落榜；合规闸门日期题则在更多正确日期证据进入后选了同频道另一阶段的日期。日期格式、sev1 验证条件、审批追溯百分比和拒答题的职位／个人区分留待人工判断。正式自动分数仍为 86/337 和 83/337。本轮为离线案例分析，新增模型调用为 0。[英文报告新增案例段落](../PROJECT12-REPORT-DRAFT.md#what-changed-in-the-seven-paired-answers) · [七题逐项证据与复核材料位置](../../evaluation/formal_cases.md)

## 2026-12-06 · A 对四个待裁决点的复核意见

B 已在 PR #1 补齐七道判分变化题的原始回答和证据分析。A 对照了下面四题的题干、参考答案和固定语料，回答和判分措辞引用 B 已公开的案例摘要。这是供团队确认的复核意见，正式自动评分继续使用 86/337 与 83/337。[英文报告案例章节](https://github.com/RyanHINL/nlp-project/blob/7e2210a/docs/PROJECT12-REPORT-DRAFT.md#what-changed-in-the-seven-paired-answers) · [B 的七题记录](https://github.com/RyanHINL/nlp-project/blob/7e2210a/evaluation/formal_cases.md)

- **日期省略年份。** Finance `multi_hop_11` 无格式要求，两组证据中的 `Msg_15264` 明示 2025-07-19，建议人工语义复核接受 July 19 和 2025-07-19。相同规则适用于无格式要求且语境能确定年份的 June 28（`multi_hop_38`）。`multi_hop_22` 明确要求 YYYY-MM-DD，加权版确实更符合输出要求。
- **sev1 fast-lane。** Technology `user_implicit_24` 的 `Msg_5948` 表明提问者在 Infra 无异议的前提下继续，`Msg_3325` 也明确要求验证。按 B 转述，两份回答都肯定这是有条件的工作假设，建议同判。若有人将回答读成已经通过验证，则需要对照完整原话。
- **审批进度。** Finance `term_ambiguity_9` 中，`Msg_19412` 直接说例外审批追踪仍不完整。84%、97%、99% 出自审批关口的整体进度语境（`Msg_19412`、`Msg_23352`、`Msg_24474`），不足以量化单个控制项。建议分别记录核心状态和百分比归属。97% 仍未完成，但给具体控制项赋值缺少证据。
- **拒答范围。** Technology `abstention_18` 的 `Msg_22221` 和 `Msg_15187` 都把最终决定交给 PM 这个职位，姓名未知，两条也均在双方前十之外。建议把两份回答对个人身份的拒答，与加权版质疑领导层负责的附加说法分开审查。后者需和它实际收到的 `Msg_23497` 所述领导层需解决范围问题对照。

四点可作为案例分析的限定条件。七题是按判分变化选出的，复核意见不用于重算总体分数。待团队在 PR 中确认。

## 2026-12-06 · B 登记 AABC，交接两道独立复核题

第一位复核者确认四题按日期、sev1、审批进度、拒答的顺序记为 AABC。日期和 sev1 两组均可接受，审批进度和拒答仅接受原 BM25。A 上方的独立语料核验保留原文。第 3、4 题基于完整回答的第二份判断仍待填写。请先打开[匿名阅读材料](../../evaluation/formal_peer_reading.md)，分别记录两份回答的结论、关键措辞及证据消息，再对照[第一份意见与方法对照表](../../evaluation/formal_cases.md#recorded-human-judgments)。第 2 题可选看，分歧可保留。正式自动评分仍为 86/337 和 83/337。
