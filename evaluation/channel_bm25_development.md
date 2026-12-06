# 频道加权 BM25 开发集结果

同一批 90 道开发题上，冻结的本地 judge 按官方规则给频道加权 BM25 **31/90（34.44%）**，给原 BM25 **30/90（33.33%）**，相差 **+1.11 个百分点**。双方都对 30 题，仅加权版对 1 题，双方都错 59 题。全部增分来自 Finance 的一道日期题。相同 Mac 配置下，先前 E5 Dense 的成绩为 26/90。[BM25 基线](bm25_development.md) · [Dense 配对结果](dense_development.md)

## 按领域与题型

| 范围 | 原 BM25 | 频道加权 | 两者均对 | 仅原 BM25 对 | 仅加权对 | 两者均错 |
|---|---:|---:|---:|---:|---:|---:|
| 全部 | 30/90（33.3%） | 31/90（34.4%） | 30 | 0 | 1 | 59 |
| Finance | 16/44（36.4%） | 17/44（38.6%） | 16 | 0 | 1 | 27 |
| Technology | 14/46（30.4%） | 14/46（30.4%） | 14 | 0 | 0 | 32 |
| multi_hop | 4/19（21.1%） | 4/19（21.1%） | 4 | 0 | 0 | 15 |
| knowledge_update | 8/15（53.3%） | 8/15（53.3%） | 8 | 0 | 0 | 7 |
| temporal | 3/17（17.6%） | 3/17（17.6%） | 3 | 0 | 0 | 14 |
| user_implicit | 3/9（33.3%） | 3/9（33.3%） | 3 | 0 | 0 | 6 |
| term_ambiguity | 1/18（5.6%） | 2/18（11.1%） | 1 | 0 | 1 | 16 |
| abstention | 11/12（91.7%） | 11/12（91.7%） | 11 | 0 | 0 | 1 |

## 排名变化带来了什么

34 题能从题干唯一定位频道。实际改变 QA 输入的有 11 题，其中 9 题换入消息，2 题仅调整顺序。11 题中有 8 题的最终回答改变，严格判分从 4/11 到 5/11。另 79 个 UID 的完整 QA 请求、渲染文本和 token 序列都与历史基线相同；本次独立生成的 QA 和 judge 原文、提取结果、停止原因、严格分数也全部相同。

各行是同一批开发题的不同子集。例如，“触发的拒答题”有 3 题也属于“排序变化”。

| 范围 | 原 BM25 | 频道加权 | 两者均对 | 仅原 BM25 对 | 仅加权对 | 两者均错 |
|---|---:|---:|---:|---:|---:|---:|
| 可唯一定位频道 | 10/34（29.4%） | 11/34（32.4%） | 10 | 0 | 1 | 23 |
| 直接点名频道 | 3/4（75.0%） | 3/4（75.0%） | 3 | 0 | 0 | 1 |
| 由阶段定位频道 | 7/30（23.3%） | 8/30（26.7%） | 7 | 0 | 1 | 22 |
| 排序变化 | 4/11（36.4%） | 5/11（45.5%） | 4 | 0 | 1 | 6 |
| 前十条成员变化 | 3/9（33.3%） | 4/9（44.4%） | 3 | 0 | 1 | 5 |
| 仅顺序变化 | 1/2（50.0%） | 1/2（50.0%） | 1 | 0 | 0 | 1 |
| 相同输入对照 | 26/79（32.9%） | 26/79（32.9%） | 26 | 0 | 0 | 53 |
| 已触发，前十不变 | 6/23（26.1%） | 6/23（26.1%） | 6 | 0 | 0 | 17 |
| 未触发 | 20/56（35.7%） | 20/56（35.7%） | 20 | 0 | 0 | 36 |
| 触发的拒答题 | 5/5（100.0%） | 5/5（100.0%） | 5 | 0 | 0 | 0 |

### 唯一增分题与两个对照

- **日期对了，交付责任仍需辨别。** `Finance/term_ambiguity/term_ambiguity_29` 问 Finance Ops 何时提交不可更改的验收材料。原回答说证据未明确截止日，加权版答“EOD July 8”。两组都收到的 `Finance/Msg_24223` 从第 5 条升至第 1 条，给出的确是这个日期，但原文将交付指派给 IT。明确要求 Finance Ops 在 7 月 8 日下班前提交的 `Finance/Msg_18798` 一直在两组前十条之外。自动分数保留。这个案例支持“答案匹配了参考日期”。它能支持多强的责任归属结论，还需人审。
- **判对的回答也可能混入其他人的工作。** `Technology/user_implicit/user_implicit_4` 仅改变顺序，两组均获判正确。提问者 User_11 的 `Technology/Msg_104` 在两组都排第一，加权版回答还列入 User_7 在 `Technology/Msg_513`、`Technology/Msg_23835` 中讨论的上线和回滚检查。人审可核对这些新增内容是否确实属于提问者。
- **频道一致也可能回答了团队的任务。** `Technology/user_implicit/user_implicit_26` 的直接证据 `Technology/Msg_9070` 在两组都排第一，User_9 明确关心平台的访问方式。两组回答都给了团队的验证与签核要求，均判错。

