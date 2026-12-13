<a name="finnish-help-search-comparison-protocol"></a>

# Study 04.1 protocol · Finnish help search

This follow-up compares two search configurations on the same Finnish LibreOffice Calc help collection. The question is whether the added cost of dense retrieval buys more actionable help in the first five results after keyword search already expands Finnish word forms. The earlier Wikipedia test measured the rank of assigned articles. Here the assessment criterion is what a reader can do with a returned page.

## Inputs

- Use a fixed collection of Finnish-majority Calc how-to pages from the versioned LibreOffice Help guide. Record the selected URLs, extraction method, and hashes before the measured run. Exclude pages with extensive English fallback. Retain and flag the Finnish-majority pages that contain substantive English passages.
- Use 24 authored Finnish searches, six per group. The groups cover exact feature names, rephrased tasks, tasks with plausible competing meanings, and tasks expected to lack an actionable page within the collection. Each search records an English gloss and a description of what would satisfy the user. Freeze queries, intents, case groups, and source hints before retrieving results. The hints help include plausible answer pages in the judgment pool.
- Give both systems the same extracted titles and article text. Return distinct articles. A rephrased task can involve changes to Finnish word forms or vocabulary. The comparison measures the complete search configurations on these tasks.

## Search configurations

- **Expanded BM25** builds an index of the Calc articles with the lemmatization rule from 01 and uses the query expansion rule from 02. Each distinct query token contributes the best score among its surface form and eligible candidate lemmas. Sum those per-token scores and return pages with positive scores.
- **Dense retrieval with multilingual E5-small** uses the pinned checkpoint and CPU passage encoding from 04. Rank each article by the highest cosine similarity between the query embedding and an embedding of one of its passages. The dense ranker scores the collection even when the query lacks an actionable match. Both systems use a stable article ID to break ties.

## Relevance review

For each task, take the union of both top-five lists and the available source hints. Shuffle the candidates and give the reviewer the request, intent, and extracted pages, with rank, score, system, and source hints hidden. Use reviewers separate from query authoring. The judgments are AI-assisted. A second pass independently reviews a subset. Resolve substantive disagreements against the published criteria and record the evidence for the final label.

| Grade | Criterion |
| --- | --- |
| 2 | The article gives a procedure, command, or sufficiently specific facts to complete the stated task. |
| 1 | The article contains information that helps with the task, but a requirement or step is missing. |
| 0 | The article fails to help with the stated task or applies to a different operation. Keyword overlap alone is insufficient. |

Check the six expected unsupported tasks against the fixed collection, including potentially related pages outside the top-five union. Record any exception and the evidence. An out-of-scope task is unsupported only for this collection. Include a task in the answerable summary only if its group was designated answerable and its pool contains at least one grade-2 article. Report any authored answerable task that fails that check separately, by ID.

## Metrics and operating cost

Use paired nDCG@5 as the primary relevance measure on answerable tasks. Use gains of 0, 1, and 3 and normalize against the best possible ordering of the judged pages for that query. Report actionable first results and actionable results anywhere in the first five. Show pairwise gains, ties and losses, the original group denominators, and at least one example in each direction if rankings differ in both directions. The pool supports a comparison of observed top results and does not provide a corpus-wide recall estimate.

For unsupported tasks, report when the system returns any page, the grade of its first page, and whether it returns a misleading first page graded 0. Use the native output behavior without fitting a rejection threshold to these cases.

Time warmed, in-process search with a prebuilt index on the same CPU. Include query processing, scoring, and selecting the first five. Run both systems on every task across repeated interleaved passes. Clear token caches ahead of each timed call. A sensitivity check added after the first measured run retains those caches to show repeat-query behavior on this fixture. Record index construction and estimated index payloads separately from model assets. Use the timing fixture to describe relative local cost. A deployment decision also depends on representative traffic, independent human judgments, production infrastructure, and product-specific budgets.
