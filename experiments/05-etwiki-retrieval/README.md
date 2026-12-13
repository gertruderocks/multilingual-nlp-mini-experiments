<a name="mini-experiment-5--can-search-find-estonian-articles-when-words-change-form"></a>
<a name="mini-experiment-05--can-search-find-estonian-articles-when-words-change-form"></a>
<a name="05--exact-word-and-dictionary-form-search-in-estonian"></a>

# 05 · Surface-form and lemmatized search in Estonian

A keyword search for *keeles* (“in a language”) returned ten Estonian Wikipedia pages and missed the assigned article *Keel* (“language”). Using *keel* as the search term moved that article to third. *Keeles* is an **inflected form**, a grammatical form of the same word. **Lemmatization** maps it to its **lemma**, the dictionary headword *keel*. [Saved *keeles* ranks](results.json#L1208-L1243)

I built a repeatable test on 99 article openings to find out when that change helps. Lemmatization recovered **11 of 12 assigned articles in the first ten**, including **nine in first place**. I selected cases where the inflected query was absent from the target opening, so the baseline missed those targets by design. The rankings give a team specific cases to rerun before changing how Estonian words match. [Results by query type](results.json#L31-L89) · [All experiments](../../README.md)

## How I tested it

I tested singular noun forms in the **inessive** case, which can express location inside something. Adding *-s* to *maja* gives *majas*, which means “in the house.” In another source example, *toas* (“in the room”) becomes *toa* if you remove the final *-s*. Its lemma is *tuba* (“room”). The test set includes six forms that add *-s* directly to the lemma and six with other spelling changes. [Source examples for *majas* and *toas*](PROTOCOL.md#treebank-examples) · [Universal Dependencies case documentation](https://universaldependencies.org/et/feat/Case.html)

I took recorded forms from the test split of Universal Dependencies Estonian-EDT, a **treebank** (a collection of grammatically annotated sentences). I found 196 lemma–word form pairs whose annotated lemmas matched titles in the December 1, 2026 Estonian Wikipedia snapshot. A title match can point to a different meaning. I excluded *voorus* (“in a round”) because its source sentence refers to voting and the article titled *Voor* describes a glacial hill. The saved sense decisions record how the source sentence and article opening were compared before scoring. The final collection contained 12 targets, 23 pages linked from them, and 64 background pages. [Candidate preparation](prepare_candidates.py) · [Sense decisions](sense-reviews.json) · [Frozen inputs](fixture.json)

Each target had three one-word queries. The title *Maja* checked that the article was findable by name. The attested form *majas*, recorded in the treebank, tested whether search connected it to the title. The **edit-matched nonword** *Majaz* used the same kind of spelling change as *majas*. For each nonword, I matched the number, type, and position of character edits and checked the string against the treebank vocabulary and the target opening. [Worked *Maja* example](fixture.json#L160-L182) · [Test design](PROTOCOL.md#build-and-freeze-the-test-set)

Both methods used the same article openings and settings for **BM25**, a keyword ranking method. Both standardized equivalent Unicode characters (NFC) and applied **case folding** so terms could match regardless of capitalization.

- **Surface-form BM25** matched the word as written after normalization. For *keeles*, that meant looking for *keeles* in the article openings.
- **Lemmatized BM25** used Vabamorf through EstNLTK 1.7.5. A **morphological analyzer** proposes headwords and grammatical features for a word. My rule used a lemma only when the returned analyses yielded one distinct lemma made up of letters. Otherwise it kept the normalized surface form. The rule ran on both the query and the article index with Vabamorf’s contextual disambiguation disabled. [Scoring code](score.py) · [Analyzer settings](PROTOCOL.md#compare-and-report) · [EstNLTK reference paper](https://aclanthology.org/2020.lrec-1.884/)

## Results

Each method column shows how many searches put the intended article in the first ten, followed by **mean reciprocal rank at 10 (MRR@10)**. That measure gives 1 for a target in first place, 1/2 for second place, and zero outside the first ten. I used the last position for tied targets and averaged the credit across the searches in each row. [Saved aggregate results](results.json#L31-L89)

| Query type | Surface-form BM25 | Lemmatized BM25 |
| --- | ---: | ---: |
| Exact title | 12 of 12 · 0.896 | 12 of 12 · 0.903 |
| Inflected form meaning “in” | 0 of 12 · 0.000 | 11 of 12 · 0.819 |
| Edit-matched nonword | 0 of 12 · 0.000 | 0 of 12 · 0.000 |

Lemmatized BM25 put all six targets in the simple *-s* group first. In the other spelling group, it put five of six targets in the first ten, with three in first place. Both methods put ten of the 12 exact titles first. The 12 nonword controls returned zero results in both methods. [Results by spelling group](results.json#L90-L206) · [Per-query results](results.json)

| Typed query | Surface-form BM25 | Lemmatized BM25 | Meaning |
| --- | --- | --- | --- |
| *majas* | 0 results | Searched *maja*. *Maja* ranked first. | in the house |
| *keeles* | 10 results. *Keel* was absent. | Searched *keel*. *Keel* ranked third. | in a language |
| *lörtsis* | 0 results | Kept *lörtsis*. Still 0 results. | in slush |

The *lörtsis* case exposes a second failure. The treebank phrase *põlvini lörtsis* means “knee-deep in slush.” Given only *lörtsis*, Vabamorf proposed the noun lemma *lörts* (“wet snow”) and the verb lemma *lörtsima* (“to spoil”). The fallback kept the surface form, so the query still missed. [*majas* trace](results.json#L750-L783) · [*keeles* trace](results.json#L1208-L1243) · [*lörtsis* trace](results.json#L1322-L1372) · [Treebank examples](PROTOCOL.md#treebank-examples)

## What the results cover

The results measure recovery of one reviewed target per query. The set was selected to reproduce surface-form target misses, so the recovery count applies to this failure fixture. It measures the combined effect of applying lemmatization to indexed text and queries. The other returned pages were unjudged, and the two spelling groups are small. To choose a search configuration for a release, I’d compare it with the deployed baseline on representative queries and judge the top results for relevance. [Frozen inputs](fixture.json) · [Per-query results](results.json)

Elasticsearch documents an Estonian **stemming** pipeline, which reduces words to search stems. The GliLem paper compares stemming and lemmatization on a translated entity-search collection. This study contributes a small regression test with traces from the analyzer output to the assigned article’s rank. [Elasticsearch Estonian analyzer](https://github.com/elastic/elasticsearch/blob/main/docs/reference/text-analysis/analysis-lang-analyzer.md#estonian-analyzer) · [GliLem paper](https://aclanthology.org/2025.nodalida-1.10/)

## How I’d use the test set

Before changing an analyzer or a normalization rule, I’d replay three checks.

- **Exact titles.** Compare each target’s rank to the saved baseline to catch regressions in searches that already work.
- **Attested forms.** Check whether expected matches still surface, and inspect the saved readings and query terms when a rank changes. Keep *lörtsis* as a known miss and judge the pages a proposed fix adds.
- **Nonword controls.** Investigate new matches for the edit-matched cases before accepting a broader matching rule.

These checks cover failure modes a team can reproduce. The follow-up holds the index fixed and examines whether expanding ambiguous queries adds useful pages. [Frozen inputs](fixture.json) · [06 · Estonian query expansion](../06-etwiki-query-expansion/README.md)

## Reproduce the comparison

Run this from the repository root with Python 3.12, Bash, and `curl`. The setup downloads and verifies the pinned source files, including a Wikimedia XML dump of about 339 MB. It builds the corpus from the saved sense decisions. Two `cmp` checks compare the rebuilt fixture and results with the saved files. Each check is silent when the files match byte for byte. [Shared setup](prepare_replay.sh) · [Sources, licenses, and scoring rules](PROTOCOL.md)

```sh
(
  set -e
  base=experiments/01-fiwiki-retrieval
  study=experiments/05-etwiki-retrieval
  run_dir=$(mktemp -d)
  bash "$study/prepare_replay.sh" "$run_dir"
  MPLCONFIGDIR="$run_dir/mplconfig" PYTHONPATH="$base/work:$base/retrieval" \
    "$run_dir/.venv/bin/python" -B "$study/score.py" \
    "$run_dir/fixture.json" "$run_dir/corpus.jsonl" "$run_dir/results.json"
  cmp "$study/results.json" "$run_dir/results.json"
  printf 'Verified results in %s\n' "$run_dir"
)
```

I verified the computation from the pinned source files on Apple silicon macOS with Python 3.12.3. Wikimedia contributors supplied the article openings. UD Estonian-EDT supplied the word forms and reference lemmas. The protocol links the snapshot, treebank revision, and license information. The fixture records the individual source revisions and annotations. [Sources](PROTOCOL.md#sources) · [Treebank examples](PROTOCOL.md#treebank-examples) · [Frozen fixture](fixture.json)

## Why Estonian?

I’ve studied Estonian, and this project gave me a reason to return to it. After testing word forms in Finnish, I wanted to see which search problems would recur in another Finnic language. [Finnish retrieval study](../01-fiwiki-retrieval/README.md) · [Oxford Guide to the Uralic Languages](https://academic.oup.com/book/43672/chapter-abstract/366303229)

## Estonian follow-ups

- **06 · Query expansion for ambiguous Estonian searches.** I kept this index fixed and let the search try the surface form and Vabamorf’s candidate lemmas. *Lörts* moved to first place. I also checked the relevance of the added results for three fresh searches. [Estonian query expansion experiment](../06-etwiki-query-expansion/README.md)
- **07 · Search with short and long Estonian word forms.** I tested five pairs, including *perre* and *peresse*, which can both mean “into the family.” Both forms in each pair used the same lemma as the search term and gave the intended article the same rank. [Short and long word forms experiment](../07-etwiki-illatives/README.md)
- **08 · Comparative study of Finnish and Estonian tokenization.** I reused the 12 Estonian inessive pairs to check what two tokenizers do with the same words. Two Estonian forms got the same number of tokens from each tokenizer with different splits at the grammatical ending. [Comparative tokenization study](../08-fi-et-tokenization/README.md) · [July Estonian research notes](https://github.com/gertruderocks/multilingual-evaluation-lab/blob/46058ba391916628460e5c62aa2232191b4612ac/docs/languages/estonian.md#future-experiments)
- **09 · Wording changes in Estonian search.** I held the intended article fixed and used alternatives with documented English or Russian sources. Three of ten new alternative wordings returned zero results in exact-word search. [Wording study](../09-etwiki-wording/README.md) · [Earlier notes on language contact](https://github.com/gertruderocks/multilingual-evaluation-lab/blob/184f0d6857cc8cd96b5b943e2e5dff7aff99db66/docs/comparative-methodology.md#language-contact)

I also want to return to analyzer disagreements, especially for compounds. My summer notes have two other questions for later. Can an Estonian query find a relevant article written in Finnish or Russian? Do multilingual embeddings reflect shared ancestry and historical borrowing in different ways? [Archived Estonian language profile](https://github.com/gertruderocks/multilingual-evaluation-lab/blob/46058ba391916628460e5c62aa2232191b4612ac/docs/languages/estonian.md#future-experiments)
