# Dense baseline · Reproduction

This is the content-only local Dense baseline. The query is the same question with the asking-user ID prefixed as in BM25. Use the [E5 model's asymmetric retrieval recipe](https://huggingface.co/intfloat/e5-small-v2): `query: ` and `passage: ` prefixes, masked-mean pooling and L2 normalization. Rank all messages in the matching domain by exact cosine similarity. Resolve ties by the official message order. Attach official passage metadata after ranking.

Use Python 3.11 and the pinned official FP32 ONNX and tokenizer files. The runner verifies the immutable files and canonical data. The 512-token cap applies only to the E5 embedding inputs. The QA context budget continues to be set by the evaluation configuration.

```bash
python -m pip install -r requirements-dense.txt
python -m scripts.fetch_data
rev=ffb93f3bd4047442299a41ebb6fa998a38507c52
mkdir -p cache/e5-small-v2
for file in tokenizer.json model.onnx; do
  curl --fail --location --retry 2 \
    "https://huggingface.co/intfloat/e5-small-v2/resolve/$rev/$file" \
    -o "cache/e5-small-v2/$file"
done
python -m retrieval.dense_retrieve --model-dir cache/e5-small-v2 \
  --manifest configs/manifest.json --cache cache/dense-e5 \
  --output runs/dense_development.jsonl --batch-size 32 --threads 6
```

The first run encodes the two 30,000-message histories. Later runs reuse cache entries from the same model, source data and runtime settings. The run exports one retrieval-v1 record for each of the fixed 90 development questions, plus a receipt with hashes, versions and timings. It makes no model-answer or judge requests. Use the [evaluation handoff](../evaluation/dense_handoff.md) for the next stage.

## Next on-demand 4090 session

Prepare before boot. Verify or upload the three small E5 assets from the pinned model revision: `model.safetensors`, `config.json`, and `tokenizer.json`. The CUDA runner uses the official FP32 safetensors and verifies its SHA-256 and both Git blob IDs. Copy the tracked Dense code and prepare access to the 14 verified dataset files.

Use the existing point-cloud pilot Python environment if the previous instance is restored. Its CUDA PyTorch (2.6.0+cu124) and Transformers (4.51.3) already served the 7B pilot. The Dense job reuses them and verifies the actual E5 encoder on this host. If the port or IP changes after restore, use the new platform SSH mapping and verify the host key.

On the restored Linux instance, run from the repository root with the prepared CUDA environment:

```bash
PROJECT12_PYTHON=/home/user/project12-ddy/.hpc-venv/bin/python \
PROJECT12_E5_DIR=/home/user/project12-ddy/cache/e5-small-v2 \
bash scripts/ddy_dense.sh
```

The script runs a small GPU ranking check before indexing, then validates the full 90-row development artifact against the actual QA contract. The output JSONL and adjacent receipt go to the evaluator together. Cache entries are specific to backend, software versions, assets, and corpus. The QA agent can evaluate these rankings using its frozen Mac baseline deployment.

Reserve a 30-minute time box for online setup, encoding, validation and artifact transfer. Within the first five minutes, confirm SSH, the existing Python environment and GPU visibility. If those checks fail and the fix needs prolonged preparation, stop billing and finish setup offline. Once the JSONL, receipt and run log have been copied home and checked, stop billing in the platform. Consider the session an estimate until CUDA smoke test and index timing are measured.
