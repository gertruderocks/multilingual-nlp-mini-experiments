<a name="mini-experiment-5--can-search-find-estonian-articles-when-words-change-form"></a>
<a name="mini-experiment-05--can-search-find-estonian-articles-when-words-change-form"></a>
<a name="05--exact-word-and-dictionary-form-search-in-estonian"></a>
<a name="05--surface-form-and-lemmatized-search-in-estonian"></a>

# When ten search results still miss the right article

*How Estonian word forms affect search results*

**Meghan MacKrell** · Estonian search · Experiment 05 · December 2026

[Illustrated case study (PDF, 3 pages)](Meghan-MacKrell-Estonian-Word-Forms.pdf) · [Original research write-up](https://github.com/gertruderocks/multilingual-nlp-mini-experiments/blob/24bd183e97a21d852bf500daafa67ece9002f1e4/experiments/05-etwiki-retrieval/README.md) · [Test protocol](PROTOCOL.md)

In the phrase *eesti keeles* (“in Estonian”), *keeles* is a form of *keel* (“language”). I searched the opening sections of 99 Estonian Wikipedia articles for *keeles*. Ten matched. The article I wanted, *Keel*, was missing.

I ran the search again with the same input. This time, the system converted *keeles* to its dictionary form, *keel*, and applied the same rule to the words in the article text. **The article *Keel* ranked third among 14 results.**

I selected 12 cases, including *keeles*, where exact-word search would miss the intended article. **Dictionary-form search found 11 of the 12 intended articles in the first ten results. Nine ranked first.**

[See the recorded rankings](results.json#L1156-L1243) · [Skip to the proposed documentation check](#can-technicians-find-the-revised-procedure) · [All experiments](../../README.md)

## What changed in the search?

I saved the search terms in a [test file](fixture.json). Both methods searched only the opening text of each article. I used article titles as test queries, but the search index excluded the title field and other metadata.

**Exact-word search** looked for the word as written, ignoring capitalization. The opening of *Keel* contained the word *keel* four times. The word *keeles* was absent.

**Dictionary-form search** applied the same rule to the search term and the article text. When the language tool identified just one dictionary form, the system used it for matching. Otherwise, it kept the original word.

![The opening of Keel had 0 occurrences of keeles as written and 12 occurrences of keel after conversion to dictionary forms. Exact-word search missed Keel among ten results. Dictionary-form search ranked it third among 14.](estonian-keeles.svg)

Would typing *keel* give the same result? With exact-word search, *Keel* ranked fourth out of five. The dictionary-form rule also let the system count other forms of *keel* in the article text.

[Compare the title search and the search for *keeles*](results.json#L1156-L1243) · [Search for *keeles* in detail](results.json#L1208-L1243)

### How one word takes different forms

In Finnish and Estonian, a word ending can express what English conveys with a preposition. The words *talossa* and *majas* are **inflected forms** of *talo* and *maja*. Both use the same grammatical case, the **inessive**.

| English | Finnish | Estonian |
| --- | --- | --- |
| house | *talo* | *maja* |
| in the house | *talossa* | *majas* |

I tested Estonian words only. The Finnish example illustrates the grammar. The English translation depends on context. In one of the Estonian source sentences, *lauas* means “at the table.”

[Estonian case examples](https://universaldependencies.org/et/feat/Case.html) · [Finnish inessive examples](https://www.jkorpela.fi/finnish/Inessive.html) · [Context for *lauas* and *keeles*](sense-reviews.json#L57-L75)

## What happened in 12 selected searches

I wanted to find out which known failures the rule could fix. Each article opening contained the dictionary form of the noun but lacked the form used in the search.

Ten exact-word searches returned no results. A search for *külas* (“in the village”) returned three articles and a search for *keeles* returned ten. Neither found the intended article.

![Where the intended articles ranked with dictionary-form search. Nine ranked first, Tänav ranked second, Keel ranked third and Lörts was missing.](estonian-search-ranks.svg)

The 11 successes show which of these specific failures the rule could fix. I tracked one intended article per search and did not assess the relevance of the other results.

### Why one search still failed

In *põlvini lörtsis* (“knee-deep in slush”), the surrounding words make the meaning clear. Given *lörtsis* alone, the Estonian language tool Vabamorf suggested two possible dictionary forms, *lörts* (“slush”) and *lörtsima* (“to spoil”).

My rule required a single dictionary form. With two possibilities, the system kept *lörtsis* as written. The search still returned no results.

[See the analysis of *lörtsis*](results.json#L1322-L1372) · [Check the source phrase](PROTOCOL.md#treebank-examples) · [What I tried next in Experiment 06](../06-etwiki-query-expansion/README.md)

### When the same word has a different meaning

Before I scored the searches, I compared the meaning of each word in its source sentence with the opening of the proposed article. Here are two cases I excluded from the test.

| Word | Meaning in the source sentence | Subject of the proposed article |
| --- | --- | --- |
| *voorus* | A round of voting | A hill formed by a glacier |
| *televiisoris* | Quiz shows on television | A television set |

Counting either article as the right answer would have rewarded the search system for returning the wrong information.

[Review the decisions and reasons](sense-reviews.json#L77-L88)

## Can technicians find the revised procedure?

Third place counted as a success in my search test. Would it be good enough for a technician looking for an approved work instruction?

**Proposed check.** In this hypothetical example, a team moves the guide *Filter check* to a new template and renames it *P-20 air filter inspection*. The inspection steps stay the same. A technician types “check P-20 filter” into the search box.

1. **Confirm which instruction is correct.** Ask the responsible engineer to confirm the task, equipment model and document number. Record the revision numbers of the current guide and the approved update.
2. **Compare the live site with the publication preview.** Search both versions using the old title, the new title and the technician’s wording. On the live site, check that the current revision appears first. In the preview, check that the newly approved revision appears first.
3. **Check the document and the training link.** Open the first result and verify the task, model and revision. Follow the link in the training material and confirm that it opens the same revision.

**Would I publish the new title?** In the preview, suppose “check P-20 filter” ranks the filter replacement guide first, the old inspection guide second and the revised guide third.

I’d pause the rename and check two metadata fields. Can the search engine match the former title to the revised guide? Does it use revision status to exclude superseded copies?

I’d proceed once the revised guide ranks first in all three preview searches and the training link opens that revision.

The 12 searches using inflected nouns show which search failures the dictionary-form rule could resolve in this collection. To assess its value for technicians, I’d test real queries and observe which instructions people choose.

---

## How I tested it

I used a fixed local collection of opening sections from the December 1, 2026 Estonian Wikipedia snapshot. It contained 12 intended articles, 23 articles linked from them and 64 background articles. I searched only the opening text before the first section heading.

I used Universal Dependencies Estonian-EDT, a collection of sentences annotated with grammatical information (a **treebank**). In the portion reserved for testing, I paired each word form with its dictionary form, or **lemma**. In 196 pairs, the lemma matched a Wikipedia title. I checked meanings before scoring and fixed the article collection and the search terms in advance.

All 12 search terms were singular nouns in the inessive case. Six added *-s* directly to the dictionary form, as in *maja* and *majas*. Six involved other spelling changes. Removing the last letter alone can give the wrong dictionary form. For example, removing *-s* from *toas* (“in the room”) leaves *toa*. The dictionary form is *tuba* (“room”). This additional example illustrates the spelling change and was outside the 12 test cases.

[Source examples for *majas* and *toas*](PROTOCOL.md#treebank-examples) · [Candidate selection](prepare_candidates.py) · [Decisions about meaning](sense-reviews.json) · [Fixed test data](fixture.json)

### Three searches per article

| Search type | Example | What I checked |
| --- | --- | --- |
| Exact title | *Maja* | Can a reader find the article by its title? |
| Inflected noun (inessive) | *majas* | Can a reader find it with a word form from the source text? |
| Invented word | *Majaz* | Does a similar spelling change produce an unintended match? |

I created an invented word for each title by matching the number, type and position of the letter changes in the real word form. I checked each invented word against the treebank vocabulary and the intended article opening. These controls are called **edit-matched nonwords** in the research files.

[Worked *Maja* example](fixture.json#L160-L182) · [Test design](PROTOCOL.md#build-and-freeze-the-test-set)

### How the two methods matched words

I ran the same 36 searches with each method. Both used **BM25**, a method for ranking documents by how well they match a search query. I kept the ranking settings and article collection fixed. Both methods standardized equivalent Unicode characters (NFC normalization) and ignored capitalization (case folding).

- **Exact-word search** (*surface-form BM25*) used the word as written after those two steps.
- **Dictionary-form search** (*lemmatized BM25*) also used Vabamorf through EstNLTK 1.7.5. This tool proposes dictionary forms and grammatical features for a word. I disabled the option that uses context to choose between possible readings. My rule used a dictionary form only if all readings agreed on one form made up entirely of letters. Otherwise it kept the original word after normalization. The rule applied to both the search query and the indexed text.

Mapping a word to its dictionary form is called **lemmatization**. For *lörtsis*, Vabamorf returned three grammatical readings but only two distinct dictionary forms. The noun and adjective readings shared the form *lörts*. The verb reading gave *lörtsima*.

[Scoring code](score.py) · [Analyzer settings](PROTOCOL.md#compare-and-report) · [EstNLTK reference paper](https://aclanthology.org/2020.lrec-1.884/)

## Results

Each cell gives the number of searches that placed the intended article in the first ten results, followed by **mean reciprocal rank at 10 (MRR@10)**. An article in first place scores 1, second place scores ½ and third place scores ⅓. An article scores zero if it ranks below tenth place or is missing. For a tie, I used the last of the tied positions. I averaged these scores across the 12 searches in each row.

| Search type | Exact-word search | Dictionary-form search |
| --- | ---: | ---: |
| Exact title | 12 of 12 · 0.896 | 12 of 12 · 0.903 |
| Inflected noun (inessive) | 0 of 12 · 0.000 | 11 of 12 · 0.819 |
| Invented word | 0 of 12 · 0.000 | 0 of 12 · 0.000 |

Dictionary-form search ranked all six intended articles in the simple *-s* group first. In the other group, five of six appeared in the first ten results and three ranked first. Both methods ranked ten of the 12 intended articles first when I searched by title. Neither returned any results for the 12 invented words.

[Results by search type](results.json#L31-L89) · [Results by spelling group](results.json#L90-L206) · [All recorded rankings](results.json)

| Search term | Exact-word search | Dictionary-form search | Meaning in context |
| --- | --- | --- | --- |
| *majas* | No results | *Maja* ranked first | in the house |
| *keeles* | 10 results, *Keel* missing | *Keel* ranked third | in a language, as in *eesti keeles* (“in Estonian”) |
| *lörtsis* | No results | No results | in slush |

[Results for *majas*](results.json#L750-L783) · [Results for *keeles*](results.json#L1208-L1243) · [Results for *lörtsis*](results.json#L1322-L1372)

## What the results cover

This comparison measures the combined effect of processing the query and the indexed text. Both spelling groups are small. Before recommending a search configuration for release, I’d compare it with the current search configuration using representative queries and review the top results for relevance.

A related approach, **stemming**, reduces words to search stems that may differ from dictionary forms. Elasticsearch documents an Estonian stemming option. The GliLem paper compares stemming and lemmatization on a translated collection for entity search. My test links the language tool’s analysis of each search term to the resulting rank of a specific article.

[Elasticsearch Estonian analyzer](https://github.com/elastic/elasticsearch/blob/main/docs/reference/text-analysis/analysis-lang-analyzer.md#estonian-analyzer) · [GliLem paper](https://aclanthology.org/2025.nodalida-1.10/)

## How I’d use the test set

Before updating how search processes words, I’d repeat three checks.

- **Exact titles.** Compare each intended article’s position with the saved results to detect problems in searches that already work.
- **Word forms from the source text.** If the position changes, inspect the recorded analyses and the terms used for matching. Keep *lörtsis* as a known failure and assess the relevance of any new results.
- **Invented words.** Investigate any new matches before accepting a broader matching rule.

In [Experiment 06](../06-etwiki-query-expansion/README.md), I kept the search index fixed and tested whether expanding searches with more than one possible dictionary form returned useful articles.

## Reproduce the comparison

Run this from the repository root with Python 3.12, Bash, and `curl`. The setup downloads and verifies the pinned source files, including a Wikimedia XML dump of about 339 MB. It builds the article collection from the saved decisions about word meanings. Two `cmp` checks compare the rebuilt test data and results with the saved files. Each check is silent when the files match byte for byte. [Shared setup](prepare_replay.sh) · [Sources, licenses, and scoring rules](PROTOCOL.md)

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

I verified the computation from the pinned source files on Apple silicon macOS with Python 3.12.3. Wikimedia contributors supplied the article openings. UD Estonian-EDT supplied the word forms and reference lemmas. The protocol links the snapshot, treebank revision, and license information. The test data file records the individual source revisions and annotations. [Sources](PROTOCOL.md#sources) · [Treebank examples](PROTOCOL.md#treebank-examples) · [Fixed test data](fixture.json)

## Why Estonian?

I’ve studied Estonian, and this project gave me a reason to return to it. After testing word forms in Finnish, I wanted to see which search problems would recur in another Finnic language. [Finnish retrieval study](../01-fiwiki-retrieval/README.md) · [Oxford Guide to the Uralic Languages](https://academic.oup.com/book/43672/chapter-abstract/366303229)

## Estonian follow-ups

- **06 · Query expansion for ambiguous Estonian searches.** I kept this index fixed and let the search try the surface form and Vabamorf’s candidate lemmas. *Lörts* moved to first place. I also checked the relevance of the added results for three fresh searches. [Estonian query expansion experiment](../06-etwiki-query-expansion/README.md)
- **07 · Search with short and long Estonian word forms.** I tested five pairs, including *perre* and *peresse*, which can both mean “into the family.” Both forms in each pair used the same lemma as the search term and gave the intended article the same rank. [Short and long word forms experiment](../07-etwiki-illatives/README.md)
- **08 · Comparative study of Finnish and Estonian tokenization.** I reused the 12 Estonian inessive pairs to check what two tokenizers do with the same words. Two Estonian forms got the same number of tokens from each tokenizer with different splits at the grammatical ending. [Comparative tokenization study](../08-fi-et-tokenization/README.md) · [July Estonian research notes](https://github.com/gertruderocks/multilingual-evaluation-lab/blob/46058ba391916628460e5c62aa2232191b4612ac/docs/languages/estonian.md#future-experiments)
- **09 · Wording changes in Estonian search.** I held the intended article fixed and used alternatives with documented English or Russian sources. Three of ten new alternative wordings returned zero results in exact-word search. [Wording study](../09-etwiki-wording/README.md) · [Earlier notes on language contact](https://github.com/gertruderocks/multilingual-evaluation-lab/blob/184f0d6857cc8cd96b5b943e2e5dff7aff99db66/docs/comparative-methodology.md#language-contact)

I also want to return to analyzer disagreements, especially for compounds. My summer notes have two other questions for later. Can an Estonian query find a relevant article written in Finnish or Russian? Do multilingual embeddings reflect shared ancestry and historical borrowing in different ways? [Archived Estonian language profile](https://github.com/gertruderocks/multilingual-evaluation-lab/blob/46058ba391916628460e5c62aa2232191b4612ac/docs/languages/estonian.md#future-experiments)
