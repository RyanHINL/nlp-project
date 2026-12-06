# Channel-aware memory retrieval for multi-party question answering

AIAA 4051 Natural Language Processing · Final Project 12 · Fall 2026

## Abstract

A memory retriever for multi-party conversations must preserve who said what and where it was said. We compare lexical BM25, dense E5 retrieval, and a channel-weighted BM25 variant on GroupMemBench. The variant identifies a channel from an explicit name or a uniquely mapped phase and boosts matching messages within the lexical candidate list. On 90 development questions, frozen local-model grading gives 30 correct for BM25, 26 for E5, and 31 for channel-weighted BM25. On 337 held-out questions, the two BM25 methods score 86 and 83, respectively. The reranker changes 55 evidence lists and yields two automatic gains and five losses. Review of those seven pairs shows that both gains involved date presentation and that one loss coincided with displacement of a message containing the complete classification rule. Under this protocol, the channel boost did not improve held-out QA accuracy.

## 1. Motivation

Conversation histories distribute decisions across speakers, rooms, and time. A message can share vocabulary with a question while referring to a different participant's task or a deadline in another project phase. Replies can also assume that the reader has seen an earlier rule. Word matching and embedding similarity offer complementary ways of finding plausible passages, but either can return a plausible message from the wrong part of the conversation.

Our research question is whether question-derived channel information helps a conventional lexical retriever supply better context for downstream QA. We use a single fixed boost as a controlled intervention. It changes how messages are ranked and retains passages from other channels in the candidate pool. This experiment tests one form of group awareness. Speaker-specific and reply-aware retrieval are directions suggested by the failure analysis.

## 2. Related work

GroupMemBench provides multi-channel conversations and six question categories for evaluating multi-party agent memory [1]. Its released retrieval and scoring code defines the baselines and answer evaluation procedure used here. EverMemBench offers a complementary long-horizon multi-party benchmark [2]. Our experiments use only GroupMemBench. BM25 scores lexical relevance through term weighting [3], while E5 encodes passages and questions into a common embedding space [4]. We use these approaches to compare two content-based rankings before evaluating an explicit channel prior.

---page---

## 3. Data and retrieval

We use 60,000 messages and 427 questions from the Finance and Technology domains. A fixed, domain-and-category-stratified split reserves 90 development questions and 337 held-out questions. The development split has 44 Finance and 46 Technology questions; the held-out split has 170 and 167. The domain conversation histories are shared across splits, so the study evaluates generalization to unseen questions over known conversations.

### 3.1 Content-based baselines

BM25 uses the released message text builder and BM25Okapi ranking. We prepend the public asker ID to the question when available. The dense baseline uses the same query text, intfloat/e5-small-v2 with query and passage prefixes, masked mean pooling, L2 normalization, a 512-token embedding limit, and exact cosine ranking within the query's domain. We used the pinned FP32 CUDA E5 configuration for the reported dense results. Both methods attach the released passage metadata after ranking and return ten messages in rank order.

### 3.2 Channel-weighted BM25

We build channel and phase dictionaries from the domain conversation corpus. Matching is case-insensitive and checks complete names with word boundaries.

- A unique explicit channel mention selects that channel. Multiple explicit channel matches leave the ranking unchanged.
- If the question mentions no complete channel name, one exact phase match can select a channel when the phase maps to only one channel in the domain.
- When a channel is selected, retrieve 50 candidates with BM25. For a matching channel, set adjusted rank to original rank minus 10. Otherwise retain the original rank. Sort by adjusted rank and then original rank, and keep the first ten.
- Without a unique channel, use the original BM25 top ten. Reference answers are joined only for judging. The retrieval rule uses the question, public asker metadata, and conversation data.

This deterministic rule lets same-channel evidence move forward while keeping a path for cross-channel evidence. Complete-name matching limits its coverage, and a channel can contain several phases with similar vocabulary. The original development configuration fixed the 50-candidate pool and 10-place rank boost before evaluation.

### 3.3 Reproducibility

Fixed data checksums, question UIDs, and ordered-evidence fingerprints accompany the retrieval code. The evaluation entry points validate the published retrieval evidence before sending requests, record requests and outputs separately for QA and the judge, and support resuming an interrupted run. The offline demo replays one saved trajectory.

---page---

