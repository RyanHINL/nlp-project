# 90-question Dense development handoff

The retrieval-v1 input is [dense_development_cuda.jsonl](dense_development_cuda.jsonl). The [receipt](dense_development_cuda.receipt.json) records the SHA-256, index settings, model and tokenizer revisions and run timings.

- Method: `dense_e5_small_v2_cuda_fp32`
- Model and tokenizer: `intfloat/e5-small-v2` at `ffb93f3bd4047442299a41ebb6fa998a38507c52`
- Producer code: `2e283d0`, command `bash scripts/ddy_dense.sh`
- Split: the fixed 90 development UIDs. Ten ranked messages per UID, verified against `evaluation.contract`.
- SHA-256: `1de5ac353b9be71082e3983870fb3ea3ead15aeade48e92889461912bd4a326e`

Run the fixed 12 first and expand to 90 using [the Dense evaluation handoff](../../evaluation/dense_handoff.md). To compare with the existing 90-question Mac BM25 baseline, reuse its frozen QA and judge deployment. The 4090 produced only the retrieved passages for this Dense input. The artifact contains excerpts of the original CC BY 4.0 [GroupMemBench data by Yang et al.](https://github.com/UCSB-NLP-Chang/GroupMemBench), with ordering and scores added by this project.
