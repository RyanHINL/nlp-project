# 正式评测 · 原 BM25 与频道加权 BM25

两组均已完成 337 题。逐题配对和运行核验见[正式评测结果](formal_results.md)。

主对照是 `official_bm25_retrieval` 和 `channel_bm25`。两种方法各使用同一批 337 个 evaluation UID（Finance 170，Technology 167）；E5 Dense 有单独的 90 题开发集结果。正式集在问题层面留出，同一领域仍共享对话历史。

## 从检索交付开始

A 在 `a8a944c` 生成正式输入，并在 `46b6d84` 发布 CPU 复现步骤、方法名和凭证。A 的本机路径不在 B 的 Mac 上，B 使用交付版本的原检索代码和已校验的 14 个源文件重建输入。在收到过原始文件时可直接复用。逐行验证方法、题干和提问者、顺序及 10 条消息，并对照 A 发布的有序证据 SHA256。字节级 SHA256 随文件中的检索耗时变化，QA/judge 断点绑定当前使用的实际文件。两种方法的实验和缓存各自独立。[A 的检索说明](https://github.com/RyanHINL/nlp-project/blob/46b6d840d04f4728874582295abb5dc430ed8c00/retrieval/FORMAL.md) · [A 的运行凭证](https://github.com/RyanHINL/nlp-project/blob/46b6d840d04f4728874582295abb5dc430ed8c00/retrieval/formal-retrieval-receipt.json)

| 方法 | B 的输入文件 SHA256 | 与 A 一致的有序证据 SHA256 |
|---|---|---|
| 原 BM25 | `d335ce9d0d32351b496ad272cf46d32e279d5b68fa8bf5cdec25ec82976a15f4` | `9597c38b21644b91b95f594ed902d6ff05d0ff0822125c302f15394eb9d13c94` |
| 频道加权 BM25 | `fa79e60ba896b5a7fd846e772831152048175fe4d87c47b722ee0dc33cd4c1a6` | `2bf56b5e33e64fffbd3a6102218b9e4e200406f8d0cc485fb63c75139bb85f22` |

## 冻结配置与运行

两个阶段使用 Mac Metal 上原生 BF16 的 `Qwen/Qwen2.5-7B-Instruct`，权重与 tokenizer 的 revision 均为 `a09a35458c702b33eeacc393d103063234e8bc28`。沿用开发集官方提示、chat template、最终答案提取和严格汇总；temperature 0.2、top_p 1、seed 0、并发 1、每请求超时 120 秒。总窗口为 4096 token，QA 预留 512，judge 预留 256，超限显式记入结果。原部署指纹为 `15bd331ce54f3356593daa14ee99ed280e11fb1fe4154e139ab60c56d41b01ef`。[冻结部署与环境说明](pilot/README.md)

从团队仓库根目录执行。下列 QA/judge 命令只接受完整的正式输入。QA 从检索文件取题干、提问者和原排序的 passages；到 judge 阶段才按完整 UID 从已校验的原始文件连接参考答案。离线汇总另行核验参考答案和两个阶段的请求。

```bash
PY=.venv/bin/python
TOK=cache/vllm-metal-0.34.0/bin/python
CFG=runs/bm25-real-pilot-001/local.json
INBOX=runs/formal-input-46b6d84
OUT=runs/formal-mac-001
RES=results/formal-mac-001
MODEL=cache/qwen2.5-7b-a09a354
export HF_HUB_OFFLINE=1 TOKENIZERS_PARALLELISM=false

# 在新目录生成 CPU 验证凭证，模拟传输不访问模型服务。
mkdir -p results/formal-validation
QA_EVAL_FORMAL_REAL_INPUTS=1 QA_EVAL_VERIFY_FULL_REUSE=1 \
  QA_EVAL_FORMAL_CONFIG="$CFG" \
  QA_EVAL_FORMAL_RECEIPT=results/formal-validation/input-check.json \
  "$PY" -m unittest discover -s evaluation/tests -p 'test_*.py'
"$PY" -m unittest discover -s tests -p 'test_*.py'
# 在另一个终端从本仓库启动原冻结服务。
# .venv/bin/python -m evaluation.pilot.deployment serve

select_condition() {
  case "$1" in
    bm25) METHOD=official_bm25_retrieval; INPUT="$INBOX/bm25_evaluation.jsonl" ;;
    channel) METHOD=channel_bm25; INPUT="$INBOX/channel/channel_bm25_evaluation.jsonl" ;;
    *) return 1 ;;
  esac
  DIR="$OUT/$1"
  mkdir -p "$DIR"
}

for cond in bm25 channel; do
  select_condition "$cond" || exit 1
  "$TOK" -m evaluation.formal_preflight qa --input "$INPUT" --config "$CFG" \
    --tokenizer-dir "$MODEL" --output "$DIR/qa.profile.json"
  "$PY" -m evaluation.formal qa --input "$INPUT" --config "$CFG" --output "$DIR/qa.jsonl"
done

for cond in bm25 channel; do
  select_condition "$cond" || exit 1
  "$TOK" -m evaluation.formal_preflight judge --input "$INPUT" --config "$CFG" \
    --qa "$DIR/qa.jsonl" --tokenizer-dir "$MODEL" --output "$DIR/judge.profile.json"
  "$PY" -m evaluation.formal judge --input "$INPUT" --config "$CFG" \
    --qa "$DIR/qa.jsonl" --output "$DIR/judge.jsonl"
  "$PY" -m evaluation.formal_report condition --method "$METHOD" --input "$INPUT" \
    --qa "$DIR/qa.jsonl" --judge "$DIR/judge.jsonl" --config "$CFG" --output-dir "$RES/$cond"
done

"$PY" -m evaluation.formal_report compare --baseline "$RES/bm25" \
  --candidate "$RES/channel" --output-dir "$RES/comparison"
```

每个新实验使用独立输出目录。运行中断时保留阶段的完整目录，在同一条 `evaluation.formal` 命令上加 `--resume`。先核对退出状态和未完成 UID，再继续到下一阶段。调用超时或交付未知的记录保留原状态；模型答案和判分不会触发重试。重算统计时只执行 `formal_report`，输出到新目录。

## 开发集人工复核交接

A 已核对两道开发题的原文。B 的原始 QA 和消息位置支持 A 的证据意见：Finance 的 `term_ambiguity_29` 答中了 7 月 8 日，但检索前十里对应期限的交付人是 IT；Technology 的 `user_implicit_4` 答中了提问者的三项重点，但附加的回滚细节来自其他人。两种情形均保留原自动评分。A 的证据意见、B 的机器辅助复核与最终人工裁决分别记录。[A 的复核意见](https://github.com/RyanHINL/nlp-project/blob/0fb9b3d90cdf3f3e2eb66d4c396f1f2593c35ead/docs/ddy-pilot/WORKLOG.md) · [B 的逐题记录](channel_cases.md)
