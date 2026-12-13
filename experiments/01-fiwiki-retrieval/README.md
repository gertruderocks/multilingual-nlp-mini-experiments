<a name="mini-experiment-1--exact-word-and-dictionary-form-search-in-finnish"></a>

# Mini-experiment 01 · Exact-word and dictionary-form search in Finnish

A search for *ruuassa* (“in the food”) missed the Finnish Wikipedia article *Ruoka* (“food”). When I indexed and searched dictionary forms, the same query found *Ruoka* in first place. The change also moved *Lehti* (“leaf” or “publication”) from first to third for a reader who typed the article’s exact title. [Saved results](retrieval/fiwiki-20261201-retrieval-results.json)

I tested whether dictionary-form matching could recover intended articles and preserve the ranks of searches that already worked. I held the 576 articles and the ranking settings fixed and changed which word forms search used in the index and the query. Each of the 20 target pages had three one-word queries. I used its exact title, an attested inflected form, and a made-up control. I selected inflected forms absent from their target articles’ indexed text, so the exact-word baseline missed those targets by design.

**Dictionary-form matching put 12 of the 20 inflected queries’ targets in the top ten and 11 in first place.** All 20 exact-title targets stayed in the top ten, and three moved down within that list. A release check that records only top-ten hits would miss the changes to these already working searches. [All 20 inflected searches](QUERY-RESULTS.md)

![Exact-word search for ruuassa returned no pages. Dictionary-form search looked for ruoka, returned 14 pages, and ranked the intended article Ruoka first.](ruuassa-search-results.svg)

[Scoring code](retrieval/score_retrieval.py) · [Reproduce the run](REPRODUCE.md) · [Series overview](../../README.md)

## How the other searches behaved

