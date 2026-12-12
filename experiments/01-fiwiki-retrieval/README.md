# Mini Experiment #1 · How Finnish word forms affect Wikipedia search

I built a Python evaluation on 576 Finnish Wikipedia articles to test what happens when a query uses an inflected form of the article’s title. I held the article collection and BM25 ranking settings fixed and changed how the system handled word forms in queries and article text.

**Converting words to their dictionary forms put 12 of 20 targets in the top 10 for inflected queries. Eleven ranked first.** The exact-match baseline’s zero follows from the test design. The chosen target articles lack the tested inflected forms in their bodies. After lemmatization, the eight remaining misses occurred when the analyzer’s readings did not resolve to one usable dictionary form, so the system kept the query word as written.

## What I built

I designed and froze the 60-query test set, assembled the article corpus, implemented the two ranking configurations and scoring workflow in Python, and traced the misses to decisions made during word-form analysis.

| Evidence | Project file |
| --- | --- |
| Ranking and scoring | [Python scorer](retrieval/score_retrieval.py) |
| Frozen query set | [Frozen query data](fiwiki-20261201-independent-triplets.json) |
| Corpus and ranking settings | [Corpus manifest](retrieval/fiwiki-20261201-retrieval-corpus.json) |
| Per-query ranks and aggregate scores | [Saved results](retrieval/fiwiki-20261201-retrieval-results.json) |

## Worked example in Finnish

The target was *Ruoka* (“food”). The illustrative sentence *Ruuassa on suolaa* means “There is salt in the food.” The actual query was the single word `Ruuassa`. [Pinned article revision](https://fi.wikipedia.org/w/index.php?oldid=24389903)

| Finnish query | Condition | Raw BM25 target rank | Lemmatized BM25 target rank |
| --- | --- | ---: | ---: |
| `Ruoka` | Exact title | 1 | 1 |
| `Ruuassa` | Valid inflection, “in the food” | Unranked | 1 |
| `Reuehpa` | Generated edit-matched nonword | Unranked | Unranked |

PyOmorfi mapped `ruuassa` to `ruoka`. The normalized search matched 14 pages and ranked the target first. An unranked target received no positive score in this run.

## Why start with Finnish?

I chose Finnish because I’ve studied and used it for years, so I can inspect the examples myself. Finnish is a non-Indo-European language in the Finnic branch of the Uralic family. Estonian belongs to the same branch, which gives me a related language for testing how well the evaluation transfers. [The Oxford Guide to the Uralic Languages](https://doi.org/10.1093/oso/9780198767664.003.0014)

The feature that matters for search is how Finnish words change form. Finnish uses case endings to express relationships such as location, and the stem can change during inflection as well. For example, *ruoka* means “food,” and *ruuassa* means “in the food.” An exact-match index treats them as distinct tokens. [Finnish and Estonian noun morphology](https://doi.org/10.1017/S0332586517000142) · [Prior work on Finnish information retrieval](https://doi.org/10.1108/00220410510607480)

## Design

I used the December 1, 2026 Finnish Wikipedia snapshot to build a fixed corpus of 576 article bodies. It contains 20 target articles, 59 linked competitors, and 497 background articles. The article associated with each title was the designated target. I selected three linked competitors per target and deduplicated the shared articles.

I tested three queries per target. The exact title appears in the target article’s body. A valid Finnish singular inessive form and a generated nonword matched by edit distance are both absent from that body. Finnish-FTB supplied independently attested forms, and a Voikko-based check screened the nonwords. I froze the queries before running either search configuration. [Finnish-FTB attestation source](https://github.com/UniversalDependencies/UD_Finnish-FTB/tree/0eb47468cf2a4eb37c6f7ff35ec28cc525e82746)

## How the ranking works

BM25 is a keyword-ranking method. It gives rarer query terms more weight, gives diminishing credit for repeated matches, and adjusts for document length.

**Lemmatization** maps an inflected word to its dictionary form, called a **lemma**. A **morphological analyzer**, such as PyOmorfi, proposes possible analyses of a word form. Each analysis, called a **reading**, can include one or more lemmas and grammatical information such as case or number.

Both configurations split queries and article text into tokens, ignore letter case, and use the same BM25 settings (`k1=1.2`, `b=0.75`). The difference is how they handle word forms.

- **Raw BM25** scores exact token matches using the original word forms.
- **Lemmatized BM25** uses PyOmorfi before scoring. The system substitutes a lemma when all eligible readings agree on the same single usable lemma. Otherwise it scores the original token.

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

## Next experiments

1. **Compare Finnish analyzers.** Use the eight misses from this run as diagnostic examples. On a fresh set of independently attested word forms, measure where Voikko and Omorfi agree, where they return different or multiple readings, and where either returns no usable analysis.
2. **Examine tokenization and compare retrieval methods.** Reuse the frozen Finnish query–target pairs to see how selected tokenizers split the exact titles and their inflected forms. Then evaluate a multilingual dense retriever using the same article collection, targets, and rank metric as the BM25 runs. Report which queries change rank.
3. **Apply the evaluation to Estonian.** Reuse the evaluation code and reporting format. Build the test cases and controls from Estonian sources, then see which failure patterns recur.

Language coverage varies across large language models (LLMs). Meta reports that Llama 3’s pretraining mix contained substantially more English than non-English tokens. Poro 34B is an example of a multilingual model trained on Finnish, English, and code. These choices give me a reason to evaluate the language I want a system to serve. [Llama 3 technical report](https://arxiv.org/abs/2407.21783) · [Poro 34B paper](https://aclanthology.org/2025.nodalida-1.40/)

## About this work

I’m interested in AI engineering roles involving search, multilingual NLP, and evaluation. I’d be glad to discuss the test design, what the misses reveal, and how I’d evaluate the next change. [GitHub profile](https://github.com/gertruderocks)
