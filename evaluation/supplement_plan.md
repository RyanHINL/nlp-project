# Supplement after the submission snapshot

Protocol recorded before scoring either supplemental condition. The starting snapshot is
`873fa141f248f2b6464799143b17087061a9f068`. The report, poster, BM25 and channel results remain fixed.
The previous evaluation outcomes were already known when this supplement was planned.
The split is by question. Messages within each domain are shared across splits.

1. **Dense, 337 evaluation UIDs.** Complete the existing E5-small-v2 comparison. Keep the
   published development encoder revision, token limits, prefixes, pooling, stable cosine ranking
   and ten-message budget. For local ONNX FP32, first require exact equality of all 900 ordered
   development messages and all 90 complete QA prompts with the published CUDA result.
   Confirm the new inputs against the fixed corpus, then pin the exact evidence before scoring.
   This checks observed development equivalence only. Preserve the backend-specific method ID.
2. **Reply-aware BM25, 90 development UIDs only.** Test whether providing a reply's original
   message helps with missing context. Use the original BM25 top ten, keeping ranks 1–3 fixed.
   For each of those three anchors in order, look up its direct parent within the same domain.
   Insert at most two distinct missing parents immediately after rank 3, even if outside the
   lexical candidate list. Preserve any direct parents already present and fill the remaining
   slots in BM25 order, dropping the lowest non-protected hits. No recursion, labels, score
   thresholds, classifier or per-question switches. If nothing enters, keep the original order.
   The change can displace useful evidence. Report both gains and losses, and distinguish
   changed from unchanged inputs. This is exploratory and cannot establish a held-out gain.

Use the original Qwen2.5-7B-Instruct Metal BF16 service and frozen configuration for both.
Keep the original prompts and extraction, independent QA and judge requests, seed 0,
temperature 0.2, top_p 1, context 4096 with 512/256 outputs and overflow rejection.
Use fresh calls in each method, reusing only the fixed 12-question Reply pilot within Reply.
Do not resample mistakes. Use strict official aggregation of local judgments over all planned
UIDs. Report incomplete cases explicitly. Match on UID against archived BM25 on the same
split and count the four paired outcomes. Neither outcome will be used to tune a second variant.
