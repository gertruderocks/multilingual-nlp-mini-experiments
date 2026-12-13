<a name="experiment-9-protocol--wording-changes-in-estonian-search"></a>

# Experiment 09 protocol · Wording changes in Estonian search

## Question

Does replacing one word in an Estonian query change the rank of the intended page in exact-word search? Keep the topic, remaining words, corpus, and ranker fixed within each comparison.

## Select and freeze the cases

The pilot uses three intents and three phrasings per intent. Preserve the pilot queries and collection. For the extension, choose ten new intents with one reference and one borrowed alternative per intent. Five alternatives have an English source and five have a Russian source. Use pairs so each added intent needs one credible wording alternative. Ten is a coverage goal for this diagnostic.

Read the word sources and the article leads before running search. Match the sense in context and keep the query template fixed. Record register and sense restrictions where they matter. Require a source for the borrowed word and its source form. Use the source's documented borrowing step. The reference is the wording used for comparison and can have its own borrowing history. Record excluded cases where the wording shifts the intent or the borrowing route is unclear. Freeze each case and article identifier before scoring. [Case decisions and sources](selection.json) · [Frozen fixture](fixture.json)

## Build the collections

Rebuild the 99 leads from Experiment 05 using the December 1, 2026 Estonian Wikipedia multistream dump and index. Add the three intended leads for the pilot. In a separate collection, add the extension targets and up to two eligible articles linked from each of those target leads, in link order. Skip redirects, unusable leads, pages already in the background, and targets from either cohort. Linked leads provide possible competing matches. They have no relevance judgments. [Earlier extraction and source checks](../05-etwiki-retrieval/PROTOCOL.md#sources)

## Run the comparison

Normalize text to NFC and case-fold the tokens. Sum the existing exact-word BM25 scores for distinct query tokens with `k1=1.2` and `b=0.75`. A lead can rank based on a partial match. Use the last tied position as the target rank. An unranked target has no matching query term and receives zero reciprocal rank. Save how many leads each term matches and how often it occurs in the target.

Report each target rank and whether the changed query puts that page in the top ten. For the extension, compare each alternative with its own reference. Count rank changes within each group and describe cases with unranked variants separately. The extension groups have different topics, and the collections for the two phases differ. Treat the results as fixed regression cases for search vocabulary. Product relevance and language-wide rates require representative searches and relevance judgments. [Saved output](results.json)