## 4. Evaluation protocol and development results

The same frozen Qwen2.5-7B-Instruct BF16 deployment on Apple Metal served QA and judging in separate requests for all reported conditions. We used the pinned model and tokenizer revision, released prompts and answer extractor, and official aggregation rule. Temperature was 0.2, top-p was 1, and the seed was 0. The context limit was 4,096 tokens with reserves of 512 for QA and 256 for judging. The scorer joined the reference answer by full question UID. Every reported condition completed QA and judging for every planned question.

### Three-way comparison on the same 90 development questions

| Question type | N | BM25 correct | E5 correct | Channel BM25 correct |
| Multi-hop reasoning | 19 | 4 | 5 | 4 |
| Knowledge update | 15 | 8 | 6 | 8 |
| Temporal reasoning | 17 | 3 | 0 | 3 |
| User-implicit reasoning | 9 | 3 | 3 | 3 |
| Term ambiguity | 18 | 1 | 3 | 2 |
| Abstention | 12 | 11 | 9 | 11 |
| Overall accuracy | 90 | 33.33% (30) | 28.89% (26) | 34.44% (31) |

Dense and lexical retrieval showed complementary successes. Dense alone was correct on 11 development questions, while BM25 alone was correct on 15. The dense run had fewer correct temporal answers and more correct term-ambiguity answers in this sample. These counts compare QA outcomes under identical model and evidence budgets.

The channel rule triggered on 34 development questions and changed 11 top-ten lists. The automatic score on those 11 questions rose from 4/11 to 5/11. The single gained answer provided the expected July 8 cutoff. The promoted passage assigned the deadline to IT, while the question asked about Finance Ops. A source message that directly identified Finance Ops remained outside both top-ten lists. This was a reason to treat the development gain as preliminary.

---page---

## 5. Baseline failure taxonomy

The development audit screened all 90 original BM25 outcomes, including 60 automatic misses. It checked complete top tens and original conversations for 43 questions, complete top tens alone for 13, and selected ranked evidence for the remaining 34. The counts below use the 60 automatic misses as the denominator. Tags can overlap, and evidence depth varies by question. They are case-review labels, with no benchmark-provided supporting-message annotation.

| Evidence-review label | Count among 60 misses |
| Necessary information found outside the top ten | 38 |
| Time, update, or reply relation | 17 |
| Retrieved evidence sufficient, QA omitted or misstated a detail | 15 |
| Ambiguous reference, referent, or competing instructions | 14 |
| Speaker, channel, subject, or action assignment | 11 |
| Potential semantic judging error | 6 |
| Judge explanation contradicted or unsupported by the record | 5 |
| Technical or final-answer extraction issue | 1 |

### Representative baseline trajectories

**Reply context.** In Finance temporal_11, BM25 ranked Msg_9543 third. The reply points to its parent and discusses owners marking gaps. The parent, Msg_8800, asks owners to mark gaps by tomorrow in a July 14 message and was outside the top ten. The model declined to provide the date. A reply link can identify missing context without supplying it.

**Evidence use.** In Finance knowledge_update_30, Msg_3163 at rank seven directly gives the conditional merge, frozen-snapshot validation, and Finance approval rule. The model nevertheless declined. Some misses will persist even if retrieval already includes the evidence.

**Extraction.** In Technology user_implicit_21, the first passage listed the required actions. The model placed its list after the final-answer heading, and the official extractor retained only the heading. This case separates the model's generated text from the answer actually scored.

The source-checked comparisons across both baselines cover all 26 development questions with a BM25-versus-E5 verdict difference. They motivate a structured diagnosis across retrieval, evidence use, extraction, and judging. Channel hints target some context mismatches. Parent expansion, participant attribution, and phase-aware ranking would address different parts of the taxonomy and remain untested here.

---page---

## 6. Held-out results

### Paired evaluation on 337 questions

| Question type | N | Original BM25 | Channel-weighted BM25 |
| Multi-hop reasoning | 70 | 19 | 20 |
| Knowledge update | 53 | 11 | 10 |
| Temporal reasoning | 65 | 9 | 9 |
| User-implicit reasoning | 34 | 17 | 16 |
| Term ambiguity | 70 | 2 | 1 |
| Abstention | 45 | 28 | 27 |
| Overall accuracy | 337 | 25.52% (86) | 24.63% (83) |