逐题核对覆盖全部 11 道变化题、5 道触发的拒答题及 3 道预选对照，去重后共 16 题。在排名变化的 8 道可答题中，6 道的直接原文仍在两组前十之外，另 2 道的提问者证据在两组都排第一。5 道触发的拒答题全部维持判对；对这 5 题的逐条核查也未发现题目要求的确切时间、名称或标签。结论限于这些案例。GroupMemBench 没有官方支持消息 ID，人工裁决均待填写。[16 道案例与证据定位](channel_cases.md)

这次开发集支持的结论是，按频道提高排名增加了一道自动判对题。两种方法在同一领域共享对话历史，判分也来自同一台本地模型。建议报告保留逐题净得失，并由两人先核对上述日期与发言人案例，再决定正式评测的方案。337 道保留题尚未运行。

## 完整性与实际用量

固定的 12 道 pilot 每类两题，前十条消息在两种方法中恰好全部相同。独立的 12 次 QA、12 次 judge 均成功，两边都得到 5/12。核对完整请求和提取结果后，开发阶段每个阶段各复用本方法 12 条、各新增 78 次真实调用。原 BM25 只用于离线配对。下表按每份真实响应计一次。

| 运行范围 | QA 次数 | QA 输入/输出 token | judge 次数 | judge 输入/输出 token | 合计请求耗时（秒） |
|---|---:|---:|---:|---:|---:|
| 固定 12 题 | 12 | 22,359/1,300 | 12 | 1,744/1,069 | 332.3 |
| 扩展的 78 题 | 78 | 144,798/8,143 | 78 | 10,789/6,791 | 2,109.2 |
| 全部 90 题 | 90 | 167,157/9,443 | 90 | 12,533/7,860 | 2,441.5 |

90 道题的 QA 和 judge 各自完整、唯一。180 次独立模型调用均正常结束，没有重试、超限、截断或在线与严格判分差异；本轮点动实例、付费 API 调用数均为零。QA 输入 1,524–2,231 token，实际 judge 输入 99–208 token，均满足各自窗口预算。两道 QA 在最后的 `Final:` 行后还有内容，与原 BM25 记录一致。

`Technology/temporal/temporal_14` 保住了日期，`Technology/user_implicit/user_implicit_21` 的三项操作位于标记行之后，官方解析后只留下列表标题。两组均保留原始回答和评分。

验证包括 14 个固定数据文件、6 项准备测试和 34 项评测测试（含完整复用测试）。离线比较逐类复核了固定上游汇总脚本的计数。

## 运行凭证和复现

