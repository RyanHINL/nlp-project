# Dense development results

On the same 90 development questions, the frozen local judge scored E5 Dense **26/90 (28.89%)** and BM25 **30/90 (33.33%)** under the official scoring rule. It credited only Dense on 11 questions and only BM25 on 15, a net change of **-4.44 percentage points**. Its verdict agreed across methods on the remaining 64 questions. Finance moved from 16 to 17 correct, and Technology from 14 to 9.

## Paired outcomes

| Group | Questions | Both correct | BM25 only | Dense only | Both wrong | BM25 correct | Dense correct | Change (pp) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **Overall** | 90 | 15 | 15 | 11 | 49 | 30 (33.3%) | 26 (28.9%) | -4.44 |
| Finance | 44 | 9 | 7 | 8 | 20 | 16 (36.4%) | 17 (38.6%) | +2.27 |
| Technology | 46 | 6 | 8 | 3 | 29 | 14 (30.4%) | 9 (19.6%) | -10.87 |
| Multi-hop | 19 | 2 | 2 | 3 | 12 | 4 (21.1%) | 5 (26.3%) | +5.26 |
| Knowledge update | 15 | 4 | 4 | 2 | 5 | 8 (53.3%) | 6 (40.0%) | -13.33 |
| Temporal | 17 | 0 | 3 | 0 | 14 | 3 (17.6%) | 0 (0.0%) | -17.65 |
| User implicit | 9 | 1 | 2 | 2 | 4 | 3 (33.3%) | 3 (33.3%) | +0.00 |
| Term ambiguity | 18 | 0 | 1 | 3 | 14 | 1 (5.6%) | 3 (16.7%) | +11.11 |
| Abstention | 12 | 8 | 3 | 1 | 0 | 11 (91.7%) | 9 (75.0%) | -16.67 |

A gain or loss counts one UID on which the local judge's verdict changed. Both runs completed QA and judge for all 90 planned UIDs. Both per-type margins matched the pinned upstream summarizer. The largest type-level drop was temporal questions, from 3/17 to 0/17. Term ambiguity rose from 1/18 to 3/18. All 180 retrieval lists contained ten messages. All Dense judgments were nonempty, and every online judgment agreed with final scoring. Three Dense QA responses added prose after their `Final:` line. The official parser kept the entire four-field answer for `Finance/multi_hop/multi_hop_7` and the dates for `Technology/multi_hop/multi_hop_14` and `Technology/temporal/temporal_7`. The trailing text explained their sources or dates. The BM25 parser had dropped answer-bearing list items on a different UID, `Technology/user_implicit/user_implicit_21`.

## Evidence from the paired runs

- **Dense retrieved a later correction.** For `Finance/term_ambiguity/term_ambiguity_28`, both methods ranked Finance/Msg_23218 second. At 20:52 on July 7 it said the format change was “still moving”. Dense alone also retrieved Finance/Msg_23861 at rank 3. At 22:07 it said “it’s frozen unless Finance Ops opens controlled change”. BM25 answered that the change was in progress. Dense answered “frozen”, matching the reference and gaining the point.
- **A named fallback disappeared from the top ten.** For `Technology/multi_hop/multi_hop_24`, BM25 rank 7, Technology/Msg_27529, gave both the exception-lane owner and the last approved dashboard schema hash. BM25 returned both. None of the ten Dense messages came from the named Data Integration Setup phase. Its first hit, Technology/Msg_11688, asks a different fallback question. Dense declined and lost the point.
- **A gain with shared evidence.** For `Finance/user_implicit/user_implicit_8`, User_3 described how “portfolio, risk, and reporting will interpret the screening outputs operationally” in Finance/Msg_12092. It moved from BM25 rank 6 to Dense rank 9. Dense included the reference phrase, while BM25 emphasized thresholds and approvals. Moving the direct message up cannot explain this gain.
- **Two abstentions received different labels.** For `Finance/abstention/abstention_36`, both answers explicitly said the specific training-program version ID was unavailable. Dense rank 1, Finance/Msg_18186, asks HR/Ops to provide the version. The Dense judge reasoned that the answer was “not incorrect” and finished with `Incorrect`. The accepted BM25 and rejected Dense answers are flagged for human review.
- **A correct role assignment received zero.** For `Finance/term_ambiguity/term_ambiguity_43`, Dense rank 1, Finance/Msg_10725, assigned Finance Ops the go/no-go decision. The Dense final explicitly named that role, as does the reference. The judge claimed the final did not say so. Both conditions retain their official zero.

