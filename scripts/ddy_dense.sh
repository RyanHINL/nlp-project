#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 TOKENIZERS_PARALLELISM=false
venv_python=${PROJECT12_PYTHON:-"$PWD/.hpc-venv/bin/python"}
model_dir=${PROJECT12_E5_DIR:-"$PWD/cache/e5-small-v2"}
test -x "$venv_python"
nvidia-smi --query-gpu=name,memory.free,driver_version --format=csv,noheader
"$venv_python" - "$model_dir" <<'PY'
import sys
from pathlib import Path
import numpy as np
from retrieval.dense_retrieve import Encoder
encoder = Encoder(Path(sys.argv[1]), 64, 4, "cuda")
query = encoder.encode(["what is the capital of France?"], "query: ")[0]
docs = encoder.encode(["Paris is the capital of France.", "Mars has two moons."], "passage: ")
assert docs.shape == (2, 384) and np.allclose(np.linalg.norm(docs, axis=1), 1)
assert (docs @ query)[0] > (docs @ query)[1]
print("CUDA E5 smoke test passed", encoder.runtime, flush=True)
PY
"$venv_python" -m retrieval.dense_retrieve --device cuda --model-dir "$model_dir" \
  --manifest configs/manifest.json --cache cache/dense-e5-cuda --threads 4 --batch-size 64 \
  --output runs/dense_development_cuda.jsonl
"$venv_python" - <<'PY'
import json
from pathlib import Path
from evaluation import contract
from retrieval.dense_retrieve import sha256
output = Path("runs/dense_development_cuda.jsonl")
receipt = json.loads(output.with_suffix(".receipt.json").read_bytes())
rows = contract.load_retrieval(output, contract.MANIFEST, "development")
assert len(rows) == 90 and all(len(row["retrieved"]) == 10 for row in rows)
assert receipt["output_sha256"] == sha256(output)
print("Validated 90 development UIDs and retrieval-v1 schema.", flush=True)
PY
