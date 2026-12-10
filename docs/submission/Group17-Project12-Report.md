# Do Channel and Reply Cues Help Multi-Party Question Answering?

YU HIN LIANG, Haoang GUO · AIAA 4051 Natural Language Processing · Group 17 · Project 12 · Fall 2026

## Abstract

A message can match a question and still describe the wrong team's decision. We test whether channel names and reply links help select ten messages for question answering over 60,000 GroupMemBench messages. On 337 held-out questions, a frozen local judge credited 86 answers from BM25, 83 from channel-weighted BM25 and 68 from a supplemental dense E5 run. Channel weighting changed 55 inputs, producing two gains and five losses. A follow-up on 90 development questions added missing parent posts and tied BM25 at 30 correct, with six gains and six losses. In 38 baseline errors where our audit located evidence outside the top ten, this rule changed 19 inputs but recovered none of the specific posts cited for those questions. For these errors, the strongest limitation was the choice of which replies to follow.

## Introduction

Consider a question about how a monitoring team should classify failures after adopting a rule from a notification team. The question names the notification channel. The monitoring team wrote the rule that answers it. A retriever that rewards the named channel can demote the very message the reader needs. A later reply may mention the rule without repeating it.

We study a practical choice under a fixed context budget. When should the system give a message a higher rank because of where it was posted or which message it answers? Our primary intervention uses a channel inferred from the question. We compare it with lexical and dense content retrieval. We then use observed failures to examine a narrower alternative on development questions, following direct reply links.

We evaluate changes one question at a time. For each change in the judge's decision we can compare the actual input, the answer that survived extraction and the source conversation. This distinction matters when a correct date belongs to another speaker, or when two differently worded refusals receive opposite grades.

## Related work

GroupMemBench [1] provides synthetic multi-channel histories, six question types and an evaluation procedure for agent memory. EverMemBench [2] also studies long-horizon multi-party memory. We use GroupMemBench throughout. BM25 [3] ranks messages by lexical relevance. E5 [4] maps a query and a passage to vectors so that differently worded statements can be close. Our interventions use conversational metadata during selection, before the language model reads the evidence.

## Retrieval and evaluation protocol

### Data and information boundaries

We used the Finance and Technology domains, each with 30,000 messages. The fixed split stratifies 427 questions by domain and question type. Development contains 44 Finance and 46 Technology questions. Evaluation contains 170 and 167, respectively. Both splits share the same conversation history within each domain. The held-out result therefore measures performance on new questions about known conversations.

We joined records by domain, question type and original question ID. A message ID is unique only within its domain. Retrieval used the question and public asker ID. The QA model saw that identity, the question and ten ordered passages, including speaker, channel, timestamp and reply information. No reference, question-type label, method name or evaluation annotation entered the QA prompt.

### Four ways to select ten messages

**BM25.** We used the released message text builder and BM25Okapi. The public asker ID precedes the question. A high lexical score can identify exact terms such as a project name, but several teams may use the same terminology.

**Dense E5.** We prefixed the same query and each passage for intfloat/e5-small-v2, capped encoder inputs at 512 tokens, applied masked mean pooling and L2 normalization, and ranked by exact cosine similarity within the domain. Development used CUDA FP32. The later held-out run used CPU ONNX FP32 at the same revision. Before evaluation, a replay matched all 900 development ranks and all 90 rendered QA inputs. This check establishes agreement on development only.

**Channel-weighted BM25 (Channel).** We selected a channel when the question named exactly one channel, or, in the absence of a channel name, exactly one phase that mapped to a single channel. Matches used complete names and ignored case. Within BM25's first 50 candidates, matching messages moved up ten rank positions. Original rank broke ties. We kept the best ten, reverting to the original list when the hint was ambiguous or absent. We froze the pool and boost before the primary evaluation.

**Reply-aware BM25 (Reply).** We kept the first three BM25 hits and followed their direct parent links in rank order within the same domain. We inserted at most two distinct missing parents after rank three, protected any parents already present, and filled the remaining slots in BM25 order. A parent could come from anywhere in the domain. We fixed this one-hop rule before running it on development only.

### Answer generation and scoring

The same frozen Qwen2.5-7B-Instruct deployment ran locally in BF16 on Apple Metal. Each stage used temperature 0.2, top-p 1 and seed 0, with one request at a time. The 4,096-token window reserved 512 tokens for QA and 256 for judging. Over-budget requests would be rejected. The judge received only the question, reference and extracted final answer in a fresh request. We used the released prompts and extractor. After removing nonletters and lowercasing the verdict, only an exact match to “correct” earned credit. Accuracy is the number of credited answers divided by the number of planned questions.

