# Experiment 10 protocol · Evaluate one Estonian search alias

## Question

Can a one-way query-time alias from *vebinar* to *veebiseminar* recover intended pages while preserving useful results in a mock Estonian training portal? Compare baseline surface-form BM25 and the candidate alias on the same documents, queries, tokenizer, and scoring settings.

## Freeze two evaluations

- **Known miss.** Reuse 09’s 125-lead extension index and its single-word *vebinar* query. The intended page is *Veebiseminar*. Replaying a known miss tests whether the wiring can produce the expected match. [Frozen comparison in 09](../09-etwiki-wording/README.md#extension-results)
- **Mock portal.** Use 13 authored Estonian help pages. Freeze the primary intended page and all other acceptable pages per query intent before scoring. Pair the adapted and standard spellings for registration, viewing a recording, and troubleshooting presenter audio. Include plausible pages for a related but different task. Check the glossary and the named `Vebinar 2024` archive because both queries trigger the alias and their intent calls for a literal match. Check an inflected `vebinaril` query and an unrelated certificate query to verify the rule’s scope. [Frozen documents, queries, and relevance labels](fixture.json)

The labels describe the stated task and audience. The same author wrote the mock pages and assigned the labels. The mock searches exercise release risks with explicit expected results.

## Candidate rule

Index the mock page title and body together. Use the same surface-form BM25 and NFC normalization with case folding as in 09. Trigger the alias only on the complete normalized query token `vebinar` when `veebiseminar` is absent from the query. Keep the literal spelling eligible. Use the larger of the two per-document term scores for the spelling pair to give one contribution for that query slot. Sum the remaining term scores as usual. Order equal scores by ascending page ID.

## Check the candidate

1. Report the intended page’s rank, the first three positive results, and which terms matched.
2. Compare the two top-three lists and name added off-intent pages and displaced relevant pages. An off-intent page is any page outside the frozen acceptable set for the query.
3. The candidate should put each adapted task target in the first three and keep each previously successful target in the first three. Canonical and out-of-scope queries should have identical results. The glossary and named archive should have zero newly added off-intent results in their first three.

Require all four kinds of queries in the fixture. Verify that the alias fires for each adapted task and literal control before reporting the checks.

The gate describes this fixture. A release decision for a real portal would use representative queries and new judgments.
