# Reproducing the supplemental conditions

Read the [fixed protocol](supplement_plan.md) first. Commands assume the repository root, the
[original frozen Mac deployment](pilot/README.md), the original 14 files and the existing Mac
BM25 reports. Leave all previous outputs in place. On a machine with the archived runs, use only
the offline commands with **new** report destinations. Otherwise use fresh directories below.
The original deployment launcher can run in a second terminal during inference. Stop only the
server you started. No public model endpoint or DDY instance is needed.

```bash
set -eu
PY=.venv/bin/python
TOK=cache/vllm-metal-0.34.0/bin/python
MODEL=cache/qwen2.5-7b-a09a354
CFG=runs/bm25-real-pilot-001/local.json
export HF_HUB_OFFLINE=1 TOKENIZERS_PARALLELISM=false
"$PY" -m unittest discover -s tests -p 'test_*.py'
QA_EVAL_FORMAL_REAL_INPUTS=1 QA_EVAL_VERIFY_FULL_REUSE=1 QA_EVAL_FORMAL_CONFIG="$CFG" \
  "$PY" -m unittest discover -s evaluation/tests -p 'test_*.py'
# In a separate terminal for inference only
# .venv/bin/python -m evaluation.pilot.deployment serve
```

## Dense on evaluation

Prepare a separate encoder environment with `requirements-dense.txt` and the exact two
[ONNX assets](../retrieval/DENSE.md) in `cache/e5-ffb93f3/`. The tokenizer and model are checked
by the retriever. The original development retrieval used CUDA FP32. Require parity on the
actual ordered evidence and QA messages before using CPU ONNX FP32.

```bash
D=runs/dense-formal-002
DR=results/dense-formal-002
mkdir "$D"
e5_retrieve() {
  cache/e5-cpu-002/bin/python -m retrieval.dense_retrieve --device cpu \
    --model-dir cache/e5-ffb93f3 --cache cache/e5-dense-002 --threads 4 --batch-size 64 "$@"
}
e5_retrieve --split development --output "$D/dev-check.jsonl"
"$PY" - "$D/dev-check.jsonl" <<'PY'
import sys
from pathlib import Path
from evaluation import contract as c
reference = Path("artifacts/dense-development/dense_development_cuda.jsonl")
before, after = map(c.load_retrieval, (reference, Path(sys.argv[1])))
assert len(before) == len(after) == 90
for a, b in zip(before, after, strict=True):
    assert a["uid"] == b["uid"] and c.qa_messages(a) == c.qa_messages(b)
    assert len(a["retrieved"]) == len(b["retrieved"]) == 10
    for x, y in zip(a["retrieved"], b["retrieved"], strict=True):
        assert all(x[k] == y[k] for k in c.PASSAGE_FIELDS if k != "score")
PY
e5_retrieve --split evaluation --output "$D/input.jsonl"
for stage in qa judge; do
  set --
  if [ "$stage" = judge ]; then set -- --qa "$D/qa.jsonl"; fi
  "$TOK" -m evaluation.formal_preflight "$stage" --input "$D/input.jsonl" --config "$CFG" \
    --tokenizer-dir "$MODEL" --output "$D/$stage.profile.json" "$@"
  "$PY" -m evaluation.formal "$stage" --input "$D/input.jsonl" --config "$CFG" \
    --output "$D/$stage.jsonl" "$@"
done
# Offline
"$PY" -m evaluation.formal_report condition --method dense_e5_small_v2_onnx \
  --input "$D/input.jsonl" --config "$CFG" --qa "$D/qa.jsonl" --judge "$D/judge.jsonl" \
  --output-dir "$DR/dense"
"$PY" -m evaluation.formal_report compare --baseline results/formal-mac-001/bm25 \
  --candidate "$DR/dense" --output-dir "$DR/comparison"
```

[The receipt](dense_formal_receipt.json) pins the ordered top ten and the original input bytes.
New timings can change the physical file hash. Each launch binds the actual file hash to both
stages. If ordered evidence differs, stop and check the encoder and data. Preserve the original
receipt. For interruption recovery keep that run's file, stage output and SQLite state together
and pass `--resume` to the interrupted stage. The published historical BM25 and channel runs
are identified by their exact original QA hashes when verifying the older wrapper.

## Reply-aware BM25 on development only

This path requires the original Mac BM25 artifacts, including the archived timings and judge
file for paired auditing. The new retriever checks the full BM25 ranking and scores against a
fresh replay before adding any parents. Raw scores remain BM25 scores. Follow the emitted rank.

```bash
R=runs/reply-development-001
RR=results/reply-development-001
IN="$R/input/reply_bm25_development.jsonl"
"$PY" -m retrieval.reply_bm25 --input runs/bm25_development.jsonl --output-dir "$R/input"
"$TOK" -m evaluation.preflight --input "$IN" --scope development --tokenizer-dir "$MODEL" \
  --context-tokens 4096 --reserve 512 --output "$R/qa-preflight.json"
"$PY" -m evaluation.runner qa --scope pilot --input "$IN" --config "$CFG" --output "$R/pilot.qa.jsonl"
"$PY" -m evaluation.runner judge --scope pilot --input "$IN" --config "$CFG" \
  --qa "$R/pilot.qa.jsonl" --output "$R/pilot.judge.jsonl"
"$PY" -m evaluation.report --scope pilot --input "$IN" --judge "$R/pilot.judge.jsonl" \
  --data-dir data/GroupMemBench --output-dir "${RR}-pilot"
# Inspect the fixed 12 requests, responses and evidence before expanding without parameter changes.
"$PY" -m evaluation.runner qa --scope development --input "$IN" --config "$CFG" \
  --reuse "$R/pilot.qa.jsonl" --output "$R/dev.qa.jsonl"
"$PY" -m evaluation.runner judge --scope development --input "$IN" --config "$CFG" \
  --qa "$R/dev.qa.jsonl" --reuse "$R/pilot.judge.jsonl" --output "$R/dev.judge.jsonl"
# Offline
"$PY" -m evaluation.report --scope development --input "$IN" --judge "$R/dev.judge.jsonl" \
  --data-dir data/GroupMemBench --output-dir "$RR"
"$PY" -m evaluation.reply_comparison --reply-input "$IN" --reply-run "$R" --output-dir "$RR/paired"
```

The runner measures the actual chat request against its output allowance before each call.
The Mac run additionally profiled the assembled judge inputs offline. Use `--resume` instead
of `--reuse` to continue an existing stage. Every comparison uses the strict local judge score.
The pairing script also checks pilot provenance, actual request equality, response ID separation,
and agreement with the original conversation text.
