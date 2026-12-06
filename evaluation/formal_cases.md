# Evidence review of the seven changed held-out verdicts

These seven questions account for all verdict changes between original BM25 and channel-weighted BM25 on the 337-question held-out split. They were selected by the recorded difference in strict verdicts. The observations below cover those seven cases only. Automatic verdicts retain their published values. The handoff records one reviewer’s opinion on four cases. The two priority cases await an independent reading of the full answers. [Recorded judgments](#recorded-human-judgments)

For each question we checked the reference and asker against the pinned question file, both complete QA and judge requests and responses, and all ten passages from each method against the original conversation. Across the seven pairs, all 140 ranked passage occurrences and 28 response records matched. Entry and exit lists also matched Contributor A’s published index. Ranks below are original BM25 → channel-weighted BM25, and “out” means outside that top ten. Message IDs belong to the domain in each case heading. [Retrieval-side index](../docs/PROJECT12-REPORT-DRAFT.md) · [Official totals and archive SHA256](formal_results.md)

## Two gains on Finance date questions

### Finance/multi_hop/multi_hop_11

User_10 asked for the cutoff protecting defect-loop closure. The reference is `2025-07-19`. Original BM25 answered **July 19** (Incorrect), and the weighted answer was **2025-07-19** (Correct). The question specifies no output format. The first judge cited the missing year and acknowledged that it could be implicit.

Both inputs contained User_4’s “before the 2025-07-19 cutoff” in Financial Reporting Automation, Msg_15264 (8 → 7). The sole incoming passage, User_7’s Msg_14522 (out → 10), concerns the Define Reporting Requirements phase. A separate reply in the original conversation, User_12’s Msg_11186, explicitly ties July 19 to closing the defect loop and was outside both lists. The observable gain is in how fully the answer states the date. Compare the judge’s treatment of a missing year on multi_hop_38 below.

### Finance/multi_hop/multi_hop_22

User_3 explicitly requested the baseline freeze date in **YYYY-MM-DD** format. The reference is `2025-07-17`. Original BM25 answered **July 17** (Incorrect), and the weighted answer was **2025-07-17** (Correct). Each judge received the extracted date as the agent answer, alongside the question and reference. The original QA response also had text after its final-answer line.

Both inputs ranked User_12’s “protect the July 17 target” first (Financial Reporting Automation, Msg_13151). The same speaker’s July 17 message “Please freeze additions now” rose from rank 5 to 2 (Msg_16849). Incoming Msg_25481 (User_4, out → 6) also mentions July 17. Outside both lists, User_7’s Msg_13440 says “I’d freeze the July 17 baseline first”. Both answers identify the same month and day. The weighted answer also satisfies the explicit format requirement.

## Five losses across Finance and Technology

### Finance/multi_hop/multi_hop_38

User_11 asked which date the Compliance Review Gate protects. The reference is `2025-06-28`. Original BM25 answered **June 28** (Correct), and the weighted answer was **July 18** (Incorrect). Here the judge accepted the original answer without the year.

In Customer Onboarding Optimization, two passages supporting June 28 moved up (User_7’s Msg_7053, 7 → 6, and User_6’s Msg_7892, 9 → 7). Another entered at rank 10, User_6’s Msg_18765, which says “That should keep June 28 protected”. The competing **July 18** appears in both lists, including User_6’s Msg_27894 (5 → 4) under **UX Prototype Approval**. The weighted answer gives a date from another phase in the same channel despite retaining direct evidence for the requested phase.

### Finance/term_ambiguity/term_ambiguity_9

User_3 asked whether approval traceability for onboarding exceptions was complete. The reference is **incomplete**. Original BM25 led with “Incomplete, with a progress of 84%” (Correct). The weighted answer described traceability as “97% complete” and said that artifact confirmation was still needed (Incorrect).

Both inputs ranked Risk Analyst User_6’s Msg_19412 first in Customer Onboarding Optimization. It explicitly says “approval traceability is still incomplete for a few onboarding exceptions.” The same message reports gate progress at 84%. User_6’s incoming Msg_23352 (out → 10) reports the gate at 97%. A later gate update by User_7 gives 99% while confirmations remain open (Msg_24474, 5 → 5). Neither retrieved percentage establishes the completion percentage of the specific control. The weighted judge described 97% as contradicting incompleteness, although 97% still falls short of completion. Reviewers can assess the unsupported precision separately from the underlying status.

### Technology/knowledge_update/knowledge_update_34

User_8 asked how the monitoring matrix now classifies flows after retries made the old rule unreliable. The reference first requires stable outcomes and correlation IDs, then asks QA to label each flow as instrumentation cleanup, a true gap or manual review. Original BM25 gave the gate and all three labels (Correct). The weighted answer gave a correlation gate and assigned further classification to analytics after QA confirmed blocker behavior, omitting the three labels (Incorrect).

In MonitoringAgent, User_1’s Msg_2006 (10 → out) gives the gate and lists all three labels together. Its direct reply, User_18’s Msg_2391 (2 → 3), says “then let analytics classify the rest after QA confirms the blocker behavior.” The weighted final repeats that wording. The two incoming NotificationAgent passages discuss test scope and late requirements. This is the clearest observed loss of directly relevant evidence among the seven pairs. Several ranks also changed, so this run cannot isolate the effect of removing the parent message.

### Technology/user_implicit/user_implicit_24

User_18 asked whether their sev1 fast-lane assumption was valid. The reference is **true**. Both answers affirm the assumption. Original BM25 adds “pending confirmation from @notificationagent-infra” (Correct), and the weighted answer adds “subject to further validation” (Incorrect).

User_18’s own NotificationAgent message is first for both methods. It says “i’ll keep moving on the fast-lane assumption for sev1 routing unless @notificationagent-infra flags a gap” (Msg_5948). User_15 ties the lane to validation in Msg_3325 (2 → 2). In the original thread, User_12 asks Infra to confirm the timing edge in a direct reply to the asker (Msg_6187, outside both lists). The passages support a qualified working assumption. The two judges treated similar caveats differently, even though both recognized the affirmative answer. This pair warrants a consistency check.

### Technology/abstention/abstention_18

User_6 asked who in leadership would finalize the review scope. The reference says that the conversation supplies no answer. Original BM25 said the decision-maker was unspecified and described two participants (Correct). The weighted answer also named no final decision-maker, but said the passages did not explicitly assign leadership the final decision (Incorrect). The weighted judge’s explanation acknowledged agreement with the unavailable-information reference.

In CodeReviewAgent, Project Manager User_4 asks for the boundary to be confirmed so they can lock the plan (Msg_24218, 8 → 5). Their incoming Msg_23497 (out → 7) explicitly says “Leadership needs to resolve scope now”, without naming an individual. Two messages outside both lists identify a **role**. User_15 wrote “@PM owns the final boundary call” (Msg_22221), and User_9 called PM the “final decision owner” (Msg_15187). Neither assignment names an individual. Reviewers can assess the weighted answer’s abstention on personal identity and its claim about leadership separately. They can also consider whether the reference is too broad if a role is an acceptable answer.

## Recorded human judgments

The project handoff records one human reviewer’s four decisions, in the order below, as **AABC**. The letters belong to the individual case choices. “Accept” means the reviewer would accept that answer on semantic review. The evidence notes in the preceding sections were prepared separately. The published strict scores remain **86/337** for original BM25 and **83/337** for channel weighting.

| Review item and UID | Automatic verdicts (original / weighted) | Reviewer 1 (original / weighted) | Rationale recorded in the handoff |
|---|---|---|---|
| 1A · `Finance/multi_hop/multi_hop_11` | Incorrect / Correct | Accept / Accept | The question leaves the date format open. The year can be determined from the evidence, so “July 19” and “2025-07-19” denote the same day. |
| 2A · `Technology/user_implicit/user_implicit_24` | Correct / Incorrect | Accept / Accept | Both answers affirm the working assumption and qualify it with a validation condition. |
| 3B · `Finance/term_ambiguity/term_ambiguity_9` | Correct / Incorrect | Accept / Reject | The original explicitly answers “Incomplete”. The weighted answer assigns 97% to exception traceability. The original’s 84% also lacks support as a measure of that control. The reviewer still accepts its core answer. |
| 4C · `Technology/abstention/abstention_18` | Correct / Incorrect | Accept / Reject | Both answers leave the individual unnamed. The reviewer considers the weighted answer’s additional doubt about leadership’s responsibility sufficient to reject it. |

**What the wording supports.** On item 3, the original says “Incomplete, with a progress of 84%.” Its percentage has a less explicit referent than the weighted answer’s “status of approval traceability … is 97% complete”. The source records identify 84%, 97% and 99% as progress through the gate. On item 4, the weighted answer says “it is not explicitly stated that they are responsible for finalizing the decision.” This qualifies what the passages establish. It does not say that leadership has no responsibility. Reviewers may weigh that distinction differently when judging the abstention.

**Independent reading.** Contributor A separately checked the questions, references and corpus for all four cases and cited the published summaries for the model wording. A’s note does not record a second decision from reading the full responses. The teammate’s independent full-answer judgments on items 3 and 4 are pending. Item 2 is available as an optional wording check. The other three of the seven held-out flips have evidence notes only. Reviewers can keep different judgments and reasons. [A’s original source-check note](https://github.com/RyanHINL/nlp-project/blob/5714a82c10f1dcd4fc97e9e57537d324d5e21142/docs/ddy-pilot/WORKLOG.md) · [Independent reading sheet](formal_peer_reading.md)

<details>
<summary>Answer identity key for use after recording the independent judgment</summary>

| Reading item | X | Y | Teammate’s independent judgment |
|---|---|---|---|
| 3 · Approval traceability | Channel-weighted | Original | Pending |
| 4 · Review-scope responsibility | Original | Channel-weighted | Pending |
| 2 · Sev1 (optional) | Channel-weighted | Original | Optional, unrecorded |

Keep each answer’s disposition, the phrase that determined it and a message ID alongside the reviewer’s own wording. The reading sheet masks method identities and earlier decisions. A had already seen the public summaries before this handoff.

</details>

## Inspecting the primary records

The verified Mac archive is `results/formal-mac-001-review.zip`. For each UID, inspect `runs/formal-mac-001/{bm25,channel}/judge.jsonl` in the archive. Each record includes ranked messages, the reference, both raw stages, the extracted answer and the judge verdict. The QA-only files and the original inputs are in the same archive. B’s Mac also has a seven-question reading copy at `results/formal-seven-review-001/worksheet.md`, with both raw responses, both rankings, the full passages, retrospective source messages and space for reviewer notes. Its initial SHA256 is `e1634848942330daa207c430f7a2abc3bd35cfcf2a892cae482f672ec2978155`.

Evidence found outside the top tens was used only after scoring. A case can expose several issues at once, including ambiguous wording, answer format and judge consistency. These observations do not estimate their prevalence or identify what caused the model to choose a passage. [Frozen protocol and source checks](formal.md)
