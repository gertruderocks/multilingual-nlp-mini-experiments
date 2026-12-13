# 06.1 protocol · Adding context to Estonian query expansion

Test how a second query word affects the results and what changes if search requires both word groups. Use the lemmatized BM25 index from 05, containing the same 99 pinned article openings. Use the analyzer, scoring parameters, expanded alternatives, and rank tie rule from 06. The scorer checks the input digests and verifies the terms, match counts, target ranks, and displayed ranks and scores for all 39 original single-word cases. [05 protocol](../../05-etwiki-retrieval/PROTOCOL.md) · [06 protocol](../PROTOCOL.md)

## Cases

Freeze the eight authored cases before running the comparison. Five test whether supplying a cue changes the results for four original topics. The two year queries share a target. One uses wording deliberately chosen from the target lead to demonstrate literal vocabulary alignment. The other supplies a plausible conceptual cue. The slush, snow, and farm queries check whether adding a topic word preserves successful targets from 06. Two full biographical names are known-answer controls for a search with two words. A final probe asks about a verbal reading of the same input as the slush query, with no assigned target.

The queries use keyword-style wording and the documented intended meaning. The cases act as diagnostics for this particular corpus. The same intended topic can appear in more than one row. [Frozen cases and glosses](queries.json)

## Conditions

- **Single-word expansion.** Replicate the 06 rule on the first word for cases with an ambiguous or inflected short query.
- **Two words, optional term groups.** Score the best-matching term per word and add the two scores. Include pages that match at least one group (Boolean OR).
- **Two words, required term groups.** Keep the two-word query and score calculation. Include only pages that match both groups (Boolean AND) anywhere in the indexed text.

An expanded group contains the normalized surface form and the analyzer’s candidate lemmas consisting only of letters. A group matches when any term in it occurs in the index. Score a matched group by its highest-scoring alternative. Use ascending page ID to order tied displayed results and report the last tied position for the target.

## Checks

Record the target’s rank, total matched pages, first ten results, and the terms that matched. Compare the change from the first condition to the second as query reformulation. Compare the two-word conditions as a change in matching policy. Inspect individual results, including personal-name queries and cases where several senses share a lemma. Report the result offered for the alternate intent as a coverage probe without a designated target.

For an exploratory relevance review, take the union of the first ten pages across tested conditions, merge pools when the intended task is the same, and present each lead and intent in page-ID order with ranks, scores and conditions hidden. Judge useful coverage of the topic as relevant, incidental mentions or different senses as irrelevant, and insufficient title and lead evidence as unclear. Scope claims to the judged article openings.

The two-word results test which supplied vocabulary matches the indexed text. A small diagnostic with authored queries and an article-lead index leaves performance on representative Estonian searches to a separate evaluation.
