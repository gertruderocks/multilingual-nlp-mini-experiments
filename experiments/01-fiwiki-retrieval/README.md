# Mini Experiment #1 · How Finnish word forms affect Wikipedia search

Say you’re looking for the Finnish Wikipedia article *Ruoka* (“food”) and type *ruuassa* (“in the food”). They’re two forms of the same Finnish word. A search engine that matches words exactly can miss the article if its text lacks the form you typed. The same problem matters when an AI assistant uses search to find sources for an answer.

I tested two versions of the same search method on Finnish Wikipedia articles. One matched the original word forms. The other converted words to their dictionary forms before matching. I knew which article I wanted each search to find, so I could compare where it ranked in both versions.

I chose 20 searches where the word I typed was a different grammatical form of the title and didn’t appear in the intended article. Exact-word matching missed all 20 targets by design. **Converting words to their dictionary forms brought 12 targets into the top 10, including 11 at rank one.** For the other eight searches, the system kept the original word because it couldn’t settle on a single dictionary form.

[Scoring code](retrieval/score_retrieval.py) · [Per-query results](retrieval/fiwiki-20261201-retrieval-results.json) · [Reproduce the run](REPRODUCE.md)

## Worked example in Finnish

The target was *Ruoka* (“food”). The illustrative sentence *Ruuassa on suolaa* means “There is salt in the food.” For this test, the search term was the single word `Ruuassa`. [Pinned article revision](https://fi.wikipedia.org/w/index.php?oldid=24389903)

| Finnish query | Condition | Rank with exact words | Rank with dictionary forms |
| --- | --- | ---: | ---: |
| `Ruoka` | Exact title | 1 | 1 |
| `Ruuassa` | Different word form, “in the food” | Target absent | 1 |
| `Reuehpa` | Made-up comparison word | Target absent | Target absent |

PyOmorfi, a tool for analyzing Finnish word forms, mapped `ruuassa` to `ruoka`. The normalized search matched 14 pages and ranked the target first. “Target absent” means the intended page received no positive score in that run.

## What I built

I designed and froze a set of 60 one-word searches (queries), assembled a corpus of 576 articles, and implemented both search configurations in Python. Both used BM25 to score and rank matching articles. I held the article collection and ranking settings fixed, recorded the intended article’s rank for each search, and investigated the misses.

| Evidence | Project file |
| --- | --- |
| Ranking and scoring | [Python scorer](retrieval/score_retrieval.py) |
| Frozen query set | [Frozen query data](fiwiki-20261201-independent-triplets.json) |
| Corpus and ranking settings | [Corpus manifest](retrieval/fiwiki-20261201-retrieval-corpus.json) |
| Per-query ranks and aggregate scores | [Saved results](retrieval/fiwiki-20261201-retrieval-results.json) |

## Why start with Finnish?

I chose Finnish because I’ve studied and used it for years, so I can inspect the examples myself. Finnish is a non-Indo-European language in the Finnic branch of the Uralic family. Estonian belongs to the same branch, which gives me a related language for testing how well the evaluation transfers. [The Oxford Guide to the Uralic Languages](https://doi.org/10.1093/oso/9780198767664.003.0014)

The feature that matters for search is how Finnish words change form. Finnish uses case endings to express relationships such as location, and the stem can change during inflection as well. For example, *ruoka* means “food,” and *ruuassa* means “in the food.” An exact-match index treats them as distinct tokens. [Finnish and Estonian noun morphology](https://doi.org/10.1017/S0332586517000142) · [Prior work on Finnish information retrieval](https://doi.org/10.1108/00220410510607480)

Language coverage varies across large language models (LLMs). Meta reports that Llama 3’s pretraining mix contained substantially more English than non-English tokens. Poro 34B is an example of a multilingual model trained on Finnish, English, and code. These choices give me a reason to evaluate the language I want a system to serve. [Llama 3 technical report](https://arxiv.org/abs/2407.21783) · [Poro 34B paper](https://aclanthology.org/2025.nodalida-1.40/)

## Design

I used the December 1, 2026 Finnish Wikipedia snapshot to build a fixed corpus of 576 article bodies. It contains 20 target articles, 59 linked competitors, and 497 background articles. The article associated with each title was the designated target. I selected three linked competitors per target and deduplicated the shared articles.

I tested three queries per target. The exact title appears in the target article’s body. The other two queries use forms absent from the body. One is a valid Finnish inflection in the singular inessive, the case used here to express “in.” The other is a made-up word that takes the same number of character edits to get from the title as the real inflection. It checks whether a similarly sized spelling change can also bring back the target. Finnish-FTB supplied independently attested forms, and a Voikko-based check screened the nonwords. I froze the queries before running either search configuration. [Finnish-FTB attestation source](https://github.com/UniversalDependencies/UD_Finnish-FTB/tree/0eb47468cf2a4eb37c6f7ff35ec28cc525e82746)

## How the ranking works

**BM25** is a scoring method for ranking search results. Given the search term and an index of the article text, it scores each matching article. Articles with higher scores rank higher. The score gives terms that are rarer across the collection more weight, gives diminishing credit for repeated matches, and adjusts for article length.

**Lemmatization** maps an inflected word to its dictionary form, called a **lemma**. A **morphological analyzer**, such as PyOmorfi, proposes possible analyses of a word form. Each analysis, called a **reading**, can include one or more lemmas and grammatical information such as case or number.

Both configurations split queries and article text into tokens, ignore letter case, and use the same BM25 settings (`k1=1.2`, `b=0.75`). The two configurations differ in which word forms they give the scorer.

- **Raw BM25** uses the original word forms in both the query and the article index.
- **Lemmatized BM25** applies PyOmorfi to the query and the article words before scoring. When all eligible readings agree on a single usable lemma, the system uses that form. Otherwise it keeps the original form.

The primary metric was mean reciprocal rank at 10 (MRR@10) for the valid inflections. Each target at rank *r* earns 1/*r* if it appears in the first ten results and zero otherwise. MRR@10 is the average of those scores.

## Results

| Query condition | Raw BM25 MRR@10 | Lemmatized BM25 MRR@10 | Targets in top 10, raw → lemmatized |
| --- | ---: | ---: | ---: |
| Exact title | 0.867 | 0.838 | 20 → 20 |
| Valid Finnish inflection | 0.000 | 0.567 | 0 → 12 |
| Matched nonword | 0.000 | 0.000 | 0 → 0 |

- **A miss.** For `Liikkeessä`, PyOmorfi returned competing lemmas, so the system kept `liikkeessä`. Both configurations matched three other pages and left the designated *Liike* disambiguation page unranked. [Pinned Liike revision](https://fi.wikipedia.org/w/index.php?oldid=22265925)
- **An exact-title trade-off.** The target for `Lehti` moved from first to third when lemmatization was enabled. Across exact-title queries, both systems still put all 20 targets in the top 10. [Per-query results](retrieval/fiwiki-20261201-retrieval-results.json)

## Interpretation

Exact-title queries still reached all 20 targets in the top 10, and their MRR@10 fell from 0.867 to 0.838. For the inflected queries, the result covers the combined effect of normalizing query and article text. A later comparison could vary those two steps independently.

The findings apply to 20 titles, one Finnish grammatical case, and one policy for choosing a lemma. Seven targets were disambiguation pages.

## Reproduce the scored run

Follow the [setup instructions](REPRODUCE.md) to install the pinned Python dependencies and obtain the exact December 1, 2026 Finnish Wikipedia dump and index. Then run this command from the experiment directory.

```sh
./reproduce.sh
```

The script rebuilds the background corpus from the frozen article list if needed, verifies the input fingerprints, scores all 60 queries, and compares the resulting JSON with the [saved result](retrieval/fiwiki-20261201-retrieval-results.json).

I verified a byte-for-byte replay from a fresh checkout on macOS with Apple silicon and Python 3.12.3. The replay used a fresh installation of the pinned dependencies and the verified dump files, and rebuilt all 497 background articles. [Verification details](REPRODUCE.md#3-replay-the-scored-run)

## Next experiments

1. **Compare Finnish analyzers.** Use the eight misses from this run as diagnostic examples. On a fresh set of independently attested word forms, measure where Voikko and Omorfi agree, where they return different or multiple readings, and where either returns no usable analysis.
2. **Examine tokenization and compare retrieval methods.** Reuse the frozen Finnish query–target pairs to see how selected tokenizers split the exact titles and their inflected forms. Then evaluate a multilingual dense retriever using the same article collection, targets, and rank metric as the BM25 runs. Report which queries change rank.
3. **Apply the evaluation to Estonian.** Reuse the evaluation code and reporting format. Build the test cases and controls from Estonian sources, then see which failure patterns recur.

## About this work

I’m interested in AI engineering roles involving search, multilingual NLP, and evaluation. [GitHub profile](https://github.com/gertruderocks)

**How can the search system recover more of the eight missed articles without introducing false matches?**