**Each row pairs a method with BM25 by question. Changes count different QA inputs. Gains and losses count verdicts that switched in favor of the method or BM25, respectively.**

| Split | Method | Changes | Both right | Gains | Losses | Both wrong |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Dev (90) | E5 | 90 | 15 | 11 | 15 | 49 |
|  | Channel | 11 | 30 | 1 | 0 | 59 |
|  | Reply | 61 | 24 | 6 | 6 | 54 |
| Held out (337) | Channel | 55 | 81 | 2 | 5 | 249 |
|  | E5 | 337 | 44 | 24 | 42 | 227 |

## Results across questions and domains

We distinguish the original BM25 versus Channel comparison from two follow-ups. We added the held-out E5 baseline after seeing the primary results. Reply is an exploratory development experiment. Every score below comes from the same local judge and the official aggregation rule.

### Development results

**Development. Correct answers (accuracy) on the same 90 questions.**

| Group | N | BM25 | E5 | Channel | Reply |
| --- | ---: | ---: | ---: | ---: | ---: |
| Multi-hop | 19 | 4 (21.1%) | 5 (26.3%) | 4 (21.1%) | 6 (31.6%) |
| Knowledge update | 15 | 8 (53.3%) | 6 (40.0%) | 8 (53.3%) | 8 (53.3%) |
| Temporal | 17 | 3 (17.6%) | 0 (0.0%) | 3 (17.6%) | 3 (17.6%) |
| User-implicit | 9 | 3 (33.3%) | 3 (33.3%) | 3 (33.3%) | 4 (44.4%) |
| Term ambiguity | 18 | 1 (5.6%) | 3 (16.7%) | 2 (11.1%) | 1 (5.6%) |
| Abstention | 12 | 11 (91.7%) | 9 (75.0%) | 11 (91.7%) | 8 (66.7%) |
| Finance | 44 | 16 (36.4%) | 17 (38.6%) | 17 (38.6%) | 14 (31.8%) |
| Technology | 46 | 14 (30.4%) | 9 (19.6%) | 14 (30.4%) | 16 (34.8%) |
| **Overall** | **90** | **30 (33.33%)** | **26 (28.89%)** | **31 (34.44%)** | **30 (33.33%)** |

The rule identified a unique channel for 34 questions. Reranking changed 11 inputs. Channel gained one answer and lost none. E5 gained 11 over BM25 but lost 15. Its strongest relative result was on term ambiguity, with three correct versus one. It missed all 17 temporal questions.

Reply inserted one parent for 24 questions and two for 37. Among these 61 changed inputs, both methods answered 18 correctly, each alone answered six correctly and both missed 31. The 29 unchanged inputs received identical verdicts across independent calls. Net gains on multi-hop (+2) and user-implicit (+1) questions were offset by three fewer correct abstentions.

### Held-out results

**Held out. Correct answers (accuracy) on 337 questions. E5 is supplemental.**

| Group | N | BM25 | E5 | Channel |
| --- | ---: | ---: | ---: | ---: |
| Multi-hop | 70 | 19 (27.1%) | 15 (21.4%) | 20 (28.6%) |
| Knowledge update | 53 | 11 (20.8%) | 6 (11.3%) | 10 (18.9%) |
| Temporal | 65 | 9 (13.8%) | 7 (10.8%) | 9 (13.8%) |
| User-implicit | 34 | 17 (50.0%) | 12 (35.3%) | 16 (47.1%) |
| Term ambiguity | 70 | 2 (2.9%) | 1 (1.4%) | 1 (1.4%) |
| Abstention | 45 | 28 (62.2%) | 27 (60.0%) | 27 (60.0%) |
| Finance | 170 | 49 (28.8%) | 38 (22.4%) | 49 (28.8%) |
| Technology | 167 | 37 (22.2%) | 30 (18.0%) | 34 (20.4%) |
| **Overall** | **337** | **86 (25.52%)** | **68 (20.18%)** | **83 (24.63%)** |

Channel changed 55 inputs. Of these, 53 changed membership and two changed only the order. Within those 55, the number correct fell from 10 to 7. The other 282 inputs kept the same verdict. Across all 337 questions, BM25 led Channel by 0.89 percentage points. The methods tied in Finance, and Channel lost three net answers in Technology.

BM25 led E5 by 5.34 percentage points. All 337 inputs differed. E5 gained 24 correct answers over BM25 and lost 42. Against Channel on the same questions, E5 gained 24 and lost 39.

