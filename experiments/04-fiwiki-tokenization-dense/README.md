# Mini-experiment #4 · Finnish tokenization and retrieval

A Finnish help search has to connect forms such as *ruuassa* (“in the food”) and *ruoka* (“food”). I used a fixed set of Finnish Wikipedia searches to test whether a multilingual dense retriever could recover intended articles that keyword search missed. The test asks whether dense retrieval merits a closer evaluation for this kind of query.

In the main run, multilingual E5-small put the designated article in the first ten for **19 of 20** inflected searches, compared with **12 of 20** for dictionary-form BM25. In a post-run comparison on the same queries, query-expanded BM25 reached **20 of 20**, while E5 had the higher mean reciprocal rank at ten (0.842 versus 0.810). I’d compare both candidates on representative queries before choosing a search setup. [Main run](results.json#L2995-L3026) · [Post-run comparison](#context-from-experiment-2)

## Why compare E5 with BM25?

I held the article collection and test searches fixed and compared three search setups. Each setup used its own method for representing the queries and documents and scoring the results.

- **Exact-word BM25** ranks articles by matches to the typed word after normalizing case.
- **Dictionary-form BM25** uses the same keyword ranking method and substitutes a dictionary form when the analyzer and filter supply a single choice.
- **Multilingual E5-small** encodes queries and passages as **embeddings**, vectors that represent the text. Dense retrieval scores the similarity between those vectors. A passage can score well even when it uses a different word form.

I chose E5-small because its published retrieval results include Finnish and I could run it locally on a CPU. I kept the two saved BM25 runs as baselines and recorded the designated page’s rank for each query. [Comparison code](compare.py) · [E5 model card and Finnish benchmark results](https://huggingface.co/intfloat/multilingual-e5-small/blob/614241f622f53c4eeff9890bdc4f31cfecc418b3/README.md)

## One article, two searches

A tokenizer has a vocabulary of text pieces, each with a number called a **token ID**. It splits the input into pieces from that vocabulary and passes their IDs to the model. One token can represent a whole word or part of a word. I gave *Ruoka* and *Ruuassa* to the tokenizers from E5 and FinBERT, a Finnish language model, as isolated words. The table shows the readable labels for the tokens so you can see where each split occurs.

| Search word | E5 token labels | FinBERT token labels |
| --- | --- | --- |
| *Ruoka* | `▁Ruoka` | `Ruoka` |
| *Ruuassa* | `▁Ruu` + `assa` | `Ruu` + `##assa` |

Both tokenizers kept *Ruoka* in one piece and split *Ruuassa* into *Ruu* and *assa*. E5’s `▁` marks a preceding space or the start of the input. FinBERT’s `##` marks a piece that continues the same word. The labels differ even though the splits agree. In *ruuassa*, the ending *-ssa* conveys “in.” Both tokenizers grouped it with the preceding *a*, so the second token starts one letter before the grammatical ending. [Saved token labels](results.json#L4332-L4406) · [Tokenizer documentation](https://huggingface.co/docs/transformers/tokenizer_summary)

Each token takes one position in the model’s input. In the 20 title and inflection pairs, the inflected form took more positions in **12 cases with E5** and **15 with FinBERT**. Those counts describe the words on their own. E5’s ranking run added the required `query: ` prefix before encoding the query. FinBERT was used only to inspect tokenization. [Tokenization and retrieval protocol](PROTOCOL.md#tokenization)

All three methods ranked *Ruoka* first for the exact title. For *Ruuassa*, dictionary-form BM25 put *Ruoka* first and E5 put it third. Exact-word BM25 had no match in that article. The ranks describe the whole search setup, including how each method represents and scores articles.

## What I compared

I reused the **576 article bodies, 20 designated pages, and 60 searches** from experiment #1. For each page, the fixed set contains an exact title, an inflected form, and a made-up word created by editing the title. The main comparison uses the 20 inflected searches. Those forms were chosen to be absent as exact words in their designated articles. [Original experiment](../01-fiwiki-retrieval/README.md) · [Fixed queries](../01-fiwiki-retrieval/fiwiki-20261201-independent-triplets.json) · [Saved BM25 results](../01-fiwiki-retrieval/retrieval/fiwiki-20261201-retrieval-results.json)

For E5, I cut the same article prose into 1,125 overlapping passages and gave each article the score of its best passage. Longer articles have more chances to match under this rule. [Comparison protocol](PROTOCOL.md)

## Results

Each count is the number of searches in which the designated article reached the first ten results.

| Search group | Exact-word BM25 | Dictionary-form BM25 | Dense E5 |
| --- | ---: | ---: | ---: |
| Exact titles | 20/20 | 20/20 | 20/20 |
| Inflected words | 0/20 | 12/20 | 19/20 |
| Made-up words | 0/20 | 0/20 | 16/20 |

For the inflected searches, the primary metric, **MRR@10**, was **0.842** for E5, **0.567** for dictionary-form BM25, and **0.000** for exact-word BM25. This metric averages the credit for each search. A first-place target gets 1, a third-place target gets 1/3, and a target outside the first ten gets 0.

E5 brought seven of the eight targets missed by dictionary-form BM25 into the first ten. For *Tulevaisuudessa* (“in the future”), both BM25 runs searched for *tulevaisuudessa* and left the *Tulevaisuus* (“the future”) article unranked. E5 put it first. [Saved Tulevaisuudessa ranks](results.json#L4542-L4559)

E5 also moved three previously first-ranked pages down compared with dictionary-form BM25. The one target still outside the first ten was *Liike* (“movement”), which ranked 25th. [Per-query pieces and ranks](results.json)

### Context from experiment #2

After the run, I checked the same 20 inflected searches in experiment #2’s saved results. That experiment let BM25 search for the typed word and several dictionary forms. It brought all 20 targets into the first ten, including *Liike* at rank five, and scored 0.810 MRR@10. [Query expansion results](../02-fiwiki-query-expansion/results.json#L25-L69) · [How the expanded query worked](../02-fiwiki-query-expansion/README.md#how-the-comparison-worked)

### What the ranks measure

Each search had a page assigned in advance. For *Teossa*, the assigned *Teko* page describes a word processor. The word in the source sentence is a form of the Finnish noun meaning “deed.” E5 ranked the software page second. Across the other 19 inflected searches, E5 placed 18 designated pages in the first ten, and dictionary-form BM25 placed 12. The *Teossa* case shows why the target rank and the relevance of that page need separate checks. [Original target note](../01-fiwiki-retrieval/QUERY-RESULTS.md#L22-L28)

The made-up strings were edits of the titles, so the paired articles can still share spelling clues with the queries. E5 scored every article for every query, including *Reuehpa*, for which it ranked *Ruoka* tenth. The saved ranks record where the designated pages appeared. To judge the results as a reader would see them, I’d review the other top-ranked pages against the intended topic.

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

## What I’d test before choosing a search setup

I’d compare expanded BM25 and E5 on the same representative Finnish help queries and articles, using relevance judgments for the passages each returns. I’d include queries that keyword search already handles well and queries where readers use a different grammatical form from the article. For a release decision, I’d also measure query latency and the time and storage each approach requires to index the same content.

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

Mini-experiment #5 compares exact-word and dictionary-form search using Estonian Wikipedia articles and word forms from the Estonian Dependency Treebank. [Experiment #5](../05-etwiki-retrieval/README.md) · [All Estonian studies](../../README.md#estonian-studies)

Experiment #8 reuses both tokenizers to compare token counts and splits in Finnish and Estonian. [Comparative tokenization study](../08-fi-et-tokenization/README.md)
