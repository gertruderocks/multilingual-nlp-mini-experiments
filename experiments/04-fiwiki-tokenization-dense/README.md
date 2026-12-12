# Mini-experiment #4 · Finnish tokenization and retrieval

A reader looking for the Finnish Wikipedia article *Ruoka* (“food”) might type *ruuassa* (“in the food”). A tokenizer splits those words into pieces a model can read. How do the pieces change when the word changes form? Can search still find the intended article?

I compared three search methods on the same articles. For the 20 inflected searches, multilingual E5 brought the intended article into the first ten results in **19 of 20** cases. Dictionary-form BM25 did so in **12 of 20** cases, and exact-word BM25 missed all 20 in this group.

## One article, two searches

I chose *Ruoka* and *Ruuassa* as the example before running the comparison. These are the pieces each tokenizer sees when given the word on its own.

| Search word | E5 pieces | FinBERT pieces | Exact-word BM25 rank | Dictionary-form BM25 rank | Dense E5 rank |
| --- | --- | --- | ---: | ---: | ---: |
| *Ruoka* | `▁Ruoka` | `Ruoka` | 1 | 1 | 1 |
| *Ruuassa* | `▁Ruu` + `assa` | `Ruu` + `##assa` | Unranked | 1 | 3 |

Both tokenizers used one piece for *Ruoka* and two for *Ruuassa*. E5 put the intended article third for *Ruuassa*, and dictionary-form BM25 put it first.

E5 marks the start of a word with `▁`. FinBERT marks pieces that continue the same word with `##`. I used FinBERT for tokenization and E5 for tokenization and retrieval.

## What I compared

I reused the **576 article bodies, 20 intended pages, and 60 searches** from experiment #1. Each intended page has three searches. One uses the exact title, one uses an inflected form, and one uses a made-up word. I used the 20 inflected searches for the main comparison. In the original test, each inflected search word was chosen to be absent as an exact word in its intended article. [Original experiment](../01-fiwiki-retrieval/README.md) · [Fixed queries](../01-fiwiki-retrieval/fiwiki-20261201-independent-triplets.json) · [Saved BM25 results](../01-fiwiki-retrieval/retrieval/fiwiki-20261201-retrieval-results.json)

BM25 scores matches between search terms and article words. The first version matched exact words after converting them to a common case. The second converted words to dictionary forms when its rule found one to use. Dense retrieval converts the query and article prose into lists of numbers called vectors and ranks them by how similar their vectors are. I used multilingual E5-small to score 1,125 overlapping passages covering the full article bodies. Each article kept the score of its best passage. That gives longer articles more chances to match. [Comparison protocol](PROTOCOL.md) · [Scoring code](compare.py) · [Model card](https://huggingface.co/intfloat/multilingual-e5-small/blob/614241f622f53c4eeff9890bdc4f31cfecc418b3/README.md)

## Results

Each row shows how many intended articles reached the first ten results and the mean reciprocal rank at 10 (MRR@10). MRR@10 gives more credit for hits near the top and zero for a target outside the first ten. Each group has 20 searches.

| Search group | Exact-word BM25 | Dictionary-form BM25 | Dense E5 |
| --- | ---: | ---: | ---: |
| Exact titles | 20/20 · 0.867 | 20/20 · 0.838 | 20/20 · 0.967 |
| Inflected words | 0/20 · 0.000 | 12/20 · 0.567 | 19/20 · 0.842 |
| Made-up words | 0/20 · 0.000 | 0/20 · 0.000 | 16/20 · 0.570 |

E5 brought seven of the eight targets missed by dictionary-form BM25 into the first ten. It moved *Lehti* from third to first and moved three previously first-ranked pages down. The remaining missed target, *Liike*, ranked 25th with E5.

For these 20 title and inflection pairs, the inflected word split into more pieces in 12 cases with E5 and 15 with FinBERT. Across all 40 forms, FinBERT used 69 pieces and E5 used 108.

The made-up words were constructed by editing the titles. For example, E5 ranked *Ruoka* tenth when given *Reuehpa*. I used the paired article’s rank to measure how the retriever responds to those edits.

Dense retrieval scored every article, including for the made-up words. BM25 left a page unranked when its score was zero. These scores measure how high the designated article appears. The rank differences reflect the full retrieval setups, including how each method represents and scores article text. [Per-query token pieces and ranks](results.json)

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

Set up the verified Wikipedia snapshot and original article bodies using [experiment #1’s replay](../01-fiwiki-retrieval/REPRODUCE.md). Then run the commands below from the repository root. The reference run used Python 3.12.3 on macOS with Apple silicon. The model download uses the pinned Hugging Face revisions and checks the files against their recorded digests. Retrieval runs locally on CPU.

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