## Which failures did the new inputs address?

An AI-assisted audit screened all 90 development questions under original BM25, including 60 automatic misses. It inspected all ten passages and the source history for 43 questions, all ten passages for 13 more, and selected passages for the remaining 34. To flag missing evidence, the audit required a full top-ten check and an identifiable source message outside that list. Labels are provisional and can overlap. We retained the automatic scores throughout.

**Audit of 60 BM25 development misses. Each pair gives the count of changed inputs followed by the count newly correct. Rows overlap.**

| Provisional error label | Cases | E5 | Channel | Reply |
| --- | ---: | ---: | ---: | ---: |
| Necessary evidence outside the top ten | 38 | 38 / 7 | 6 / 1 | 19 / 0 |
| Time, update or reply relation | 17 | 17 / 2 | 1 / 0 | 12 / 1 |
| QA missed a detail present in the input | 15 | 15 / 3 | 1 / 0 | 11 / 3 |
| Ambiguous reference or competing instructions | 14 | 14 / 2 | 1 / 0 | 7 / 1 |
| Speaker, group, topic or task attribution | 11 | 11 / 3 | 4 / 1 | 8 / 0 |
| Potential semantic judging error | 6 | 6 / 1 | 0 / 0 | 5 / 2 |
| Unsupported judge explanation | 5 | 5 / 0 | 0 / 0 | 3 / 1 |
| Final-answer extraction or technical issue | 1 | 1 / 0 | 0 / 0 | 1 / 1 |

### Checking whether the missing posts returned

For each of the 38 missing-evidence cases, we took the outside messages cited in the original audit and looked for their domain and message IDs in each alternative top ten. The audit recorded 54 question-message pairs. A match requires the same question and source message. This retrospective check covers only selected errors. The benchmark supplies no gold supporting-message IDs, and other messages could convey the same information.

E5 included at least one cited post on nine questions and received credit on six of those nine. It also gained one question without a cited match. Channel and Reply included none of the cited outside posts for those 38 questions. Channel changed six of the inputs and gained one verdict. Reply changed 19 and gained none. Of the 11 misses tagged for attribution, Channel changed four inputs and gained one, while Reply changed eight and gained none.

### A reply can lead to the right message too late

In Finance temporal_11, the question asks when a source owner must mark gaps. A July 14 post asks the owner to mark gaps “by tomorrow”, which supports July 15. Its reply was third in BM25. Only this question among the 38 had a top-three message pointing directly to a cited missing post.

**Finance temporal_11. Two available slots filled before the relevant link.**

| BM25 rank | Retrieved reply | Direct parent | Result under Reply |
| --- | --- | --- | --- |
| 1 | Msg_24062 | Msg_23794 | Inserted at rank 4 |
| 2 | Msg_13659 | Msg_13453 | Inserted at rank 5 |
| 3 | Msg_9543 | Msg_8800 | Outside the top ten |

Both answers declined to give a date. The parent limit explains why this particular message stayed outside the context. The experiment cannot tell us what QA would have answered with that message. For the other 37, adding more slots without changing the first three hits would still leave the cited posts out of reach.

## Tracing gains and losses to the evidence

### A channel name can refer to a precedent

**Technology knowledge_update_34, held out.** User_8 asked how the monitoring matrix now classifies flows. The question cited NotificationAgent, but User_1 had posted the complete rule in MonitoringAgent. The rule requires stable outcomes and correlation IDs before assigning one of three labels. The channel boost promoted two NotificationAgent messages about testing and late requirements.

**Technology knowledge_update_34. The two linked MonitoringAgent messages.**

| Message | BM25 | Channel | Information in the post |
| --- | ---: | ---: | --- |
| Msg_2006 | 10 | Out | Stability gate, then instrumentation cleanup, true gap or manual review. |
| Msg_2391 | 2 | 3 | QA confirms blocker behavior, then analytics classifies the remaining flows. |

BM25's answer supplied the gate and all labels. Channel repeated the reply's handoff to analytics and omitted the labels. The comparison shows that a direct source disappeared. Several messages moved together, so we cannot attribute the answer change to a single rank. We did not apply the development-only Reply method to this held-out example.

### Matching the speaker and the action

**Finance user_implicit_9, development.** User_13 asked which decision they needed about acceptance testing. BM25 included the speaker and phase but described a release decision. Channel brought in User_4’s request for outlier coverage at rank ten (Msg_8805). E5 put User_13's Msg_2380 first. It states the choice between validating the revised calculation alone and validating it with the full audit trail. E5 answered correctly. The other three methods missed the distinction.

