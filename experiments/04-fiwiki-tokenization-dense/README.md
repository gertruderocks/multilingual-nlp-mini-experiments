# Mini-experiment #4 · Finnish tokenization and retrieval

A reader looking for the Finnish Wikipedia article *Ruoka* (“food”) might type *ruuassa* (“in the food”). **Can search still find the article when the reader types a different form of the title?**

The multilingual model E5 put the designated article among the first ten results in **19 of 20** inflected searches. The dictionary-form keyword search from experiment #1 did so in **12 of 20**. I built a Python comparison that verifies the original article bodies and searches, records how two tokenizers split the titles and their inflected forms, and saves the designated page’s rank for every search. [Comparison code](compare.py) · [Saved results](results.json)

## One article, two searches

I picked *Ruoka* and *Ruuassa* as the worked example before running the comparison. A tokenizer breaks text into the pieces a model reads. Here are the pieces the two tokenizers returned for each word on its own.

| Search word | E5 pieces | FinBERT pieces |
| --- | --- | --- |
| *Ruoka* | `▁Ruoka` | `Ruoka` |
| *Ruuassa* | `▁Ruu` + `assa` | `Ruu` + `##assa` |

In *ruuassa*, the ending *-ssa* conveys “in.” Both tokenizers grouped it with the preceding *a*. E5 uses `▁` to mark a space or the start of the input. FinBERT uses `##` to mark a piece that continues a word. I used both tokenizers to inspect words in isolation. The E5 search adds its required query prefix before encoding the word. [FinBERT model card](https://huggingface.co/TurkuNLP/bert-base-finnish-cased-v1/blob/87b4eaac147499b3e54d2af200244b502501712c/README.md)

Across the 20 title and inflection pairs, the inflected form used more pieces in 12 cases with E5 and 15 with FinBERT.

All three methods ranked *Ruoka* first for the exact title. For *Ruuassa*, dictionary-form BM25 put *Ruoka* first and E5 put it third. Exact-word BM25 had no match in that article. The ranks describe the whole search setup, including how each method represents and scores articles. I used E5 for the dense rankings.

## What I compared

I reused the **576 article bodies, 20 designated pages, and 60 searches** from experiment #1. For each page, the fixed set contains an exact title, an inflected form, and a made-up word created by editing the title. The main comparison uses the 20 inflected searches. Those forms were chosen to be absent as exact words in their designated articles. [Original experiment](../01-fiwiki-retrieval/README.md) · [Fixed queries](../01-fiwiki-retrieval/fiwiki-20261201-independent-triplets.json) · [Saved BM25 results](../01-fiwiki-retrieval/retrieval/fiwiki-20261201-retrieval-results.json)

- **BM25** ranks articles by matches to search terms. I reused the two runs from #1. One matched exact words after normalizing case. The other used a dictionary form when the analyzer and filter yielded a single choice.
- **Dense E5** turns the query and each passage into lists of numbers called vectors and compares their similarity. I cut the same article prose into 1,125 overlapping passages and gave each article its best passage score. Longer articles have more chances to match under this rule. [Comparison protocol](PROTOCOL.md) · [E5 model card](https://huggingface.co/intfloat/multilingual-e5-small/blob/614241f622f53c4eeff9890bdc4f31cfecc418b3/README.md)

## Results

Each count is the number of searches in which the designated article reached the first ten results.

| Search group | Exact-word BM25 | Dictionary-form BM25 | Dense E5 |
| --- | ---: | ---: | ---: |
| Exact titles | 20/20 | 20/20 | 20/20 |
| Inflected words | 0/20 | 12/20 | 19/20 |
| Made-up words | 0/20 | 0/20 | 16/20 |

For the inflected searches, the primary metric, **MRR@10**, was **0.842** for E5, **0.567** for dictionary-form BM25, and **0.000** for exact-word BM25. This metric averages the credit for each search. A first-place target gets 1, a third-place target gets 1/3, and a target outside the first ten gets 0.

E5 brought seven of the eight targets missed by dictionary-form BM25 into the first ten. It moved *Lehti* from third to first and moved three previously first-ranked pages down. The remaining missed target, *Liike*, ranked 25th with E5. [Per-query pieces and ranks](results.json)

### Context from experiment #2

After the run, I checked the same 20 inflected searches in experiment #2’s saved results. That experiment let BM25 search for the typed word and several dictionary forms. It brought all 20 targets into the first ten, including *Liike* at rank five, and scored 0.810 MRR@10. [Query expansion results](../02-fiwiki-query-expansion/results.json#L25-L69) · [How the expanded query worked](../02-fiwiki-query-expansion/README.md#how-the-comparison-worked)

### What the ranks measure

Each search had a page assigned in advance. For *Teossa*, the assigned *Teko* page describes a word processor. The word in the source sentence is a form of the Finnish noun meaning “deed.” E5 ranked the software page second. Across the other 19 inflected searches, E5 placed 18 designated pages in the first ten, and dictionary-form BM25 placed 12. [Original target note](../02-fiwiki-query-expansion/README.md#target-ranks)

The made-up strings were edits of the titles, so the paired articles can still share spelling clues with the queries. E5 scored every article for every query, including *Reuehpa*, for which it ranked *Ruoka* tenth. The run measured designated article ranks. A relevance review would need to judge what the other pages offer the reader.

E5’s training data included Wikipedia title–passage pairs. This experiment measures its behavior on this fixed collection. [Training details](https://huggingface.co/intfloat/multilingual-e5-small/blob/614241f622f53c4eeff9890bdc4f31cfecc418b3/README.md)

<details>
<summary>Ranks for all 20 inflected searches</summary>

| Inflected search | Intended article | Dictionary-form BM25 | Dense E5 |
| --- | --- | ---: | ---: |
| *Hulluudessa* | *Hulluus* | 1 | 1 |
| *Liikkeessä* | *Liike* | Unranked | 25 |
| *Räjähdyksessä* | *Räjähdys* | 1 | 1 |
| *Kysymyksessä* | *Kysymys* | 1 | 1 |
| *Viestissä* | *Viesti* | 1 | 1 |
| *Sylissä* | *Syli* | 1 | 1 |
| *Ruuassa* | *Ruoka* | 1 | 3 |
| *Tulevaisuudessa* | *Tulevaisuus* | Unranked | 1 |
| *Seminaarissa* | *Seminaari* | Unranked | 1 |
| *Totuudessa* | *Totuus* | 1 | 1 |
| *Ilmassa* | *Ilma* | 1 | 2 |
| *Epävarmuudessa* | *Epävarmuus* | Unranked | 1 |
| *Unionissa* | *Unioni* | Unranked | 1 |
| *Asemassa* | *Asema* | Unranked | 1 |
| *Pimeydessä* | *Pimeys* | 1 | 1 |
| *Teossa* | *Teko* | Unranked | 2 |
| *Salissa* | *Sali* | Unranked | 1 |
| *Myymälässä* | *Myymälä* | 1 | 1 |
| *Pahoinvoinnissa* | *Pahoinvointi* | 1 | 2 |
| *Lehdessä* | *Lehti* | 3 | 1 |

</details>

## Reproduce the comparison

Set up the verified Wikipedia snapshot and original article bodies using [experiment #1’s replay](../01-fiwiki-retrieval/REPRODUCE.md). Then run the commands below from the repository root. The reference run used Python 3.12.3 on macOS with Apple silicon. The model download uses pinned Hugging Face revisions and checks the files against their recorded digests. Retrieval runs locally on CPU. The final command checks for a byte-for-byte match in the reference environment, including the runtime details recorded in the JSON.

```sh
base=experiments/01-fiwiki-retrieval
study=experiments/04-fiwiki-tokenization-dense
python3.12 -m venv "$study/.venv"
"$study/.venv/bin/python" -m pip install --only-binary=:all: -r "$study/requirements.txt"
HF_HOME="$PWD/$study/downloads/hf-cache" HF_HUB_DISABLE_XET=1 \
  "$study/.venv/bin/python" -B "$study/encode.py" --assets "$study/downloads/models"
run_dir=$(mktemp -d)
PYTHONPATH="$base/work:$base/retrieval" TOKENIZERS_PARALLELISM=false \
  "$study/.venv/bin/python" -B "$study/compare.py" \
  --assets "$study/downloads/models" --output "$run_dir/results.json"
cmp "$study/results.json" "$run_dir/results.json"
```

## Next experiment

Mini-experiment #5 applies the evaluation to Estonian using test cases drawn from Estonian sources. [Series roadmap](../../README.md#next-studies)
