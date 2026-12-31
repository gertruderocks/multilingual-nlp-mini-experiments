<a name="mini-experiment-4--finnish-tokenization-and-retrieval"></a>
<a name="mini-experiment-04--finnish-tokenization-and-retrieval"></a>

# When Finnish word endings complicate search

**Meghan MacKrell** · Mini-experiment 04 · Finnish tokenization and retrieval · December 2026

[Read the illustrated case study (PDF, 5 pages)](Meghan-MacKrell-Finnish-Search.pdf) · [Results](#results) · [Reproduce the comparison](#reproduce-the-comparison)

A reader types *ruuassa* (“in the food”). Will a search find *Ruoka* (“food”)? In my test, a keyword search for the word as written missed the article. Searching by dictionary form put it first. A multilingual AI model ranked it third.

I ran the test on a local copy of **576 Finnish Wikipedia articles**. Before running each search, I identified the article I wanted the system to find. I then selected 20 Finnish nouns in forms ending in *-ssa* or *-ssä*, often meaning “in.” I deliberately chose word forms that were missing from their target articles.

The AI model, E5, placed **19 of 20** assigned articles in the top ten. I then compared those results with expanded keyword search, which looks for the typed word and its possible dictionary forms together. It found **all 20** in the top ten. E5 ranked the assigned article first in 15 searches, compared with 14 for expanded keyword search.

**What counts as a good result?** One search term came from *heinän teossa* (“making hay”). I searched for the single word *Teossa*. Expanded keyword search put the assigned article first and E5 put it second. That article describes *Teko*, a Finnish word processor. Before choosing a default, I’d ask Finnish speakers whether the first result answers the question they had in mind.

**Related writing sample** · [Keep the top row visible in LibreOffice Calc](fi-help-search/README.md)  
A bilingual technical writing and localization case study examining how readers find and follow Finnish software instructions.

<details>
<summary>Technical summary and links to the original results</summary>

A Finnish Wikipedia search can miss an article titled *Ruoka* (“food”) when a reader types *ruuassa* (“in the food”). I compared two versions of **BM25**, a keyword ranking method, with **dense retrieval** using multilingual E5-small. E5 turns queries and passages into numerical vectors called **embeddings** and ranks by their similarity. I measured where each method ranked an article assigned in advance.

In the main run, E5 put the assigned page in the first ten for **19 of 20** queries using **inflected forms** such as *ruuassa*. **Lemmatized BM25**, which uses eligible **lemmas** (dictionary headwords) such as *ruoka*, did so for **12 of 20**. [Main run](results.json#L2995-L3026)

In a later comparison on the same 20 queries, **expanded BM25** added candidate lemmas to the typed query and reached **all 20** in the first ten. E5 put the assigned page first for **15**, compared with **14** for expanded BM25. I’d compare both methods on queries with independently judged relevance before choosing a default. [Post-run comparison](#context-from-experiment-2)

</details>

## Why compare E5 with BM25?

I held the article collection and test searches fixed and compared three search setups. Each setup used its own method for representing the queries and documents and scoring the results.

- **Surface-form BM25** uses the word as written, such as *ruuassa*, after standardizing equivalent Unicode characters and applying **case folding** to ignore capitalization.
- **Lemmatized BM25** uses the same keyword ranking method. It substitutes a lemma when the analysis and filter yield one eligible choice. The rule applies to terms in the index and query. It falls back to the normalized surface form when the analysis yields no single eligible lemma.
- **Dense retrieval with multilingual E5-small** scores **cosine similarity**, which compares the direction of the query and passage embeddings. A passage can rank even when it uses a different word form.

I chose E5-small because its published retrieval results include Finnish and I could run it locally on a CPU. I kept the two saved BM25 runs as baselines and recorded the designated page’s rank for each query. [Comparison code](compare.py) · [E5 model card and Finnish benchmark results](https://huggingface.co/intfloat/multilingual-e5-small/blob/614241f622f53c4eeff9890bdc4f31cfecc418b3/README.md)

## What I compared

I reused the **576 article bodies, 20 designated pages, and 60 queries** from experiment 01. For each page, the fixed set contains an exact title, an inflected form recorded in a source sentence, and a **nonword** made by applying comparable character edits to the title. The main comparison uses the 20 inflected queries, whose surface forms were absent from their designated articles by design. [Original experiment](../01-fiwiki-retrieval/README.md) · [Fixed queries](../01-fiwiki-retrieval/fiwiki-20261201-independent-triplets.json) · [Saved BM25 results](../01-fiwiki-retrieval/retrieval/fiwiki-20261201-retrieval-results.json)

For E5, I cut the same article prose into 1,125 passages, with up to 384 body **tokens** (units of text the model processes) per passage and 64 tokens of overlap. Each article received the score of its best passage. The 190 articles split into multiple passages had more chances to match. The comparison covers each search setup’s full ranking method, including how it represents and scores the text. [Comparison protocol](PROTOCOL.md)

## Results

Each count is the number of searches in which the designated article reached the first ten results.

| Query group | Surface-form BM25 | Lemmatized BM25 | Dense retrieval (E5-small) |
| --- | ---: | ---: | ---: |
| Exact titles | 20/20 | 20/20 | 20/20 |
| Inflected words | 0/20 | 12/20 | 19/20 |
| Edit-matched nonwords | 0/20 | 0/20 | 16/20 |

For the inflected queries, **mean reciprocal rank at ten (MRR@10)** was **0.842** for the dense setup, **0.567** for lemmatized BM25, and **0.000** for surface-form BM25. This metric averages the credit for each query. A first-place target gets 1, a third-place target gets 1/3, and a target outside the first ten gets 0.

The dense setup brought seven of the eight targets missed by lemmatized BM25 into the first ten. It also moved three previously first-ranked pages down. [Per-query ranks](results.json)

<a name="context-from-experiment-2"></a>

### Expanded BM25 on the same 20 queries

After the run, I matched the query, assigned page, and article revision for the same 20 inflected searches in experiment 02. I compared each pair’s contribution to MRR@10. Dense retrieval earned more credit for five queries, the same for ten, and less for five. [Saved expanded BM25 results](../02-fiwiki-query-expansion/results.json) · [How expanded BM25 worked](../02-fiwiki-query-expansion/README.md#how-the-comparison-worked)

| Inflected-search measure | Dense retrieval | Expanded BM25 |
| --- | ---: | ---: |
| Assigned page first | 15/20 | 14/20 |
| Assigned page in the first ten | 19/20 | 20/20 |
| MRR@10 | 0.842 | 0.810 |

| Finnish query | Assigned page | Lemmatized BM25 rank | Expanded BM25 rank | E5 rank | English meaning |
| --- | --- | ---: | ---: | ---: | --- |
| *Tulevaisuudessa* | *Tulevaisuus* | Unranked | 2 | 1 | in the future |
| *Liikkeessä* | *Liike* | Unranked | 5 | 25 | in motion |
| *Unionissa* | *Unioni* | Unranked | 2 | 1 | in the union |

For *Unionissa*, expanded BM25 put a chemistry article first. The first-pass AI review in 02 labeled that article off-topic for this query. E5 returned the assigned *Unioni* page first. For *Liikkeessä*, expanded BM25 put an article about motion in physics first. E5 put *Liite eli kliitti*, a linguistics article, first and the physics article third. The *Liike* target lists multiple meanings, so its rank is only one part of evaluating what the reader sees. [*Unionissa* in 02](../02-fiwiki-query-expansion/README.md#one-search-two-rules) · [*Liikkeessä* keyword results](../02-fiwiki-query-expansion/results.json#L5157-L5176) · [*Liikkeessä* E5 results](results.json#L3335-L3361) · [Corpus entry for the linguistics article](../01-fiwiki-retrieval/retrieval/fiwiki-20261201-retrieval-corpus.json#L503-L511)

### What the ranks measure

Each search had a page assigned in advance. The source sentence for *Teossa* is about making hay. E5 ranked the assigned *Teko* page, which describes a word processor, second. Across the other 19 inflected searches, E5 placed 18 assigned pages in the first ten, and lemmatized BM25 placed 12. The *Teossa* case shows why the target rank and the relevance of that page need separate checks. [Original target note](../01-fiwiki-retrieval/QUERY-RESULTS.md#teossa-source-context)

The dense ranker scored every article for every query. It put *Tulevaisuus* first for *Tulevaisuudessa* and for the nonword *Tulevaisuutäkse*. Nonwords in this fixture were edits of article titles and can share spelling clues with those titles. This behavior gives me a case to check when testing whether search should return a result for unsupported input. [Ranks for the inflected query and its control](results.json#L4542-L4644)

E5’s training data included Wikipedia title–passage pairs. The measured ranks apply to this checkpoint and fixed article collection, with possible overlap with training material. [Training details](https://huggingface.co/intfloat/multilingual-e5-small/blob/614241f622f53c4eeff9890bdc4f31cfecc418b3/README.md)

<details>
<summary>Ranks for all 20 inflected searches</summary>

| Inflected search | Assigned article | Lemmatized BM25 | Dense retrieval |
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

**Subword tokenization** maps text to model vocabulary units and their IDs. A token can cover a whole word or part of one. I gave the E5-small and FinBERT tokenizers the 20 titles and their inflected forms as isolated words. FinBERT supplied the tokenizer comparison. E5-small supplied the embeddings used for retrieval. [Tokenization protocol](PROTOCOL.md#tokenization)

| Finnish word | E5 token labels | FinBERT token labels | English meaning |
| --- | --- | --- | --- |
| *Ruoka* | `▁Ruoka` | `Ruoka` | food |
| *Ruuassa* | `▁Ruu` + `assa` | `Ruu` + `##assa` | in the food |

Both tokenizers split *Ruuassa* into *Ruu* and *assa*. E5’s `▁` represents whitespace, including the marker added at the start of the input. FinBERT’s `##` marks a continuation within the word. The Finnish **inessive** case ending *-ssa* expresses “in” here. In both tokenizations, *assa* includes the ending and the preceding vowel. [Saved token labels](results.json#L4332-L4406) · [Tokenizer documentation](https://huggingface.co/docs/transformers/tokenizer_summary)

On isolated words, the inflected form took more tokens in **12 of 20** pairs with the E5 tokenizer and **15 of 20** with the FinBERT tokenizer. The E5 retrieval run used its required `query: ` prefix. For *Ruuassa*, the dense ranker put the assigned *Ruoka* article third and lemmatized BM25 put it first. The subword splits describe the model input. The ranks reflect the full search configurations, including document representation, windowing, and scoring. [Saved *Ruuassa* results](results.json#L4340-L4406)

<a name="what-id-test-before-choosing-a-search-setup"></a>

## What I’d test before choosing a default

Expanded BM25 and E5 trade off finding every assigned page in the first ten against bringing more assigned pages to first place. To choose between them, I’d judge the first result on fresh inflected and exact-name searches. I’d also include questions the search collection cannot answer, since E5 assigns a rank to every article.

<a name="follow-up-on-finnish-help-search"></a>

## 04.1 · Finnish help search

The follow-up compares expanded BM25 and E5-small on 24 Finnish spreadsheet tasks over 40 LibreOffice Calc help articles. It judges whether the first result gives actionable instructions and examines what the search returns when the collection has no answer. [04.1 · Finnish help search](fi-help-search/README.md)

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

Mini-experiment 05 compares surface-form and lemmatized search using Estonian Wikipedia articles and word forms from the Estonian Dependency Treebank. [Experiment 05](../05-etwiki-retrieval/README.md) · [All Estonian studies](../../README.md#estonian-studies)

Experiment 08 reuses both tokenizers to compare token counts and splits in Finnish and Estonian. [Comparative tokenization study](../08-fi-et-tokenization/README.md)
