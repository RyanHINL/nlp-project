# Source checks for channel-weighted BM25

Each row pairs the frozen Mac BM25 run with the channel-weighted run on the same development UID. A check mark is a correct verdict from the frozen local judge under the official scoring rule. The evidence observations come from an AI review and await human adjudication.

## Changed rankings and triggered abstentions

The 11 changed rankings and five triggered abstentions cover 13 distinct questions. The local judge scored 4/11 for BM25 and 5/11 for channel BM25 on the changed rankings, with one gain and zero losses. It accepted all five triggered abstentions under each method. The table includes each question once. Message IDs belong to the domain in the UID. Ranks run from 1 to 10. Source messages outside both top tens were read only during offline review.

| Development UID | BM25 | Channel | Evidence checked |
|---|:---:|:---:|---|
| `Finance/user_implicit/user_implicit_9` | ✗ | ✗ | New rank 10, User_4’s Msg_8805, asks for outlier coverage. User_13’s precise calculation-only vs. full-audit-trail decision in Msg_2380 stays outside both lists. |
| `Finance/term_ambiguity/term_ambiguity_29` | ✗ | ✓ | QA changed from declining to “EOD July 8”. Msg_24223 moves 5→1 and gives that date for IT delivery. Msg_18798 explicitly assigns Finance Ops the same deadline and stays outside both lists. |
| `Finance/abstention/abstention_33` | ✓ | ✓ | Msg_2921 and Msg_2712 still ask for the ETA to be reported today. New rank 9, Msg_20788, asks for a rerun timestamp. None supplies the actual time. |
| `Finance/abstention/abstention_38` | ✓ | ✓ | A mention of NovaFlow in Msg_5007 moves 10→8. It names a previous project. The two new KYC messages leave the current vendor unnamed. |
| `Technology/user_implicit/user_implicit_4` | ✓ | ✓ | Only order changes. Both answers include the three gaps from User_11’s first-ranked Msg_104. The new final adds rollout and rollback details from User_7 (Msg_513, Msg_23835). Their attribution to the asker needs human review. |
| `Technology/user_implicit/user_implicit_8` | ✗ | ✗ | Only order changes. Msg_15648 moves 3→1 but is from User_11. User_7’s Msg_5288 gives both timestamps, the counters and fallback outside both lists. |
| `Technology/user_implicit/user_implicit_26` | ✗ | ✗ | Both answers give team validation or signoff. User_9’s own gate, Platform alignment on access patterns, stays first in Msg_9070. User_15’s separate signoff request moves 9→8. |
| `Technology/term_ambiguity/term_ambiguity_15` | ✗ | ✗ | New rank 10, Msg_8445, asks the team to confirm scope. The message specifying release impact as the criterion, Msg_22160, stays outside both. |
| `Technology/term_ambiguity/term_ambiguity_22` | ✗ | ✗ | Two incoming dashboard messages discuss exception presentation and layout. Msg_13912 explicitly moves the edge cases to hardening and is absent from both lists. |
| `Technology/term_ambiguity/term_ambiguity_41` | ✗ | ✗ | New rank 10, Msg_25416, gives a deadline for source mappings. The original fallback request (Msg_22388) and reply proposing a later date (Msg_22398) are both outside. |
| `Technology/abstention/abstention_24` | ✓ | ✓ | Four messages enter. Msg_16500 moves 7→4 and attributes the requests to “adjacent teams”. None of the incoming four names the requester. |
| `Finance/abstention/abstention_34` | ✓ | ✓ | Order unchanged. Msg_8466 mentions two unstable fields and two patterns without identifying the fields by name. |
| `Technology/abstention/abstention_39` | ✓ | ✓ | Order unchanged. Msg_13541 requests the literal fallback label. Msg_18155 describes UTC storage. The reviewed messages give no label. |

On six of the eight answerable questions with changed rankings, an original statement directly addressing the question stayed outside both lists. On the other two, the asker's direct answer remained at rank 1. For all five triggered abstentions, the passages left the requested item unspecified. The same-channel context sometimes supplied a nearby person or date, making it important to check the exact requested action. These counts describe these cases only. The benchmark provides no official supporting-message IDs.

## Controls and inspection

The three preselected controls had identical ordered QA inputs across methods. The joined records preserve both actual model answers and verdicts.

- `Finance/multi_hop/multi_hop_4` — Both answers give intent-only review and its exception, as stated in Msg_892 at rank one.
- `Finance/user_implicit/user_implicit_8` — Both answers list thresholds, controversies and approvals. User_3’s explicit request about how three groups interpret the outputs remains sixth. The unchanged answer misses that relationship. The same asker also raised other blockers.
- `Technology/multi_hop/multi_hop_24` — Both answers identify the exception lane, named owner and last approved schema hash. These appear together in Msg_27529 at rank seven.

All 79 questions with identical QA inputs retained their original strict verdict.

The local file `results/channel-bm25-development-001/evidence-review.jsonl` contains 16 distinct case records. Each includes both ordered message-ID lists, rank changes, verbatim quotes tied to domain, author, channel, phase, time and reply target, both model answers, strict verdicts, request digests, and a separate pending human-review field. The corresponding full model requests and outputs are in the two referenced `dev.judge.jsonl` files.