Both methods were correct on 81 questions and wrong on 249. Only original BM25 was correct on five and only the channel-weighted method on two. The overall difference was -0.89 percentage points. Finance tied at 49/170 while Technology declined from 37/167 to 34/167. The held-out comparison covers the two BM25 variants. E5 is reported on the shared development split.

The ranker changed 55 top-ten inputs. Fifty-three received at least one different message, and two kept the same messages in a different order. Among these 55 questions, the score went from 10/55 to 7/55. The remaining 282 kept the same QA inputs and final verdicts across independent calls. All seven verdict differences occurred on questions whose input changed.

### Demonstration trajectory

**Technology knowledge_update_34.** The question asks how the monitoring matrix classifies flows after applying a rule from NotificationAgent. The named channel triggers a boost, while the complete rule resides in MonitoringAgent. Original BM25 ranked MonitoringAgent Msg_2006 tenth. It described stable outcomes and correlation IDs and gave three labels, namely instrumentation cleanup, true gap, and manual review. The channel-weighted top ten dropped that post. Its reply, Msg_2391, moved from rank two to three and remained available. The weighted answer repeated that reply's analytics handoff and omitted all three labels. Original BM25 supplied the gate and all labels and was marked correct. Several ranks changed, so the comparison identifies a displaced source of direct evidence without isolating its causal effect.

**Finance multi_hop_38.** The weighted ranking added a message confirming June 28 and promoted two others supporting it. The model nevertheless gave July 18, which was also present and belonged to another phase in the same channel. This example separates the presence of evidence from how the model uses it.

---page---

## 7. Interpretation and review

We inspected all seven changed verdicts, pairing the actual supplied passages with generated answers, judge responses, and the original conversation. Both automatic gains involved dates. One question explicitly required YYYY-MM-DD, and the weighted answer complied. The other did not specify a format, and both inputs contained a message with the complete cutoff date. The original answer gave the same month and day without a year. The case review accepted both forms for that question. The two gains therefore offer limited evidence for improved retrieval of dates.

The first human review also accepted both qualified sev1 answers. It retained the original decisions on approval traceability and the scope-owner abstention. In an AI-assisted follow-up, the teammate reviewed the complete paired answers for those last two questions and agreed with the first review. The traceability reference asks whether a control is complete. The stage-level percentages do not measure that control; the baseline directly states that the control is incomplete. On scope ownership, the baseline more directly states that the specific decision-maker is unknown from the given evidence. Two messages outside both top tens assign the decision to the PM role without identifying a person. The manual observations characterize selected cases. The reported totals use the original automatic procedure.

## 8. Limitations and conclusion

The limited number of changed verdicts constrains claims about effect size and generality. The model also serves as its own judge, and some verdicts depend on output formatting or the judge's treatment of a caveat. The split is at the question level over shared histories and covers two domains. GroupMemBench supplies no gold supporting-message IDs for a retrieval-recall estimate. Dense QA was evaluated only on development questions. These conditions limit comparisons beyond the experiments reported here.

On 337 held-out questions the fixed channel boost did not improve overall QA accuracy. Case evidence suggests that selecting a channel is often too broad to separate phases or preserve reply context. A follow-up could retain a relevant parent when a reply is retrieved or test phase-aware ranks on a separately selected development set. These ideas follow from the observed failure modes.

## References and artifacts

[1] Yang et al. GroupMemBench: Benchmarking LLM Agent Memory in Multi-Party Conversations. [Dataset and released code](https://github.com/UCSB-NLP-Chang/GroupMemBench).

[2] EverMemBench. Evaluating Long-Horizon Memory in Multi-Party Conversations. [Benchmark repository](https://github.com/EverMind-AI/EverMemBench).

[3] Robertson and Zaragoza. The Probabilistic Relevance Framework: BM25 and Beyond. 2009. [DOI](https://doi.org/10.1561/1500000019).

[4] Wang et al. Text Embeddings by Weakly-Supervised Contrastive Pre-training. [E5 paper](https://arxiv.org/abs/2212.03533).

[Project code and evaluation records](https://github.com/RyanHINL/nlp-project) · [Seven paired cases](https://github.com/RyanHINL/nlp-project/blob/da4b4d9/evaluation/formal_cases.md)