**Finance term_ambiguity_29, development.** Channel's sole gain was a July 8 cutoff. It promoted Msg_24223 from fifth to first, but that message assigns delivery to IT. The question asks about Finance Ops. Msg_18798 names Finance Ops and the same date, yet neither list included it. The correct date alone cannot demonstrate that the retriever resolved the responsible group.

### Dense retrieval found a control list but mixed up incidents

**Finance multi_hop_20, held out.** E5 ranked Msg_6118 first and Msg_8311 seventh. Each names the three reconciliation controls in FRA, namely endpoint, cadence and IP allowlist. BM25 missed both messages and declined to answer. E5 listed all three controls.

**Finance multi_hop_42, held out.** BM25 put Msg_28741 first. It explicitly attributes a missed Meridian cutover to unnamed exception owners. E5 omitted that message and answered with a late reporting change and incomplete validation. Several other messages also mentioned Meridian. A shared project name did not distinguish the incident.

### A threshold can be mistaken for a count

**Finance abstention_18, development.** Both lists contained Msg_11959 and Msg_10860. These discuss a two-match threshold for repeatability. The question asks for the actual matched-pair count in the Horizon defect analysis. BM25 declined, while Reply answered “two”. A threshold does not establish the observed total. The two shared messages already contained that number, so we cannot infer which passage led to the answer.

## Interpretation and limitations

**Dates and judgment.** We inspected all seven held-out verdict changes between BM25 and Channel. Both gains involved date wording. In Finance multi_hop_22 the question required YYYY-MM-DD. In multi_hop_11 it gave no format. Both methods saw the full cutoff in Msg_15264, but the judge rejected “July 19” and accepted “2025-07-19”. A human reviewer accepted both forms in the latter case and both qualified sev1 answers. The reviewer kept the original decisions on approval traceability and scope ownership. An AI-assisted second reading agreed on those last two items. We left all automatic totals unchanged.

**Extraction and refusal.** In Technology user_implicit_21, Msg_1077 supplied the three operator actions at rank one under both BM25 and Reply. BM25 put them below the final-answer line, so the extractor retained only the heading. Reply put the actions on that line and gained credit. In Finance abstention_36, both answers said the version ID was unspecified, yet only the longer BM25 answer received credit. A change in score can reflect the extractor or the judge's sensitivity to wording.

**Completeness.** All seven method and split combinations covered every planned question. The two follow-ups added 854 distinct local responses, one answer and one judgment per question. No request exceeded its token budget or required a retry.

**Scope.** One model both answered and judged. Two domains with shared histories give limited evidence about generalization to new conversations. The error labels describe overlapping cases with unequal review depth. No supplemental case received a new human verdict. The held-out E5 comparison was added later, and Reply has no held-out score.

## Conclusion

Under a ten-message budget, the channel boost lost three net answers on 337 held-out questions. Reply broke even on development. The clearest constraint was where the search began. In 37 of 38 audited missing-evidence cases, none of the first three hits pointed directly to a cited missing post. Any stronger claim about structural retrieval would require fresh questions and independent evidence annotations.

## Individual Contributions

**YU HIN LIANG** led BM25 and E5 retrieval, designed the channel reranker, verified the two primary held-out retrieval inputs and prepared the original report, poster and offline demonstration.

**Haoang GUO** led QA, judging, paired evaluation and failure analysis. He completed the held-out E5 comparison, implemented and evaluated the Reply follow-up and revised the report and poster with AI assistance.

[Code and results](https://github.com/RyanHINL/nlp-project/tree/70046a1) · [Paired cases](https://github.com/RyanHINL/nlp-project/blob/70046a1/evaluation/formal_cases.md) · [Supplemental results](https://github.com/RyanHINL/nlp-project/blob/70046a1/evaluation/supplement.md) · [Development error audit](evidence-audit.csv)

## References

[1] Yang et al. GroupMemBench: Benchmarking LLM Agent Memory in Multi-Party Conversations. [Dataset and released code](https://github.com/UCSB-NLP-Chang/GroupMemBench).

[2] EverMemBench. Evaluating Long-Horizon Memory in Multi-Party Conversations. [Benchmark repository](https://github.com/EverMind-AI/EverMemBench).

[3] Robertson and Zaragoza. The Probabilistic Relevance Framework: BM25 and Beyond. 2009. [DOI](https://doi.org/10.1561/1500000019).

[4] Wang et al. Text Embeddings by Weakly-Supervised Contrastive Pre-training. [E5 paper](https://arxiv.org/abs/2212.03533).