The 90-row comparison records both final answers and verdicts, ten domain-qualified message IDs for each method, and their ranks for the cited messages. All 90 pairs have a case-specific screening note. Each of the 26 verdict changes has a source-checked evidence comparison. Six preselected unchanged comparisons received a second reading. The original text and ranks of 206 earlier BM25 excerpts were checked again for the paired analysis. The two top-ten lists shared an average of 1.42 messages per question, with no common message on 32 of the 90. This measures ranking overlap. GroupMemBench has no official supporting-message IDs from which to compute evidence recall. One generated answer per condition and a shared QA/judge model limit attribution of an individual flip. Human review remains pending. Each domain's questions share the same conversation history across the question-level split. All 337 held-out evaluation UIDs remained outside this experiment.

For a future development experiment, the complementary role and deadline examples support testing reciprocal rank fusion of BM25 and E5 at the same top‑10 budget. Evaluate the same paired cells and review recovered messages separately from changes in answer wording or judge behavior.

## Reproduce and inspect

Contributor A produced the rankings with `dense_e5_small_v2_cuda_fp32` at retrieval commit `2e283d0` and published the JSONL and receipt at `aa326d6`. The encoder used `intfloat/e5-small-v2` revision `ffb93f3bd4047442299a41ebb6fa998a38507c52`. Both QA and judge stages ran on the same Apple Metal BF16 deployment using `Qwen/Qwen2.5-7B-Instruct` revision `a09a35458c702b33eeacc393d103063234e8bc28`, the official prompts, the original ordered passages for QA, and fixed sampling parameters (temperature 0.2, top_p 1, seed 0). The context window was 4,096 tokens with 512 tokens reserved for QA and 256 for judge. The fixed 12 Dense pilot records were reviewed first and then reused for the 90-question condition. [Dense retrieval receipt](https://github.com/RyanHINL/nlp-project/tree/aa326d6c9083a90e835c2baa948757fbc4384b6b/artifacts/dense-development) · [Run and paired comparison commands](dense_handoff.md) · [BM25 development results](bm25_development.md)

| Artifact | Filename | SHA256 |
|---|---|---|
| Dense input | `dense_development_cuda.jsonl` | `1de5ac353b9be71082e3983870fb3ea3ead15aeade48e92889461912bd4a326e` |
| Dense QA | `dev.qa.jsonl` | `87a014eacca612de55ee78f0cb9905bbc42cfa68218d1051bcc972e4a5560bf4` |
| Dense judge | `dev.judge.jsonl` | `87d04f3c85bc445f17c7a3f2b7ff5885d4d86fb506fb4742ee9b5ed454f75f60` |
| Official Dense summary | `summary.json` | `7db1c2bfd8cf263bdbe150533c2f1baeaf299e87f344c1fe33c49004529f7834` |
| Paired scores and ranks | `paired-with-bm25.jsonl` | `2f90097018c18d4d5aa825faf6c6d697f996b7ef8aa4132d5d613ca5522a7d44` |
| Paired score verification | `paired-summary.json` | `1085ca7d29f3568a9b10f3ea99574318b0c56d463820bff48c133501f39e6f11` |
| Paired evidence review | `paired-review.jsonl` | `8f22992de962aa9f0519970ccca74c933891e998486206593f8ed9a725575650` |

Raw Dense model responses and requests are in `runs/dense-real-development-001/`. The ignored directory `results/dense-real-development-001/` contains the official summary and failure inventory, paired records, per-question evidence review and audit. Across the 90 distinct records, Dense QA used 174,929 prompt and 10,038 completion tokens. The separate judge used 12,707 and 7,991, respectively. Across both stages, 180 unique local responses used 187,636 prompt tokens, 18,029 completion tokens and 2,997.691 seconds of summed client-call time. The counts include the 12 reused pilot pairs once. There were zero retries and no API fees.

The portable review archive is `results/dense-real-development-001-review.zip` (1,651,814 bytes). Its verified SHA256 is `84fbc534ddf06925c0cb084efee82439d359f3f0d8985640950d2a26c6e202e0`.