检索方法为 `channel_bm25`，实现提交 `0ce92f0`，产物发布于 `c059610`。题干唯一匹配完整频道名时，使用该频道；否则，仅当题干恰好匹配一个完整阶段名且该阶段在领域语料中只属于一个频道时，使用对应频道。在原 BM25 前 50 条中，同频道消息的排序值减 10，并列时沿用原排名，再取前 10 条。附带的分数仍是原始 BM25 分数，QA 按文件中的 `rank` 和 `formatted_passage` 读取。A 在 CPU 上完成了此次检索。B 核对了 A 的逐题排名记录与原 Mac 基线，复用了 A 的交付文件。[检索实现](https://github.com/RyanHINL/nlp-project/tree/0ce92f097a1f39947b283e8bbdfc99035f085858/retrieval) · [输入、运行凭证与逐题变化记录](https://github.com/RyanHINL/nlp-project/tree/c0596100bfba43941049f9ff98770d07c9738873/artifacts/channel-development)

两个阶段均使用 Mac Metal 原生 BF16 的 `Qwen/Qwen2.5-7B-Instruct`，权重与 tokenizer revision 为 `a09a35458c702b33eeacc393d103063234e8bc28`。QA 和 judge 各自使用官方提示词、独立请求和原 chat template。temperature 0.2、top_p 1、seed 0，并发 1，窗口 4096，QA 和 judge 分别预留 512 和 256 token，超限显式记录。[部署与运行版本](pilot/README.md#inputs-and-deployment)

以下命令从团队仓库根目录执行。生成命令用于新输出目录。在原 Mac 已有结果上，直接查看复核包即可。评测脚本的 `--resume` 可在同一输出路径继续已中断的阶段。

```bash
git fetch origin retrieval-channel-bm25
SRC=runs/channel-bm25-input-c059610
OUT=runs/channel-bm25-development-001
RES=results/channel-bm25-development-001
CFG=runs/bm25-real-pilot-001/local.json
PY=.venv/bin/python
TOK=cache/vllm-metal-0.34.0/bin/python
mkdir -p runs
if mkdir "$SRC"; then
  git archive c0596100bfba43941049f9ff98770d07c9738873:artifacts/channel-development | tar -x -C "$SRC"
fi
INFILE="$SRC/channel_bm25_development.jsonl"
shasum -a 256 "$INFILE" "$SRC/channel_traces.jsonl" "$SRC/receipt.json"
HF_HUB_OFFLINE=1 TOKENIZERS_PARALLELISM=false "$TOK" -m evaluation.preflight \
  --scope development --input "$INFILE" --tokenizer-dir cache/qwen2.5-7b-a09a354 \
  --context-tokens 4096 --reserve 512 --output "$OUT/qa-preflight.json"
# 在第二个终端进入同一仓库，运行 .venv/bin/python -m evaluation.pilot.deployment serve。
"$PY" -m evaluation.runner qa --scope pilot --input "$INFILE" --config "$CFG" \
  --output "$OUT/pilot.qa.jsonl"
"$PY" -m evaluation.runner judge --scope pilot --input "$INFILE" --config "$CFG" \
  --qa "$OUT/pilot.qa.jsonl" --output "$OUT/pilot.judge.jsonl"
"$PY" -m evaluation.report --scope pilot --input "$INFILE" --judge "$OUT/pilot.judge.jsonl" \
  --data-dir data/GroupMemBench --output-dir "${RES}-pilot"
# 核对固定 12 题，每个题型两题，再继续其余开发题。
"$PY" -m evaluation.runner qa --scope development --input "$INFILE" --config "$CFG" \
  --reuse "$OUT/pilot.qa.jsonl" --output "$OUT/dev.qa.jsonl"
"$PY" -m evaluation.runner judge --scope development --input "$INFILE" --config "$CFG" \
  --qa "$OUT/dev.qa.jsonl" --reuse "$OUT/pilot.judge.jsonl" --output "$OUT/dev.judge.jsonl"
"$PY" -m evaluation.report --scope development --input "$INFILE" --judge "$OUT/dev.judge.jsonl" \
  --data-dir data/GroupMemBench --output-dir "$RES"
```

在相同目录运行下列离线命令，可重算上表，无需启动模型。它从原始 Mac BM25 输入和两种方法的独立记录出发，逐题检查完整 QA 请求、套用 chat template 后的文本和 token ID、参考答案、响应来源及官方计分。

```bash
HF_HUB_OFFLINE=1 TOKENIZERS_PARALLELISM=false "$TOK" -m evaluation.channel_comparison --inputs-only
HF_HUB_OFFLINE=1 TOKENIZERS_PARALLELISM=false "$TOK" -m evaluation.channel_comparison
```

A 的凭证记录了其本机重建的 BM25 文件哈希。本次配对使用 B 保存的原始 Mac BM25 文件（SHA256 `897c312cf623125d4ea2ca9ae4d0bc8b3f55734136c7c3c64711cd2cb11da444`）。两个 BM25 整文件哈希不同，因此另核对了 A 的 34 条触发记录中原版、新版的消息 ID 和顺序，以及 56 道未触发题的实际输入。

## 审阅材料

团队仓库保留短报告、离线配对程序和案例表。B 的 Mac 上保存逐题原始请求、响应和带校验清单的复核 ZIP。下列文件均相对于 `qa-eval` 仓库根目录。

| 本机产物（相对仓库根目录） | SHA256 |
|---|---|
| `runs/channel-bm25-input-c059610/channel_bm25_development.jsonl` | `8c69d9ace4ff5787e5ede0bed4b3684de0b1cc49183efcd6a12e706ad48e419a` |
| `runs/channel-bm25-input-c059610/channel_traces.jsonl` | `0a096e93ba0fb98142c112dcb091e9cd8352b9a6652598f04487308e0884b2fd` |
| `runs/channel-bm25-input-c059610/receipt.json` | `9aa9af60cdca232e88bc9e76fa3351be1d4613df38636476668f73fed73164c5` |
| `runs/channel-bm25-development-001/dev.qa.jsonl` | `d737b7284212bdeaafb6b5a0b1cb00fc1fa667eb823cf70fe62ff546529aa69e` |
| `runs/channel-bm25-development-001/dev.judge.jsonl` | `f8446127094ed8b0ef2dcefcce995b8342aa18e133603e8531629159485b4fea` |
| `results/channel-bm25-development-001/summary.json` | `83601b9dc98333dae7269ada0cef31b04a30fdc0154556b3fafe924a6b80b696` |
| `results/channel-bm25-development-001/paired-summary.json` | `43ed10f2edd12a6e935d7ebaf884879197ee3694ed23b583a9f6d43e1a4df580` |
| `results/channel-bm25-development-001/paired.jsonl` | `c505c854774465ce36da78263cb9f7bb8eb90cc62800a5247102f0a506767b24` |
| `results/channel-bm25-development-001/evidence-review.jsonl` | `ad88ede96e728e78dbde912ef345adb363ef26106b2297bd1e5c32bd28d1ab9e` |
| `results/channel-bm25-development-001-review.zip` | `f20ca322499906f96f8826f26fb1732a61eed7dffe7a2e315c803303106f0991` |

ZIP 内的 `README.md` 给出解压后的复核命令。`analysis/paired.jsonl` 是 90 道题的逐题对照，`analysis/evidence-review.jsonl` 是 16 道题的原文核查，`accounting.json` 记录实际用量。解压后已验证 50 个内容文件的 SHA256 和 ZIP 的 CRC。分别在仅含团队源码的环境，以及带固定数据和 tokenizer 的环境重算，均得到同一组 30/0/1/59 配对计数。
