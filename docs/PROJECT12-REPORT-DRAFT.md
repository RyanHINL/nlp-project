# Project 12 report draft

## Task and experimental setup

We tested whether channel metadata improves retrieval-augmented question answering over multi-party conversations in GroupMemBench. We used the Finance and Technology domains and fixed a stratified split of 90 development questions and 337 held-out questions. The splits share a conversation corpus within each domain. The experiment measures generalization to held-out questions over those conversations.

## Retrieval and evaluation

The lexical baseline uses the official BM25 indexing and query construction, which prepends the asker ID to the question when available. Both conditions pass the top ten retrieved messages to the same QA prompt. The channel-aware condition uses a complete channel name matched in the question if that name identifies a unique channel. If the question names no channel, a single matched phase name can identify the channel when that phase occurs in exactly one channel in the domain corpus. For queries with an identified channel, we rerank the top 50 BM25 candidates by subtracting 10 from the rank of each same-channel message. Ties follow the original BM25 order. Queries without a unique channel use the original ranking.

We froze the retrieval rule after development and used the same local Qwen2.5-7B-Instruct BF16 deployment, prompts, context budgets, answer extraction and scoring procedure for both held-out conditions. QA and judging ran as separate requests. Reference answers were joined by UID for judging. The same frozen model served both roles, so we report automatic verdicts under the benchmark's scoring procedure and disclose the local model choice. [Run settings and reproduction commands](https://github.com/RyanHINL/nlp-project/blob/a421afd/evaluation/formal.md)

## Results

| Split | Questions | Original BM25 | Channel-weighted BM25 | E5 Dense |
|---|---:|---:|---:|---:|
| Development | 90 | 30/90 (33.33%) | 31/90 (34.44%) | 26/90 (28.89%) |
| Held out | 337 | 86/337 (25.52%) | 83/337 (24.63%) | — |

The development gain of one correct answer did not carry over to the held-out comparison. Channel weighting produced two gains and five losses on individual questions, for a net change of −0.89 percentage points. Finance was tied at 49/170, while Technology declined from 37/167 to 34/167. Both conditions completed QA and judging for all 337 questions. [Formal evaluation results](https://github.com/RyanHINL/nlp-project/blob/378a4d6/evaluation/formal_results.md)

The top-ten rankings changed on 55 held-out questions. Of these, 53 received at least one different message and two retained the same messages in a different order. The automatic score on those 55 questions went from 10/55 to 7/55. All seven verdict changes were in this subset. The remaining 282 questions had the same QA inputs and final verdicts. Taken together, the held-out results provide no evidence that adding this fixed channel boost improves overall QA accuracy for the two domains studied.

## Limitations and case review

The experiment uses two domains and a question-level split over shared conversations. The small number of changed verdicts limits what we can conclude about the size or consistency of the effect. GroupMemBench does not supply gold supporting-message IDs, so we report QA accuracy and describe ranking changes directly. Establishing whether an incoming or displaced message explains a verdict change requires reviewing the original passages and both answers.

The table below is a retrieval-side index for that review. Entry and exit lists were verified against both local held-out retrieval files. A verdict change does not establish the role of a particular message. The complete model responses and judge traces are in B's review bundle referenced by the formal results.

| Question UID | Automatic verdict favored | Entered top ten | Left top ten |
|---|---|---|---|
| `Finance/multi_hop/multi_hop_11` | Channel | Msg_14522 | Msg_17229 |
| `Finance/multi_hop/multi_hop_22` | Channel | Msg_25481, Msg_21256, Msg_19055 | Msg_22636, Msg_14269, Msg_11921 |
| `Finance/multi_hop/multi_hop_38` | BM25 | Msg_12594, Msg_18765 | Msg_14238, Msg_19725 |
| `Finance/term_ambiguity/term_ambiguity_9` | BM25 | Msg_3779, Msg_10982, Msg_23352 | Msg_25481, Msg_6241, Msg_27401 |
| `Technology/abstention/abstention_18` | BM25 | Msg_23497, Msg_24213 | Msg_25032, Msg_22263 |
| `Technology/knowledge_update/knowledge_update_34` | BM25 | Msg_9412, Msg_6227 | Msg_15235, Msg_2006 |
| `Technology/user_implicit/user_implicit_24` | BM25 | Msg_23569 | Msg_20775 |

## What changed in the seven paired answers

Both Finance gains turned on how the answer expressed a date. On the scope-freeze question, both systems identified July 17, but only the weighted answer supplied the requested `YYYY-MM-DD` form. On the defect-loop question, both systems received a passage giving the full cutoff. The judge rejected “July 19” and accepted “2025-07-19” even though that question specified no format. On a third question, it accepted “June 28” without a year. These gains provide limited evidence that the weighted retriever found a previously missing date.

Two losses illustrate different retrieval effects. On the Technology monitoring-matrix question, the original tenth passage listed all three classification labels. Channel weighting displaced it and retained its reply, which delegated classification to analytics. The weighted answer repeated the delegation and omitted the labels. On the Finance review-gate question, channel weighting actually added a message confirming June 28 and moved up two others supporting that date. The answer nevertheless gave July 18, a deadline for a different phase in the same channel. Channel membership alone did not distinguish the two phases.

The three remaining losses qualify the interpretation of the automatic score. Both answers affirmed the sev1 fast-lane assumption subject to validation, yet only one was accepted. On onboarding traceability, the strongest passage ranked first in both lists, but the answers attached gate-level progress percentages to a specific control. On the abstention question, the weighted answer questioned whether the passages explicitly assigned leadership the final decision. One of its passages instructed leadership to resolve the scope. Two original messages outside both inputs assigned the decision to the PM role without naming an individual. The published totals use the original automatic verdicts. [Seven paired answers and primary-message references](../evaluation/formal_cases.md)

One human reviewer would accept both answers on the July 19 cutoff and the sev1 assumption. On approval traceability, the reviewer accepted the original’s explicit “Incomplete” despite its unsupported use of 84% and rejected the weighted answer’s attribution of 97% to the control. On the abstention question, the reviewer accepted the original and rejected the weighted answer’s additional doubt about leadership’s responsibility. A contributor separately checked source messages using the published answer summaries. A second reading of the complete answers on the latter two cases is pending. These opinions describe four selected cases and do not change the official automatic results. [Review decisions and evidence](../evaluation/formal_cases.md#recorded-human-judgments)
