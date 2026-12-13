# Reproduce the Finnish Wikipedia retrieval experiment

The scored run uses a fixed 60-query fixture and 576 article bodies extracted from the **December 1, 2026** Finnish Wikipedia snapshot. It compares BM25 on normalized surface forms with BM25 on terms lemmatized when the analyzer readings agree. The replay checks against the [saved per-query results](retrieval/fiwiki-20261201-retrieval-results.json).

## 1. Set up the environment

Run these commands from `experiments/01-fiwiki-retrieval`. The reference environment is Python 3.12 on macOS with Apple silicon.

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install --only-binary=:all: -r requirements.txt
```

The pinned versions are in [requirements.txt](requirements.txt). Installation requires a network connection unless the matching wheels are already available.

## 2. Obtain the pinned snapshot

Place these two files in `downloads/fiwiki/20261201/` inside the experiment directory. If you already have them, use the existing files and verify their checksums.

| File | SHA-1 |
| --- | --- |
| [Finnish Wikipedia XML multistream dump](https://dumps.wikimedia.org/fiwiki/20261201/fiwiki-20261201-pages-articles-multistream.xml.bz2) | `058723b790a0911ad14fa9a0b4c04291d2b5a47a` |
| [Multistream index](https://dumps.wikimedia.org/fiwiki/20261201/fiwiki-20261201-pages-articles-multistream-index.txt.bz2) | `ea7c11a6d03b3bc74932ab034eb365ea2c457195` |

```sh
(
  cd downloads/fiwiki/20261201 &&
  shasum -a 1 -c <<'CHECKSUMS'
058723b790a0911ad14fa9a0b4c04291d2b5a47a  fiwiki-20261201-pages-articles-multistream.xml.bz2
ea7c11a6d03b3bc74932ab034eb365ea2c457195  fiwiki-20261201-pages-articles-multistream-index.txt.bz2
CHECKSUMS
)
```

These files total about 1 GB. The multistream index gives the byte positions of compressed groups of pages in the archive, so the extractor can open just the groups it needs. The scorer builds its own keyword search indexes from the extracted article text. If the dated files move, use a copy that matches both checksums. [Wikimedia dump information](https://meta.wikimedia.org/wiki/Database_dumps)

## 3. Replay the scored run

```sh
./reproduce.sh
```

The script checks the saved test inputs against the recorded checksums in [SHA256SUMS](SHA256SUMS). On the first run, it builds the background corpus from the [saved article list](fiwiki-20261201-expanded-screen.json) and stores it in `work/fiwiki-20261201-bm25-corpus.jsonl`. The scorer verifies the dump, ranking settings, dependency versions, and input fingerprints before scoring. It writes a new results file in a temporary directory and compares it byte for byte with the saved result. It prints the output path on success.

The expected inflection result is **12 of 20 targets in the top 10**, with 11 ranked first and MRR@10 of **0.567** for lemmatized BM25.

I verified the replay from a fresh local Git checkout on Python 3.12.3 and macOS with Apple silicon. The environment used a fresh install of the pinned dependencies from PyPI and the two verified Wikipedia files. It rebuilt all 497 background articles and reproduced the saved results byte for byte.

## Data and implementation references

- The [fixed set of test searches](fiwiki-20261201-independent-triplets.json) records the Finnish-FTB attestations and nonword controls. The [query builder](work/build_independent_triplets.py) documents how they were selected. [Finnish-FTB at the recorded revision](https://github.com/UniversalDependencies/UD_Finnish-FTB/tree/0eb47468cf2a4eb37c6f7ff35ec28cc525e82746)
- The [corpus manifest](retrieval/fiwiki-20261201-retrieval-corpus.json) records the target and competitor article revisions. The background article list includes the revision URLs for the rest of the corpus.
- The [scorer](retrieval/score_retrieval.py) uses PyOmorfi to handle Finnish word forms. The BM25 settings follow the defaults documented by Lucene. [Omorfi](https://github.com/flammie/omorfi) · [Lucene BM25 settings](https://lucene.apache.org/core/9_12_1/core/org/apache/lucene/search/similarities/BM25Similarity.html)
