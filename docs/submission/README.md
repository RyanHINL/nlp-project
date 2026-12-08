# Project 12 submission

- [Report PDF](Project12-Report.pdf) and [editable LaTeX source](latex/main.tex).
- [Print poster](Project12-Poster-A1.pdf), A1 portrait (594 × 841 mm). Confirm the intended print dimensions against any course announcement.
- [Monitoring-matrix replay](Project12-Demo.html). Open the HTML file locally and expand either evidence list to show the ten ranked messages. The page uses saved evidence and runs without a model server.
- [Development baseline failure distribution](../../evaluation/bm25_development.md#evidence-review), [held-out results](../../evaluation/formal_results.md), and [seven paired cases](../../evaluation/formal_cases.md).

## Build the report

The report uses the course-provided `neurips_2026_for_aiaa4051.sty` with the template's `empty,final` options. Compile `main.tex` with Tectonic or upload the three files in `latex/` to Overleaf and select `main.tex` as the main document.

```bash
cd docs/submission/latex
tectonic main.tex
```

The author block lists both team members. Add any additional author details required by the course in the `\author` block.

## Reproduce the retrieval

From the repository root, use Python 3.11:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-cpu.txt
python -m scripts.fetch_data
python -m unittest discover -s tests -p 'test_*.py'
mkdir -p runs
OUT=$(mktemp -d runs/submission.XXXXXX)
python -m retrieval.bm25_retrieve --manifest configs/manifest.json \
  --split evaluation --output "$OUT/bm25_evaluation.jsonl"
python -m retrieval.channel_bm25 --split evaluation --output-dir "$OUT/channel"
python -m retrieval.check_evaluation_inputs --bm25 "$OUT/bm25_evaluation.jsonl" \
  --channel "$OUT/channel/channel_bm25_evaluation.jsonl" > "$OUT/receipt.json"
```

For an existing pinned dataset, give its root to `scripts.fetch_data --source-dir`. The clean-directory check used the existing CPU environment and a fresh copy of all 14 pinned source files. Both methods reproduced 337 rows and matched the [published ordered-evidence digests](../../retrieval/formal-retrieval-receipt.json). Both also passed the formal evaluation loader. Regenerated files record fresh timings, so compare the evidence digests.

For the [Dense baseline](../../retrieval/DENSE.md), use the published [development input and receipt](../../artifacts/dense-development/README.md) or regenerate with the documented model. To recreate model answers and judgments, use the recorded [Mac deployment and formal commands](../../evaluation/formal.md) on the matching model host. The clean-directory check covers CPU retrieval and input validation. The saved model-run summaries report the original results.

## One-minute demo

1. Read the question. It asks about the monitoring matrix and explicitly names NotificationAgent as the precedent.
2. Show Msg_2006 at original rank 10. It contains the stability gate and all three labels.
3. Expand the weighted evidence list. The reply Msg_2391 is still there at rank 3, while its parent is outside the top ten. Explain why the recorded answer could repeat the analytics handoff and omit the labels.
4. Close with the held-out result, 86/337 for BM25 and 83/337 for the weighted variant. The case illustrates a concrete evidence loss. Several ranks changed together, so this example cannot isolate the effect of the displaced message.

The archive contains the report, poster, demo, code, pinned manifests, and published result summaries. Benchmark data and model weights are fetched using the documented commands. The complete raw formal QA/judge review archive remains with the evaluation contributor as recorded in the results.
