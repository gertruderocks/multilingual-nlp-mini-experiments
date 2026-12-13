<a name="mini-experiment-6-protocol--query-expansion-for-ambiguous-estonian-searches"></a>

# Mini-experiment 06 protocol · Query expansion for ambiguous Estonian searches

Can lexical query expansion recover the intended article when an Estonian surface form has several candidate lemmas (dictionary headwords)? Measure the change in target rank and judge the relevance of the pages that enter and leave the first ten results. This follows the Estonian pilot and the Finnish query expansion study. [Estonian pilot](../05-etwiki-retrieval/README.md) · [Finnish comparison](../02-fiwiki-query-expansion/PROTOCOL.md)

## Keep the article index fixed

Reuse all 99 article leads, their exact revisions, and the lemmatized BM25 index from 05. Use the same Vabamorf settings through EstNLTK 1.7.5. Check the input hashes and replay the baseline for all 36 queries in 05 before comparing them to expansion. [Frozen 05 inputs](../05-etwiki-retrieval/fixture.json) · [Vabamorf settings](../05-etwiki-retrieval/PROTOCOL.md#compare-and-report)

- **Baseline.** Use the lemma if the analyzer’s readings yield one distinct lemma consisting only of letters. Otherwise keep the NFC-normalized, case-folded surface form.
- **Expansion.** Keep the normalized surface form and add every distinct alphabetic lemma Vabamorf returns. Score each term with BM25 and give a page its highest score across those alternatives.
- **Ranks.** Use the last tied rank for target metrics. For displayed results, order ties by ascending page ID. Return only pages with positive scores. Record search terms, target position, first ten results, and which pages enter or leave.

## Find and freeze the searches

1. Report *lörtsis* as a diagnostic. It was the only inflected search whose target was unranked in 05, and its failure motivated this experiment. Keep its result separate from fresh queries.
2. Screen the same pinned Estonian-EDT test split for singular, non-nominative common nouns. Require a single alphabetic query and title, an annotated lemma that matches the page title, the title word in the lead, and the query word absent from that lead. Exclude 05 target pages and all 05 query forms. Require Vabamorf to return at least two distinct alphabetic lemmas, including the annotated one. At this stage use the analyzer readings, source annotation, and lead tokens without calculating retrieval scores.
3. Review each candidate sentence and target lead for the intended sense. Record the source token and decision. Order accepted pairs by SHA-256 of `etwiki-exp06:<page ID>:<folded query>` and take the first eligible pair per distinct page and query word. Freeze these pairs before scoring. [Source and license](https://universaldependencies.org/treebanks/et_edt/index.html) · [Selection code](select_queries.py) · [Sense decisions](sense-reviews.json)
4. Retain the other 05 inflected searches, exact titles, and edit-matched strings as comparison groups. Report target hits in the first ten and mean reciprocal rank at ten within each group.

## Review the first ten results

For each diagnostic and fresh query, pool the pages in both top-ten lists. Sort by page ID for review and use one label per query and page. Judge against the meaning in the annotated source sentence. Mark a page **relevant** if it is the assigned article or substantially covers the intended topic, **irrelevant** if it covers a different sense or only mentions the topic in passing, and **unclear** if the title and lead provide insufficient evidence. Record a short rationale and identify the reviewer. Count changes to relevance and filled slots within each group. These labels describe the judged leads and are separate from the mechanically scored target ranks.
