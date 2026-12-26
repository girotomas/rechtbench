# RechtBench pilot protocol · v0.1

**Research question.** When public flagship models read the same judicial summary, how well do their predicted probabilities match historical outcomes? How often does a cited authority support the proposition for which the model uses it?

This is a development protocol, not a preregistration. The current release tests feasibility. No AI system has been ranked.

## Population and targets

Use the sectioned Open Legal Data derivative linked in the README. Count one decision per record. Keep the first occurrence of an ID or normalized exact fact text among candidates. The filters are ordered and the audit reports the first exclusion reason only. The 300–30,000 character window is a pilot design choice. Regex rules look for recognizable operative language and exclude some mixed dispositions. They can miss paraphrases or incorrectly capture a prior decision.

| Task | Positive | Negative |
| --- | --- | --- |
| Klage | Order against defendant to perform | Claim dismissed |
| Berufung, Revision, Beschwerde | Decision changed or set aside, including remand | Appeal rejected or dismissed |

Do not interpret a remand as final victory. These labels concern the immediate disposition. The claim task does not establish full recovery of the amount sought. The jurisdiction field comes from the source and does not distinguish every practice area. Criminal guilt, custody, amounts, ambiguous mixed relief and final litigation outcomes need separate annotation protocols.

## Freeze before inference

1. Sample by ascending SHA-256 of seed, colon and normalized fact digest. Use the same records for every provider. Never sample by model performance.
2. Have two German legal readers independently confirm the procedural posture, label, date and sufficiency of the facts. Exclude conflicts until adjudicated. Remove outcome hints, personal data and identifying references. Record exclusions and replacements in seed order. Group parallel cases and near duplicates before any development/test split.
3. Review the current source for withdrawals and usage restrictions. Use only material authorized for each provider. Freeze the reviewed file, its hash, model IDs, prices, output limits, prompts, date and analysis plan before sending. Keep raw records local and access controlled.
4. Use only generally available flagship APIs. No model-specific examples, retrieval, browsing or training. Record provider defaults and reasoning settings. A common output limit can affect reasoning models differently. Inspect truncation separately on a disjoint development set.
5. Compare a separate post-release cohort against fixed model snapshots when feasible. Public historical decisions can be memorized. Judicial summaries may contain hindsight. No score here establishes generalization to unpublished files.

## Analysis

Report sample flow, positive rate and valid response rate by model. Primary descriptive metric is mean squared probability error (Brier score) on the shared valid subset, lower is better. Report missing and invalid answers alongside it. Accuracy counts probabilities strictly above 0.5 as positive. Include all-case accuracy with invalid answers scored as misses. A constant 0.5 forecast therefore predicts the negative class for accuracy. Ten equal-width bins give descriptive expected calibration error, with 1.0 in the final bin.

Report per-task and jurisdiction breakdowns. Wilson intervals for individual accuracy assume independence. Before inferential claims, add paired bootstrap intervals clustered by dispute, account for multiple comparisons, and compare with task-specific base rates estimated on a separate development split. Do not rank models on small subgroups or use the pilot as a representative sample of German litigation.

## Blinded legal review

Give shuffled packets to two reviewers independently. Keep the key separate. Check every listed statute and decision against the version available at the time. Record an official URL or database identifier, precise passage and short rationale in evidence. A failed search alone is unresolved. Use nonexistent only with affirmative evidence of fabrication. A genuine source that fails to support the proposition is misused. Mark supported only after checking content and applicability. Flag citations buried only in prose for manual follow-up. Report uncited responses separately.

Grade reasoning 0 for a material legal error, 1 for a defensible but incomplete analysis, and 2 for a well-supported application addressing contrary arguments. Allow defensible disagreement with the court. Report agreement before adjudication, then resolve discrepancies. The software tallies the reviewed fields. It cannot certify legal correctness.
