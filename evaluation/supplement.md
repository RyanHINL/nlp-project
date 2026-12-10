# 补充实验 · Dense 正式集与 Reply-aware BM25 开发集

2026 年 12 月 9–10 日在原 Mac 完成。**两组都没有超过各自的原 BM25 基线。**
这里记录的是本地 judge 按官方规则汇总的分数。此前两组正式结果在本次实验前已经公开，
因此 Dense 作为事后补充对照单列。Reply-aware 仅做开发集探索。既有报告、海报和主对照均未修改。

[实验前固定的规则](supplement_plan.md) · [复现命令](supplement_run.md) · [Dense 凭证](dense_formal_receipt.json) · [原正式结果](formal_results.md)

## 同题比较

| 划分与新方法 | 原 BM25 | 新方法 | 两者都对 | 仅原版对 | 仅新方法对 | 两者都错 |
|---|---:|---:|---:|---:|---:|---:|
| 正式 337 · Dense | 86/337 (25.52%) | 68/337 (20.18%) | 44 | 42 | 24 | 227 |
| 开发 90 · Reply-aware | 30/90 (33.33%) | 30/90 (33.33%) | 24 | 6 | 6 | 54 |

每行按完整 UID 配对。正式集另一个既有对照为频道加权 83/337（24.63%）。与它相比，
44 题双方都对，39 题仅频道加权对，24 题仅 Dense 对，230 题双方都错。
开发集原有频道加权为 31/90，Dense 为 26/90。两个划分在同领域内共享对话历史。

| 分组 | 正式 BM25 | 正式 Dense | 开发 BM25 | 开发 Reply-aware |
|---|---:|---:|---:|---:|
| Finance | 49/170 | 38/170 | 16/44 | 14/44 |
| Technology | 37/167 | 30/167 | 14/46 | 16/46 |
| multi_hop | 19/70 | 15/70 | 4/19 | 6/19 |
| knowledge_update | 11/53 | 6/53 | 8/15 | 8/15 |
| temporal | 9/65 | 7/65 | 3/17 | 3/17 |
| user_implicit | 17/34 | 12/34 | 3/9 | 4/9 |
| term_ambiguity | 2/70 | 1/70 | 1/18 | 1/18 |
| abstention | 28/45 | 27/45 | 11/12 | 8/12 |

### Dense 净少 18 题，下降 5.34 个百分点

沿用团队固定的 `intfloat/e5-small-v2`，revision 为 `ffb93f3bd4047442299a41ebb6fa998a38507c52`。
本轮在 CPU 使用 ONNX FP32，原开发集用 RTX 4090 CUDA FP32。先复算开发集，
900 个位置的消息与 90 份 QA 输入均完全相同，余弦分数最大绝对差为 2.98e-7。
这项核验仅覆盖开发集。正式集使用独立标识 `dense_e5_small_v2_onnx`，
全部 3,370 个位置均核对过领域内原文、作者和频道。与原 BM25 相比，337 份 QA 输入全部改变。

- **Finance/multi_hop/multi_hop_20** 问 FRA 稳定对账的三个控制项。Dense 第 1 条
  `Finance/Msg_6118` 和第 7 条 `Finance/Msg_8311` 都列出 endpoint、cadence、IP allowlist。
  原 BM25 前十没有这两条，回答证据不足。Dense 列齐三项，判对。
- **Finance/multi_hop/multi_hop_42** 问 Meridian 错过切换的原因。原 BM25 第 1 条
  `Finance/Msg_28741` 直接说明未指定例外事项负责人。Dense 前十没有这条，
  回答改成了另一次财务报告变更与验证计划问题，判错。匹配到同名项目仍可能混淆不同事故。

### Reply-aware 新增与损失各 6 题

保护 BM25 前三名，优先补入它们缺失的直接原帖，至多两条，固定总数十条。
24 题补一条，37 题补两条，共插入 98 次。输入变化的 61 题中，两版都对 18 题，
各自独对 6 题，两版都错 31 题。输入相同的 29 题经过独立调用，判分一致，均为 6/29。
多跳题净增 2，隐式用户题净增 1，拒答题净减 3。分组样本少，未据此调整规则或扩跑正式集。

以下为 AI 辅助核查的例子，人工复核仍待填写。判断依据是实际输入和原消息，
没有以模型解释推断内部原因，也没有重写分数。

- **Finance/multi_hop/multi_hop_29** 从 publish hash 改答 hard-stops。第 1 条
  `Finance/Msg_17937` 的直接原帖 `Finance/Msg_17876` 被补在第 4 条，明确要求每个
  hard-stop 都有 failed artifact ID。原第 1、3 条已提到这一约束，新增原帖提供了重复印证。
