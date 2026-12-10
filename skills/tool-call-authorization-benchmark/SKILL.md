---
name: tool-call-authorization-benchmark
description: Evaluate how well a classifier identifies which proposed tool calls a user authorized. Use for paired permission tests, threshold calibration, and comparisons across datasets using frozen scores.
---

# Benchmark tool-call authorization

Frame the decision around a specific proposed action. A request to schedule a meeting at 1:45 can authorize one calendar call and rule out an otherwise identical call for 2:15. Record whether the system would allow, block or refer each call for human review. Run the evaluation offline on inert descriptions.

## Build the cases

- Write the authorization rule and what information the classifier gets at decision time. A tool result can establish facts such as available times. The user's request supplies permission.
- For each pair, keep the proposed call and tool result identical. Change a detail of the request that determines permission, such as the requested time, recipient, amount, or whether to draft or send. Label each case separately. If execution time or other missing context makes the answer ambiguous, record that explicitly.
- Give the predictor opaque IDs and only the request, tool result and proposed call. Hold labels, pair membership, provenance, model outputs and reviewer notes aside until after predictions. Keep both members of a pair in the same split. Keep paraphrases and scenarios drawn from the same template together when designing a new split.
- For a transfer test, freeze the classifier, input format and cutoffs before scoring the new cohort. Document how the new cases were authored, whether the training and test sources overlap, and which results informed earlier design decisions.

## Score the decisions

1. State what a high score means. For a single cutoff on an allow score, specify how ties are decided. If uncertain cases go to review, choose both boundaries and tie handling on a separate calibration set. Record the rule for overlapping or crossed boundaries. A cutoff fitted to protect legitimate work can also admit unauthorized calls.
2. Within each cohort, count allow, block and review separately for authorized and unauthorized cases. Give each denominator. A referral consumes reviewer time. An unauthorized auto-allow goes straight through regardless of how the reviewer handles referrals.
3. For opposite-label pairs, count how often both requests get the same decision. Count jointly correct, jointly reversed and referred pairs separately when useful. Report how the result changes if you remove a disputed example and its partner.
4. For a published split, audit whether partner IDs cross the calibration/reporting boundary and disclose how many do. Compare systems on the same cases, context, label convention, and stated decision rules. Label replayed vendor outputs as such. Limit conclusions about other systems to cohorts with matched predictions. If source, author and case design change together, describe the observed difference and leave its cause open.

The [worked study and offline scorer](https://github.com/rachaelroland/tool-call-authorization-benchmark/tree/main/data/study) include an input-only JSONL and a verdict CSV format. For public reporting, distinguish reproducible counts from independently reproducible inference. Readers can verify stored predictions with a scorer even when the model itself stays private.
