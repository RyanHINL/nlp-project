# Dense baseline · CPU reproduction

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