PyOmorfi, the Finnish word-form analyzer, supplied `ruoka` for `ruuassa`. For *liikkeessä* (“in motion”), it suggested the noun `liike` (“movement”) and an adverb reading that kept `liikkeessä` as its dictionary form. My rule kept `liikkeessä` because the two readings gave different forms. Both searches returned three pages and left the designated *Liike* page unranked. [Ruoka article revision](https://fi.wikipedia.org/w/index.php?oldid=24389903) · [Saved ranks for Liikkeessä](retrieval/fiwiki-20261201-retrieval-results.json#L422-L445)

I also searched for the exact title, `Ruoka`, to check what happened when the search word already appeared in the article. Both versions ranked the article first.

I then tried a made-up word, `Reuehpa`, to see what happened with a spelling change of the same size. It takes four letter edits to get from `Ruoka` to `Reuehpa`, the same number it takes to get to `Ruuassa`. Neither version returned any matches for the made-up word.

## What I built

I assembled the article collection, froze 60 one-word searches before either run, and implemented the ranking and normalization rules in Python. The output records the term used for each query, the intended page’s rank, and the analyzer decision. A reviewer can inspect the recorded inputs for a rank change and rerun it on the same article revisions.

| Evidence | Project file |
| --- | --- |
| Ranking and scoring | [Python scorer](retrieval/score_retrieval.py) |
| Test searches | [Fixed set of test searches](fiwiki-20261201-independent-triplets.json) |
| Corpus and ranking settings | [Corpus manifest](retrieval/fiwiki-20261201-retrieval-corpus.json) |
| Per-query ranks and aggregate scores | [Saved results](retrieval/fiwiki-20261201-retrieval-results.json) |

The repository contains the code, article list, test searches, and saved results. The article text comes from a snapshot of Finnish Wikipedia published by Wikimedia. [Download and replay instructions](REPRODUCE.md)

```mermaid
flowchart TD
    dump["Finnish Wikipedia snapshot and file index"] --> articles["Extract 576 article bodies"]
    articles --> inputs["Use the same inputs in both runs"]
    queries["60 saved one-word searches"] --> inputs
    inputs --> exact["Index and search original word forms"]
    inputs --> lemma["Index and search dictionary forms"]
    exact --> rawRank["Rank articles with BM25"]
    lemma --> lemmaRank["Rank articles with BM25"]
    rawRank --> results["Compare target ranks and scores"]
    lemmaRank --> results
```

## Why start with Finnish?

I chose Finnish because I’ve studied and used it for years, so I can inspect the examples myself. Finnish and Estonian are both Finnic languages in the Uralic family. That makes Estonian a related language for testing how well the evaluation transfers. [The Oxford Guide to the Uralic Languages](https://academic.oup.com/book/43672/chapter-abstract/366303229)

The feature that matters for search is how Finnish words change form. Finnish uses case endings to express relationships such as location. The change from *ruoka* to *ruuassa* includes both the ending *-ssa* (“in”) and a change in the stem. An exact-match index treats the two words as distinct tokens. [Finnish and Estonian noun morphology](https://doi.org/10.1017/S0332586517000142) · [Prior work on Finnish information retrieval](https://trepo.tuni.fi/bitstream/handle/10024/65988/to_stem_or_lemmatize_2005.pdf)

When search supplies the sources for an assistant, a missed keyword match can remove an article from the material the assistant sees. This test isolates that retrieval step using a fixed collection and known targets.

## Design

I built the collection from the December 1, 2026 Finnish Wikipedia snapshot. I started with the 20 targets and chose three pages linked from each target so related articles could compete for the same searches. One linked page was shared, leaving 59 distinct articles. For background, I reused a reproducible sample of 500 pages drawn in an order determined by hashing their page IDs. Of those, 497 yielded usable article text. I kept those 576 articles fixed so both versions of the search faced the same competition. [Corpus manifest](retrieval/fiwiki-20261201-retrieval-corpus.json) · [Background sampling record](fiwiki-20261201-expanded-screen.json)

The three searches for each article served different purposes.

- **Exact title.** The title appears in the target article’s indexed text. This checks whether the change affects searches that already have an exact match.
- **A different form of the title.** All 20 use the Finnish singular inessive, the grammatical case that expresses “in” in the opening example. I selected them because their exact spellings were absent from the corresponding indexed articles.
- **A made-up word.** I checked that it was absent from the target’s indexed text. Its distance from the title in character edits matches the inflected query’s distance. This checks for accidental matches to an unsupported word form on the same fixture.

Finnish-FTB supplied independently attested forms, and a Voikko-based check screened the made-up words. Both versions use the same saved set of test searches. [Finnish-FTB attestation source](https://github.com/UniversalDependencies/UD_Finnish-FTB/tree/0eb47468cf2a4eb37c6f7ff35ec28cc525e82746)

## How the ranking works

**BM25** is a keyword-scoring method. It gives rarer terms more weight, gives diminishing credit for repeated matches, and adjusts for article length. I kept its settings fixed across both versions so I could test the effect of changing how words match. [BM25 on the BEIR retrieval benchmark](https://arxiv.org/abs/2104.08663)

**Lemmatization** maps an inflected word to its dictionary form, called a **lemma**. I used PyOmorfi, a Python implementation of the open-source Omorfi analyzer for Finnish. Given a word like `ruuassa`, it returns possible grammatical analyses, called **readings**. Each reading can contain one or more lemmas and information such as grammatical case or number. My search code uses those readings to decide which word form to match. [PyOmorfi documentation](https://pypi.org/project/pyomorfi/)

Both configurations split queries and article text into tokens and match terms without regard to capitalization. They use the same BM25 settings (`k1=1.2`, `b=0.75`). The two configurations differ in which word forms they give the scorer.

- **Raw BM25** uses the original word forms in both the query and the article index.
- **Lemmatized BM25** applies PyOmorfi to the query and the article words before scoring. When all eligible readings agree on a single usable lemma, the system uses that form. Otherwise it keeps the original form.

## How I measured results

**Mean reciprocal rank at 10 (MRR@10)** gives more credit when the intended article ranks higher. A target ranked first earns 1, a target ranked third earns 1/3, and any target that misses the top ten earns zero. I used the last position in any tie and averaged the scores across queries. MRR@10 for the 20 inflected searches was my primary measure.

## Results

| Query condition | Raw BM25 MRR@10 | Lemmatized BM25 MRR@10 | Targets in top 10, raw → lemmatized |
| --- | ---: | ---: | ---: |
| Exact title | 0.867 | 0.838 | 20 → 20 |
| Valid Finnish inflection | 0.000 | 0.567 | 0 → 12 |
| Made-up word | 0.000 | 0.000 | 0 → 0 |

[See all 20 inflected searches and their target ranks](QUERY-RESULTS.md).

- **Missing the assigned page and returning no results.** Exact-word search missed all 20 assigned pages for inflected queries. Eight searches returned zero results. Twelve returned other articles. Dictionary-form search kept eight targets unranked because the analyzer returned competing dictionary forms or a reading with more than one lemma. The rule kept the typed word in those cases. [Per-query results](retrieval/fiwiki-20261201-retrieval-results.json)
- **Why an exact-title rank can change.** The *Lehti* query still used the token `lehti`, and that token still occurred once in its assigned article. It matched 28 articles after the collection was reindexed with dictionary forms, up from nine in the exact-word index. The page went from first to third. All three exact-title rank drops occurred on pages that list multiple meanings. Another title moved up to first, so both runs still had 15 first-place exact-title targets. [Saved *Lehti* ranks and matching counts](retrieval/fiwiki-20261201-retrieval-results.json#L1888-L1915) · [Exact-title totals](retrieval/fiwiki-20261201-retrieval-results.json#L52-L75)

## Use the findings in a release review

For a Finnish help center, I’d check whether normalizing a query and rebuilding the index recovers an intended page when customers use an inflected product or feature name. I’d also check the first result for exact-name queries that already find the right page. The *Lehti* result shows why those checks belong together. A successful recovery and a rank drop can occur under the same rule. Experiment 02 uses a fixed dictionary-form index to test a query-only change for ambiguous words. [Experiment 02](../02-fiwiki-query-expansion/README.md)

The measures describe the assigned pages for 20 selected titles and one grammatical case. Seven targets were disambiguation pages. An assigned page can represent a different meaning from the one in the source text. In *kädet sylissä*, the word means “in her lap.” The designated *Syli* page describes a traditional unit of length. Before making a release decision, I would test a broader set of Finnish queries with the intended meaning recorded and judge the results users see. [Treebank annotation for *sylissä*](fiwiki-20261201-independent-triplets.json#L523-L538) · [Syli article revision](https://fi.wikipedia.org/w/index.php?oldid=24329662)

## Reproduce the scored run

Follow the [setup instructions](REPRODUCE.md) to install the pinned Python dependencies and obtain the exact December 1, 2026 Finnish Wikipedia dump and index. Then run this command from the experiment directory.

```sh
./reproduce.sh
```

The script rebuilds the background corpus from the saved article list if needed, verifies the input fingerprints, scores all 60 queries, and compares the resulting JSON with the [saved result](retrieval/fiwiki-20261201-retrieval-results.json).

I verified a byte-for-byte replay from a fresh checkout on macOS with Apple silicon and Python 3.12.3. The replay used a fresh installation of the pinned dependencies and the verified dump files, and rebuilt all 497 background articles. [Verification details](REPRODUCE.md#3-replay-the-scored-run)

## Next experiments

- **02 · Query expansion.** I revisited the eight missed searches using the same index. Adding `liike` alongside `liikkeessä`, for example, moved *Liike* from unranked to fifth. I also checked what else the expanded searches returned. [Experiment 02](../02-fiwiki-query-expansion/README.md) · [Saved rank for Liikkeessä](../02-fiwiki-query-expansion/results.json#L5157-L5165)
- **03 · Finnish word analyzers.** I compared which dictionary forms my search code kept from Voikko and Omorfi on 60 new Finnish words. [Experiment 03](../03-finnish-analyzers/README.md)
- **04 · Tokenization and retrieval.** I checked how two tokenizers split the title and search forms and compared an embedding-based search with the two original keyword runs on the same articles. [Experiment 04](../04-fiwiki-tokenization-dense/README.md)
- **05 · Exact-word and dictionary-form search in Estonian.** I built test cases and controls from Estonian sources to see which search failures recurred. [Experiment 05](../05-etwiki-retrieval/README.md) · [All Estonian studies](../../README.md#estonian-studies)

## About this work

I’m interested in AI engineering roles involving search, multilingual NLP, and evaluation. [GitHub profile](https://github.com/gertruderocks)
