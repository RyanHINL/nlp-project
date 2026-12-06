# 开发集频道线索与代表题核对

2026-12-04。核对范围是固定 90 道开发题和对应领域的原始聊天。Mac 同环境比较使用队友在 [cb47f9c 的交接](https://github.com/RyanHINL/nlp-project/blob/cb47f9c/docs/HANDOFF.md) 中报告的 BM25 30/90、Dense 26/90。4090 的 28/90 与 22/90 保留为各自环境的结果。

| 域 | 开发题 | 直接匹配完整频道名 | 匹配到至少一个完整阶段名 | 可唯一定位频道 |
|---|---:|---:|---:|---:|
| Finance | 44 | 0 | 18 | 18 |
| Technology | 46 | 4 | 22 | 16 |
| 总计 | 90 | 4 | 40 | 34 |

在题干中做不区分大小写的完整名称匹配，排除单词内部的子串。直接匹配有唯一频道时使用该频道。无直接匹配时，仅当题干恰好匹配一个完整阶段名、且该阶段在同领域原始消息中只属于一个频道时才定位。测试范围内四个直接匹配都是 Technology，两个属于 abstention。34/90 是触发覆盖率，实际检索改善尚待评测。

## 代表题复核

- **Finance/term_ambiguity/term_ambiguity_28。** Msg_23218 和 Msg_23861 同属 Financial Reporting Automation 的 Design Automated Report Templates。后者比前者晚 1 小时 15 分，明确说同一项晚到的法规格式变更已冻结，仅在 Finance Ops 开启受控变更时例外。支持 Dense 找到关键更新的解释。
- **Technology/multi_hop/multi_hop_24。** Msg_27529 同时支持放到例外处理队列并指定负责人、仪表板保留最后获批的 schema hash。原消息没有给负责人的姓名。消息属于 StatusReportAgent 的 Build ETL Pipelines，题干使用 Data Integration Setup，语料中未找到同名阶段。该例不宜依靠阶段精确过滤。
- **Finance/term_ambiguity/term_ambiguity_43。** Msg_10725 指定 Finance Ops 为 go/no-go owner，源数据参考答案也是 go/no-go。队友记录 Dense 答案已经表达了这层角色分工，judge 却认为遗漏。暂列疑似误判，等双方核对完整原始回答后记录人工意见；原自动评分保留。

## 建议讨论的最小改动

以 BM25 为基础，用题干可唯一确定的频道对候选消息做软加权。直接点名或唯一阶段映射使用同一条规则。无唯一频道时复用原排序，所有题沿用 top-10。保留其他频道候选，避免把指向其他频道的必要证据排除。分开看 34 道触发题、56 道未触发题及触发但理应拒答的题。与队友确认后再实现和跑开发集，不能把触发覆盖当作准确率证据。
