<a name="mini-experiment-4--finnish-tokenization-and-retrieval"></a>

# Mini-experiment 04 · Finnish tokenization and retrieval

A Finnish help search has to connect forms such as *ruuassa* (“in the food”) and *ruoka* (“food”). I tested whether multilingual E5-small could find intended Finnish Wikipedia articles when the search word changed form. I then checked whether adding a stronger keyword baseline changed which systems I’d take into a release evaluation.

In the main run, multilingual E5-small put the designated article in the first ten for **19 of 20** inflected searches, compared with **12 of 20** for dictionary-form BM25. In a comparison after the run, query-expanded BM25 found **all 20** in the first ten. E5 kept the higher mean reciprocal rank at ten (0.842 versus 0.810). Those results give me two candidates to evaluate on representative queries. [Main run](results.json#L2995-L3026) · [Post-run comparison](#context-from-experiment-2)

## Why compare E5 with BM25?

I held the article collection and test searches fixed and compared three search setups. Each setup used its own method for representing the queries and documents and scoring the results.

- **Exact-word BM25** ranks articles by matches to the typed word after normalizing case.
- **Dictionary-form BM25** uses the same keyword ranking method and substitutes a dictionary form when the analyzer and filter supply a single choice.
- **Multilingual E5-small** encodes queries and passages as **embeddings**, vectors that represent the text. Dense retrieval scores the similarity between those vectors. A passage can score well even when it uses a different word form.

I chose E5-small because its published retrieval results include Finnish and I could run it locally on a CPU. I kept the two saved BM25 runs as baselines and recorded the designated page’s rank for each query. [Comparison code](compare.py) · [E5 model card and Finnish benchmark results](https://huggingface.co/intfloat/multilingual-e5-small/blob/614241f622f53c4eeff9890bdc4f31cfecc418b3/README.md)

## What I compared

I reused the **576 article bodies, 20 designated pages, and 60 searches** from experiment 01. For each page, the fixed set contains an exact title, an inflected form, and a made-up word created by editing the title. The main comparison uses the 20 inflected searches. Those forms were chosen to be absent as exact words in their designated articles. [Original experiment](../01-fiwiki-retrieval/README.md) · [Fixed queries](../01-fiwiki-retrieval/fiwiki-20261201-independent-triplets.json) · [Saved BM25 results](../01-fiwiki-retrieval/retrieval/fiwiki-20261201-retrieval-results.json)

For E5, I cut the same article prose into 1,125 overlapping passages and gave each article the score of its best passage. The 190 articles split into multiple passages had more chances to match. The comparison covers each search setup’s full ranking method, including how it represents and scores the text. [Comparison protocol](PROTOCOL.md)

## Results

Each count is the number of searches in which the designated article reached the first ten results.

| Search group | Exact-word BM25 | Dictionary-form BM25 | Dense E5 |
| --- | ---: | ---: | ---: |
| Exact titles | 20/20 | 20/20 | 20/20 |
| Inflected words | 0/20 | 12/20 | 19/20 |
| Made-up words | 0/20 | 0/20 | 16/20 |

For the inflected searches, the primary metric, **MRR@10**, was **0.842** for E5, **0.567** for dictionary-form BM25, and **0.000** for exact-word BM25. This metric averages the credit for each search. A first-place target gets 1, a third-place target gets 1/3, and a target outside the first ten gets 0.

E5 brought seven of the eight targets missed by dictionary-form BM25 into the first ten. It also moved three previously first-ranked pages down. [Per-query ranks](results.json)

<a name="context-from-experiment-2"></a>

### Context from experiment 02

After the run, I matched the query, assigned page, and article revision for the same 20 inflected searches in experiment 02. That saved keyword run searched the typed word alongside eligible dictionary forms. I compared each pair’s contribution to MRR@10. E5 earned more credit for five queries, the same for ten, and less for five. [Saved expanded BM25 results](../02-fiwiki-query-expansion/results.json) · [How expanded BM25 worked](../02-fiwiki-query-expansion/README.md#how-the-comparison-worked)

| Inflected-search measure | Dense E5 | Expanded BM25 |
| --- | ---: | ---: |
| Assigned page first | 15/20 | 14/20 |
| Assigned page in the first ten | 19/20 | 20/20 |
| MRR@10 | 0.842 | 0.810 |

| Finnish query | Assigned page | Dictionary-form BM25 rank | Expanded BM25 rank | E5 rank | English meaning |
| --- | --- | ---: | ---: | ---: | --- |
| *Tulevaisuudessa* | *Tulevaisuus* | Unranked | 2 | 1 | in the future |
| *Liikkeessä* | *Liike* | Unranked | 5 | 25 | in motion |
| *Unionissa* | *Unioni* | Unranked | 2 | 1 | in the union |

For *Unionissa*, expanded BM25 put a chemistry article first. The first-pass review in 02 labeled that article off-topic for this query. E5 returned the assigned *Unioni* page first. For *Liikkeessä*, expanded BM25 put an article about motion in physics first. E5 put *Liite eli kliitti*, a linguistics article, first and the physics article third. The *Liike* target lists multiple meanings, so its rank is only one part of evaluating what the reader sees. [*Unionissa* in 02](../02-fiwiki-query-expansion/README.md#one-search-two-rules) · [*Liikkeessä* keyword results](../02-fiwiki-query-expansion/results.json#L5137-L5165) · [*Liikkeessä* E5 results](results.json#L3335-L3361) · [Corpus entry for the linguistics article](../01-fiwiki-retrieval/retrieval/fiwiki-20261201-retrieval-corpus.json#L503-L511)

### What the ranks measure

Each search had a page assigned in advance. For *Teossa*, the assigned *Teko* page describes a word processor. The word in the source sentence is a form of the Finnish noun meaning “deed.” E5 ranked the software page second. Across the other 19 inflected searches, E5 placed 18 designated pages in the first ten, and dictionary-form BM25 placed 12. The *Teossa* case shows why the target rank and the relevance of that page need separate checks. [Original target note](../01-fiwiki-retrieval/QUERY-RESULTS.md#L22-L28)

E5 scored every article for every query. It put *Tulevaisuus* first for *Tulevaisuudessa* and for the made-up *Tulevaisuutäkse*. Made-up strings in this test were edits of article titles and can share spelling clues with those titles. This behavior gives me a case to check when testing whether search should return a result for unsupported input. [Saved ranks for the real query and its made-up control](results.json#L4542-L4644)

E5’s training data included Wikipedia title–passage pairs. The measured ranks apply to this checkpoint and fixed article collection, with possible overlap with training material. [Training details](https://huggingface.co/intfloat/multilingual-e5-small/blob/614241f622f53c4eeff9890bdc4f31cfecc418b3/README.md)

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

<a name="one-article-two-searches"></a>

## Inspecting the token splits

A tokenizer breaks text into pieces and assigns each piece an ID for the model. I gave the E5 and FinBERT tokenizers the 20 exact titles and their inflected forms as isolated words. FinBERT is a Finnish language model. I used its tokenizer for this inspection, and only E5 ranked articles in the dense retrieval run. [Tokenization protocol](PROTOCOL.md#tokenization)

| Finnish word | E5 token labels | FinBERT token labels | English meaning |
| --- | --- | --- | --- |
| *Ruoka* | `▁Ruoka` | `Ruoka` | food |
| *Ruuassa* | `▁Ruu` + `assa` | `Ruu` + `##assa` | in the food |

Both tokenizers split *Ruuassa* into *Ruu* and *assa*. E5’s `▁` marks a preceding space or the start of the input. FinBERT’s `##` marks a continuation within the word. Both grouped the grammatical ending *-ssa* with the preceding *a*. [Saved token labels](results.json#L4332-L4406) · [Tokenizer documentation](https://huggingface.co/docs/transformers/tokenizer_summary)

On isolated words, the inflected form took more token positions in **12 of 20** pairs with E5 and **15 of 20** with FinBERT. The E5 retrieval run used its required `query: ` prefix. For *Ruuassa*, E5 put the intended *Ruoka* article third and dictionary-form BM25 put it first. The pieces show how the model receives the word. The rank comparison covers differences in representation, windowing, and scoring across the search setups. [Saved *Ruuassa* results](results.json#L4340-L4406)

<a name="what-id-test-before-choosing-a-search-setup"></a>

<a name="follow-up-on-finnish-help-search"></a>

## 04.1 · Finnish help search

In study 04.1, I compared expanded BM25 and a dense search setup using E5-small on 24 Finnish tasks and 40 LibreOffice Calc help articles. Among the 17 tasks with a judged actionable article, the E5-based setup put actionable instructions first for 10 and expanded BM25 did so for seven. Both returned pages on all six tasks outside the collection’s coverage. The follow-up covers the individual misses and how token caching changed local query latency. [04.1 · Finnish help search](fi-help-search/README.md)

## Reproduce the comparison

Set up the verified Wikipedia snapshot and original article bodies using [experiment 01’s replay](../01-fiwiki-retrieval/REPRODUCE.md). Then run the commands below from the repository root. The reference run used Python 3.12.3 on macOS with Apple silicon. The model download uses pinned Hugging Face revisions and checks the files against their recorded digests. Retrieval runs locally on CPU. The final command checks for a byte-for-byte match in the reference environment, including the runtime details recorded in the JSON.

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

Mini-experiment 05 compares exact-word and dictionary-form search using Estonian Wikipedia articles and word forms from the Estonian Dependency Treebank. [Experiment 05](../05-etwiki-retrieval/README.md) · [All Estonian studies](../../README.md#estonian-studies)

Experiment 08 reuses both tokenizers to compare token counts and splits in Finnish and Estonian. [Comparative tokenization study](../08-fi-et-tokenization/README.md)
