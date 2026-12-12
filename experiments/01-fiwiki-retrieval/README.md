# Mini Experiment #1 · Exact-word and dictionary-form search in Finnish

A reader looking for the Finnish Wikipedia article *Ruoka* (“food”) might type *ruuassa* (“in the food”). An exact-word search misses the article because *ruuassa* is absent from its indexed text. *Ruuassa* is a grammatical form of *ruoka*, the form you would look up in a dictionary.

**Research question.** Does converting both search terms and article words to dictionary forms help find Finnish articles when the search and the article use different forms of the same word?

I built a small search system using 576 Finnish Wikipedia articles and chose 20 as targets. For each target, I searched for the exact title, a different grammatical form of the title, and a made-up word. That gave me 60 one-word searches per method. The 20 searches using a different grammatical form were the main test.

I chose forms that were absent from their targets’ indexed text, so exact-word matching missed all 20 targets by design. **Dictionary-form matching put the target among the first ten results in 12 of the 20 searches. It ranked the target first in 11 of them.**

![Exact-word search for ruuassa returned no pages. Dictionary-form search looked for ruoka, returned 14 pages, and ranked the intended article Ruoka first.](ruuassa-search-results.svg)

I chose to replace a word only when the analysis pointed to a single usable dictionary form. That let me test straightforward replacements without guessing which word the reader meant. In the other eight searches, this rule kept the original search term, and the intended articles stayed unranked.

[Series overview](../../README.md) · [Scoring code](retrieval/score_retrieval.py) · [20 Finnish word forms and ranks](QUERY-RESULTS.md) · [Reproduce the run](REPRODUCE.md)

## How the other searches behaved

