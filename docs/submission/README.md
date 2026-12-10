# Group 17 · Project 12 submission

- [Six-page report](Group17-Project12-Report.pdf), [editable LaTeX source](latex/main.tex) and [Markdown version](Group17-Project12-Report.md).
- [Print poster](Group17-Project12-Poster.pdf), 56 × 86 cm portrait, as required by the course printing notice. [Editable source](poster/build.py).
- [Monitoring-matrix replay](Group17-Project12-Demo.html). Open the HTML file locally and expand either evidence list to show the ten ranked messages. The page uses saved evidence and runs without a model server.
- [Development baseline failure distribution](../../evaluation/bm25_development.md#evidence-review), [held-out results](../../evaluation/formal_results.md), and [seven paired cases](../../evaluation/formal_cases.md).

## December 10 revision

The [supplement](../../evaluation/supplement.md) adds E5 on 337 held-out questions and an exploratory reply-aware run on the 90 development questions. The two original methods and their recorded results remain unchanged. The monitoring-matrix demo still covers the original paired case.

The [audit table](evidence-audit.csv) contains the 60 original BM25 development misses. Labels are provisional and overlap. Each method records whether the actual QA request changed and whether the judge credited the new answer. For the 38 cases flagged for missing evidence, the table lists the outside posts cited in the prior review. The overlap flag checks whether at least one cited post appeared in that method's top ten for that UID. Blank overlap fields mean this check did not apply. The direct-link count covers the first three original BM25 messages before the two-parent limit. These are selected case checks, with no benchmark recall estimate.

## Build the report

The report uses the course-provided `neurips_2026_for_aiaa4051.sty` with the template's `empty,final` options. Compile `main.tex` with Tectonic or upload the three files in `latex/` to Overleaf and select `main.tex` as the main document.

```bash
cd docs/submission/latex
tectonic main.tex
cp main.pdf ../Group17-Project12-Report.pdf
```

The author block lists both team members. Add any additional author details required by the course in the `\author` block.

## Rebuild the print poster

The diagram shows all ten ranks on each side of [the monitoring-matrix case](Group17-Project12-Demo.html). IDs are numeric suffixes of Technology messages. An endpoint below the dashed line means the message fell outside that method's ten, with no rank implied. The seven plus and minus symbols each denote one [paired verdict change](../../evaluation/formal_cases.md).

Use Python 3.12 and ReportLab 4.4.9 in a separate environment. The source uses Arial Regular, Arial Bold and Georgia Bold from macOS. Elsewhere supply the three TrueType files via `--regular`, `--bold` and `--display`, respectively. The script checks text widths. Confirm 560 × 860 mm portrait in the PDF properties and print at actual size.

```bash
python3 -m venv cache/venv-poster
cache/venv-poster/bin/python -m pip install reportlab==4.4.9
cache/venv-poster/bin/python docs/submission/poster/build.py
```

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

For the [supplemental runs and pairwise checks](../../evaluation/supplement_run.md), use the frozen Mac configuration and original files described there. For the [Dense baseline](../../retrieval/DENSE.md), use the published [development input and receipt](../../artifacts/dense-development/README.md) or regenerate with the documented model. To recreate model answers and judgments, use the recorded [Mac deployment and formal commands](../../evaluation/formal.md) on the matching model host. The clean-directory check covers CPU retrieval and input validation. The saved model-run summaries report the original results.

## One-minute demo

1. Read the question. It asks about the monitoring matrix and explicitly names NotificationAgent as the precedent.
2. Show Msg_2006 at original rank 10. It contains the stability gate and all three labels.
3. Expand the weighted evidence list. The reply Msg_2391 is still there at rank 3, while its parent is outside the top ten. Explain why the recorded answer could repeat the analytics handoff and omit the labels.
4. Close with the held-out result, 86/337 for BM25 and 83/337 for the weighted variant. The case illustrates a concrete evidence loss. Several ranks changed together, so this example cannot isolate the effect of the displaced message.

When assembling the final Canvas ZIP, replace both PDFs and their sources together. Include the demo, code, result records, all 14 pinned GroupMemBench data files and the two primary formal retrieval inputs with their receipt. Include the supplemental retrieval inputs or their pinned reproduction instructions. The report-and-poster archive alone is not the Canvas submission. The Git checkout uses the documented command to obtain the data. The training and inference weights are available through their documented model releases. The complete raw formal QA/judge review archive remains with the evaluation contributor as recorded in the results.

## Canvas handoff

One group member uploads the single ZIP to Assignments → Group Project Materials by December 17, 2026 at 11:55 PM. For TA-arranged printing, upload the standalone 56 × 86 cm poster PDF to the regular shared folder by December 10. The PDF report includes an Individual Contributions section.
