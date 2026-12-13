# Query expansion protocol

Test whether lexical query expansion with the normalized surface form and candidate lemmas (dictionary headwords) recovers intended Finnish Wikipedia articles. Check what happens to relevance in the first ten results.

## Comparison

Use the same 576 article revisions, prose extraction, lemmatized index, PyOmorfi 1.0.1, and BM25 settings (`k1=1.2`, `b=0.75`) as experiment 01. Verify the saved input hashes and replay every original baseline query.

- **Baseline.** Run the experiment 01 query rule. Use a single usable lemma when the eligible readings agree. Otherwise use the NFC-normalized, case-folded surface form.
- **Expansion.** Keep the normalized surface form and add each distinct alphabetic lemma from an eligible reading that returns exactly one lemma. Use the existing filtering for unrecognized readings, derivations, and stylistic variants. A reading with several lemmas supplies no standalone expansion term. It can coexist with a separate reading that supplies one.
- **Ranking.** Score every alternative with the same BM25 scorer on the same index. Give a page the maximum of its alternative scores so matching several forms grants no extra credit. Record the worst position in ties for target metrics. Break ties by ascending page ID when displaying the first ten results.

## Queries and outcomes

1. **Eight original misses.** Include all eight valid inflected queries whose target was unranked in experiment 01. These are diagnostic cases selected after the original results.
2. **Fresh ambiguous queries.** Use titles from the same index outside the original 20 targets. Require an alphabetic title with a nominative singular noun attestation in the pinned Finnish-FTB reference and a matching token in its own body. Require an independently attested non-nominative singular form of the noun that differs from the title, occurs in none of the earlier queries, is absent as an exact token from its target's body, and triggers an ambiguous or multi-lemma analysis. Select up to 12 distinct targets and query words in a fixed SHA-256 order. Freeze this set before comparing ranks. Neither expansion outputs nor target ranks enter selection.
3. **Original comparison queries.** Replay the other 12 inflections and both sets of 20 comparison queries. Report any target rank changes separately from the two ambiguity groups.

For each query, log both term sets, target ranks, positive-score match counts, top-ten lists, and pages entering or leaving those lists. Report the number of top-ten hits and MRR@10 by group. An unranked page has a zero score. A page ranked beyond ten contributes zero to MRR@10.

## Relevance review

Review the union of the two top-ten lists for each original miss and fresh query. Use the intended article to establish the topic. For a disambiguation target, accept pages about a sense listed by the target revision. Label a result **relevant** when it is the intended page or substantially covers the intended topic or listed sense. Label incidental mentions and unrelated meanings **irrelevant**. Mark evidence that cannot support a judgment **unclear** and retain the distinction in reporting.

Use article titles and snapshot prose to make judgments. Inspect the full snapshot text when the title or extracted lead is insufficient. Record one label per query and page, using the same label in both lists. Report the number of relevant, irrelevant, and unclear pages entering and leaving the top ten. Also report the number of occupied slots and relevant documents across the top ten per query, so broader coverage and added noise can both show up. This is a descriptive comparison on a small, fixed index.