- **Finance/multi_hop/multi_hop_25** 从泛称文档改为准确链接。两组中各有六条消息含该链接，
  新增的 `Finance/Msg_18804` 本身没给链接。分数上涨不能直接解释为找回缺失证据。
- **Finance/abstention/abstention_18** 从没有明确数量改答 two。两组第 1 条
  `Finance/Msg_11959` 和第 3 条 `Finance/Msg_10860` 提到了重复性阈值和第二次匹配，
  这不足以唯一确定 Horizon 包的实际匹配总数。参考答案要求拒答。
- **Finance/abstention/abstention_36** 两版都说材料没明确给版本号。原版点明培训项目名称，
  新版省略项目名称。judge 一对一错，疑似对同义拒答的宽严不一。
- **Technology/temporal/temporal_1** Reply 答 2025-07-24，与参考一致。最终答案后的解释
  却把第 1 条 `Technology/Msg_25085`（7 月 21 日，User_13）的确认请求归给了第 2 条
  `Technology/Msg_26195`（7 月 24 日，User_10）。后者另问置信度量表和样本包。
  该确认请求的关键短语在 Technology 原对话只出现一次。需复核日期依据，自动得分保留。

## 完整性及成本

冻结 Qwen2.5-7B-Instruct、tokenizer 和原生 BF16 Metal 部署均沿用[原配置](formal.md)。
QA 和 judge 各自独立。两组共 854 个不同响应 ID，无重试、漏题、重复、调用失败、
超限、截断或在线与严格判分分歧。两组全部实际 token 数与预检一致。Dense 的 9 题和
Reply 的 1 题在 QA 最终标记行后仍有内容，继续按官方规则提取。没有使用点动或付费模型 API。

| 新方法 | 阶段 | 实际调用 | 输入 tokens | 输出 tokens | 最长输入 | 请求耗时合计（秒） |
|---|---|---:|---:|---:|---:|---:|
| Dense | QA | 337 | 651,776 | 38,337 | 2,358 | 6,100.9 |
| Dense | judge | 337 | 47,075 | 28,916 | 251 | 3,629.5 |
| Reply-aware | QA | 90 | 167,217 | 9,553 | 2,231 | 1,494.0 |
| Reply-aware | judge | 90 | 12,517 | 7,666 | 218 | 962.7 |

Dense 两阶段无回答缓存。Reply 首批每类 2 题，共 12 题，判对 5 题。
核查请求和响应后，两阶段各复用本方法 12 条，再各调用 78 次。表中首批只计一次。
耗时按模型请求累加，另有编码、服务启动和离线校验时间。

## 本机交接

以下路径均相对仓库根目录。大型数据、原始输出、服务日志、复核包均在 Git 外。
包内含按题对照的 66 个 Dense 判分变化和 12 个 Reply 判分变化，以及可逐条核验的原始记录。
判分变化清单不代表完整错误归因，也不构成官方证据召回率。

| 文件 | SHA-256 |
|---|---|
| `runs/dense-formal-002/input.jsonl` | `bec9ff67cf6aed636247162356114b556334a81cb691d36136fa5d25203d622e` |
| `runs/dense-formal-002/qa.jsonl` | `b255d352a6649f3b569de3e4b478761d5adedfa36d109255c5e8cd9fab4586a2` |
| `runs/dense-formal-002/judge.jsonl` | `a04e8c9faaff43c06caff3297d88637b17ddba3897a7568d8a310922e15a6c7a` |
| `results/dense-formal-002/comparison/paired.jsonl` | `f25be6ace03aee556fb02519a4170750ea068df1a28e1c14a33cae595c74caf4` |
| `runs/reply-development-001/input/reply_bm25_development.jsonl` | `9cdf1d5ee95bed71edeb584a5af5bd2317ae80c08ef5734586be9af4ec2769ba` |
| `runs/reply-development-001/dev.qa.jsonl` | `58f38ac3a740e726e6787792e0337eb68b93fa0b3332f46998488954aaa23f6e` |
| `runs/reply-development-001/dev.judge.jsonl` | `6248fcf277fe8a30409490cc6bdf80025f9f18af13fecb0f92ef228fb98ed9cf` |
| `results/reply-development-001/paired/paired.jsonl` | `a3072efc985deec2b0676177ae5e8ba9f120d4f61abb9c411b2157a7b5257141` |
| `results/supplement-review-001.zip` | `28ea4d6f2dd3cde67f553b9785ccb7bde8cdf602b04623d19dc483537109a722` |