PyOmorfi, the Finnish word-form analyzer, supplied `ruoka` for `ruuassa`. For *liikkeessä* (“in motion”), it suggested the noun `liike` (“movement”) and an adverb reading that kept `liikkeessä` as its dictionary form. My rule kept `liikkeessä` because the two readings gave different forms. Both searches returned three pages and left the designated *Liike* page unranked. [Ruoka article revision](https://fi.wikipedia.org/w/index.php?oldid=24389903) · [Saved ranks for Liikkeessä](retrieval/fiwiki-20261201-retrieval-results.json#L422-L445)

I also searched for the exact title, `Ruoka`, to check what happened when the search word already appeared in the article. Both versions ranked the article first.

I then tried a made-up word, `Reuehpa`, to see what happened with a spelling change of the same size. It takes four letter edits to get from `Ruoka` to `Reuehpa`, the same number it takes to get to `Ruuassa`. Neither version returned any matches for the made-up word.

## What I built

I assembled the article collection and designed a fixed set of 60 one-word searches. I saved the searches in a JSON file before running either version. PyOmorfi supplied possible dictionary forms. I wrote the rules for choosing which form to use and implemented the BM25 scorer in Python to rank the articles. I recorded where each intended article ranked and traced the misses to how the search handled ambiguous words.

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

The same issue matters for AI assistants that use search to find sources for an answer. Which Finnish words a search can match affects which articles it can give the assistant.

## Design

I built the collection from the December 1, 2026 Finnish Wikipedia snapshot. I started with the 20 targets and chose three pages linked from each target so related articles could compete for the same searches. One linked page was shared, leaving 59 distinct articles. For background, I reused a reproducible sample of 500 pages drawn in an order determined by hashing their page IDs. Of those, 497 yielded usable article text. I kept those 576 articles fixed so both versions of the search faced the same competition. [Corpus manifest](retrieval/fiwiki-20261201-retrieval-corpus.json) · [Background sampling record](fiwiki-20261201-expanded-screen.json)

The three searches for each article served different purposes.

- **Exact title.** The title appears in the target article’s indexed text. This checks whether the change affects searches that already have an exact match.
- **A different form of the title.** This is the main test. The form is absent from the indexed text. All 20 use the Finnish singular inessive, the grammatical case that expresses “in” in the opening example.
- **A made-up word.** This form is also absent from the indexed text. It takes the same number of character edits to get from the title as the real form. It checks whether a spelling change of similar size can bring back the target.

Finnish-FTB supplied independently attested forms, and a Voikko-based check screened the made-up words. Both versions use the same saved set of test searches. [Finnish-FTB attestation source](https://github.com/UniversalDependencies/UD_Finnish-FTB/tree/0eb47468cf2a4eb37c6f7ff35ec28cc525e82746)

## How the ranking works

**BM25** is a scoring method for ranking search results. Given the search term and an index of the article text, it scores each matching article. Articles with higher scores rank higher. The score gives terms that are rarer across the collection more weight, gives diminishing credit for repeated matches, and adjusts for article length. I used BM25 as a keyword-search baseline and kept its settings fixed across both versions so I could test the effect of changing how words match. [BM25 on the BEIR retrieval benchmark](https://arxiv.org/abs/2104.08663)

**Lemmatization** maps an inflected word to its dictionary form, called a **lemma**. I used PyOmorfi, a Python implementation of the open-source Omorfi analyzer for Finnish. Given a word like `ruuassa`, it returns possible grammatical analyses, called **readings**. Each reading can contain one or more lemmas and information such as grammatical case or number. My search code uses those readings to decide which word form to match. [PyOmorfi documentation](https://pypi.org/project/pyomorfi/)

**Stemming** is another way search systems group related word forms. A stemmer typically applies rules such as removing endings to produce a shared stem. Lemmatization aims for a dictionary entry, which is why the word I look for in the example is `ruoka`. [Stemming and lemmatization in the NLTK book](https://www.nltk.org/book/ch03.html#sec-normalizing-text)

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

- **Why eight targets were missed.** In four cases PyOmorfi returned competing dictionary forms. In the other four, it returned a reading that contained more than one lemma. My rule kept the original word in both situations. [Per-query results](retrieval/fiwiki-20261201-retrieval-results.json)
- **An exact-title trade-off.** One target moved up, three moved down, and 16 kept the same rank. For example, `Lehti` moved from first to third. All 20 stayed in the top 10. [Per-query results](retrieval/fiwiki-20261201-retrieval-results.json)

## Interpretation

The exact-title check shows why I would track both kinds of searches when changing how words are matched. A method can recover an article for a different word form and still push an exact-title result lower. This run changed the word forms in both the search and the article index. In experiment #2, I kept the article index fixed and changed only which forms the search used. [Experiment #2](../02-fiwiki-query-expansion/README.md)

The findings apply to 20 selected titles, one Finnish grammatical case, and one policy for choosing a lemma. Seven targets were disambiguation pages. The score tracks the rank of the page I assigned to each search. For example, *kädet sylissä* means “hands in her lap” in the source sentence, while the designated *Syli* page describes a traditional unit of length. Assessing relevance would require checking what the reader meant and judging the returned pages. A larger index would let me test whether the same articles still rank well when more pages compete. [Source sentence for sylissä](https://github.com/UniversalDependencies/UD_Finnish-FTB/blob/0eb47468cf2a4eb37c6f7ff35ec28cc525e82746/fi_ftb-ud-train.conllu#L77280-L77289) · [Syli article revision](https://fi.wikipedia.org/w/index.php?oldid=24329662)

## Reproduce the scored run

Follow the [setup instructions](REPRODUCE.md) to install the pinned Python dependencies and obtain the exact December 1, 2026 Finnish Wikipedia dump and index. Then run this command from the experiment directory.

```sh
./reproduce.sh
```

The script rebuilds the background corpus from the saved article list if needed, verifies the input fingerprints, scores all 60 queries, and compares the resulting JSON with the [saved result](retrieval/fiwiki-20261201-retrieval-results.json).

I verified a byte-for-byte replay from a fresh checkout on macOS with Apple silicon and Python 3.12.3. The replay used a fresh installation of the pinned dependencies and the verified dump files, and rebuilt all 497 background articles. [Verification details](REPRODUCE.md#3-replay-the-scored-run)

## Next experiments

- **#2 · Query expansion.** I revisited the eight missed searches using the same index. Adding `liike` alongside `liikkeessä`, for example, moved *Liike* from unranked to fifth. I also checked what else the expanded searches returned. [Experiment #2](../02-fiwiki-query-expansion/README.md) · [Saved rank for Liikkeessä](../02-fiwiki-query-expansion/results.json#L5157-L5165)
- **#3 · Finnish word analyzers.** I compared which dictionary forms my search code kept from Voikko and Omorfi on 60 new Finnish words. [Experiment #3](../03-finnish-analyzers/README.md)
- **#4 · Tokenization and retrieval.** I checked how two tokenizers split the title and search forms and compared an embedding-based search with the two original keyword runs on the same articles. [Experiment #4](../04-fiwiki-tokenization-dense/README.md)
- **#5 · Exact-word and dictionary-form search in Estonian.** I built test cases and controls from Estonian sources to see which search failures recurred. [Experiment #5](../05-etwiki-retrieval/README.md) · [All Estonian studies](../../README.md#estonian-studies)

## About this work

I’m interested in AI engineering roles involving search, multilingual NLP, and evaluation. [GitHub profile](https://github.com/gertruderocks)
