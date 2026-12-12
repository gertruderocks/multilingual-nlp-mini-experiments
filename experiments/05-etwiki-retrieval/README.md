# Mini-experiment #5 · Can search find Estonian articles when words change form?

An Estonian reader can type a valid inflected word and miss the intended page when the page uses its dictionary form. I built a fixed test set for that failure using the opening text of 99 Estonian Wikipedia articles. I chose 12 inflected queries whose typed forms were absent from their target openings, so exact-word search was expected to miss those targets. **Dictionary-form search put 11 of the 12 in the top ten, including nine in first place.** [Results by query type](results.json#L31-L89)

For example, an exact-word search for *majas* (“in the house”) returned no pages. The dictionary-form search used *maja* (“house”) and ranked the intended article, *Maja*, first. [Saved *majas* rankings](results.json#L750-L783)

## How I tested it

I tested singular noun forms that express “in,” known as the **inessive**. Adding *-s* to *maja* gives *majas*, which means “in the house.” The form *toas* (“in the room”) also ends in *-s*, but removing the ending leaves *toa*. A search still has to connect that form to *tuba* (“room”). I chose six targets for which the inflected spelling just adds *-s* and six for which other letters also change or appear. [Treebank examples for *majas* and *toas*](PROTOCOL.md#treebank-examples)

I found 196 pairs of dictionary forms and inflected spellings in the Estonian Dependency Treebank test split. Their dictionary forms matched titles in the December 1, 2026 Estonian Wikipedia snapshot. A title match can point to the wrong article. The treebank uses *voorus* for a voting round, while the article titled *Voor* describes a glacial hill. I checked the sentence and article opening for the same sense and froze the decisions before scoring. Each target opening contained the title word and omitted the selected inflected form. I added 23 articles linked from the targets and 64 background articles. [Candidate preparation](prepare_candidates.py) · [Sense decisions](sense-reviews.json) · [Frozen inputs](fixture.json)

Each target had three one-word queries. The title *Maja* checked that the article was findable by name. The attested form *majas* tested whether the search connected it to the title. The made-up spelling *Majaz* checked whether a similar spelling change alone led to a match. For each such control, I matched the number, type, and position of character edits and screened the string against the treebank vocabulary and the target opening. [Worked *Maja* example](fixture.json#L160-L182) · [Test design](PROTOCOL.md#build-and-freeze-the-test-set)

Both methods ignored case and used the same articles and settings for BM25, a keyword scoring method.

- **Exact-word search** matched typed words to the words in the article openings.
- **Dictionary-form search** used Vabamorf, an Estonian word-form analyzer, on both the queries and the indexed text. The code substituted a dictionary form when the analyzer returned one distinct form made up of letters. It kept the original word when it had no such unambiguous reading. [Scoring code](score.py) · [Analyzer settings](PROTOCOL.md#compare-and-report)

## Results

Each method column shows how many searches put the intended article in the first ten, followed by **mean reciprocal rank at 10 (MRR@10)**. That measure gives 1 for a target in first place, 1/2 for second place, and zero outside the first ten. I used the last position for tied targets and averaged the credit across the searches in each row. [Saved aggregate results](results.json#L31-L89)

| Query type | Exact-word search | Dictionary-form search |
| --- | ---: | ---: |
| Exact title | 12 of 12 · 0.896 | 12 of 12 · 0.903 |
| Inflected form meaning “in” | 0 of 12 · 0.000 | 11 of 12 · 0.819 |
| Edit-matched made-up word | 0 of 12 · 0.000 | 0 of 12 · 0.000 |

All six searches that just added *-s* put the target first with dictionary-form matching. Five of the six searches with other spelling changes put the target in the first ten. [Results by spelling group](results.json#L90-L206)

The remaining miss was *lörtsis*. The source phrase *põlvini lörtsis* means “knee-deep in slush.” Vabamorf saw *lörtsis* on its own and offered two dictionary forms, *lörts* (“wet snow”) and *lörtsima* (“to spoil”). The search kept *lörtsis* and returned no pages. [Treebank example for *lörtsis*](PROTOCOL.md#treebank-examples) · [Sense decision](sense-reviews.json#L89-L95) · [Saved *lörtsis* rankings](results.json#L1322-L1372)

## What the results cover

The results measure where each search ranks one page whose meaning I checked in advance. Two exact-word searches for inflected forms returned other pages even though they missed their targets. Both methods returned zero pages for every made-up word in this set. A release decision about Estonian search quality would also need relevance judgments for the other results and for representative queries. [Per-query results](results.json)

## How I’d use the test set

I’d replay these cases before and after a change to Estonian word normalization. I’d review any drop in rank for a previously recovered page and any new match for a made-up word. I’d keep *lörtsis* in the set as a known miss. If a rule change recovers the target, the saved analyzer readings and query terms help explain why. I’d then check what other pages the change brings back. [Frozen inputs](fixture.json) · [Follow-up relevance check](../06-etwiki-query-expansion/README.md)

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

I verified the computation from the pinned source files on Apple silicon macOS with Python 3.12.3. The extracted article text stays in the temporary directory.

## Why Estonian?

I’ve studied Estonian, and this project gave me a reason to return to it. After testing word forms in Finnish, I wanted to see which search problems would recur in another Finnic language. [Finnish retrieval study](../01-fiwiki-retrieval/README.md) · [Oxford Guide to the Uralic Languages](https://academic.oup.com/book/43672/chapter-abstract/366303229)

## Estonian follow-ups

- **#6 · Query expansion for ambiguous Estonian searches.** I kept this index fixed and let the search try the typed form and Vabamorf’s candidate dictionary forms. *Lörts* moved to first place. I also checked the relevance of the added results for three fresh searches. [Estonian query expansion experiment](../06-etwiki-query-expansion/README.md)
- **#7 · Search with short and long Estonian word forms.** I tested five pairs, including *perre* and *peresse*, which can both mean “into the family.” Both forms in each pair used the same dictionary search term and gave the intended article the same rank. [Short and long word forms experiment](../07-etwiki-illatives/README.md)
- **#8 · Comparative study of Finnish and Estonian tokenization.** I’ll build pairs of dictionary and inflected forms from sources in each language. I’ll put the pairs through the same tokenizers and compare how token counts and splits change when the words take forms that express a similar grammatical relationship. [Comparative studies roadmap](../../README.md#comparative-studies) · [July Estonian research notes](https://github.com/gertruderocks/multilingual-evaluation-lab/blob/46058ba391916628460e5c62aa2232191b4612ac/docs/languages/estonian.md#future-experiments)
- **#9 · English and Russian influence on Estonian search.** I’ll compare three ways to phrase the same search in Estonian. I’ll start with a reference wording and use matched variants based on documented examples of English and Russian influence. The first test will focus on one kind of change, such as wording borrowed through translation, and track the rank of the same intended page. [Earlier notes on language contact](https://github.com/gertruderocks/multilingual-evaluation-lab/blob/184f0d6857cc8cd96b5b943e2e5dff7aff99db66/docs/comparative-methodology.md#language-contact)

I also want to return to analyzer disagreements, especially for compounds. My summer notes have two other questions for later. Can an Estonian query find a relevant article written in Finnish or Russian? Do multilingual embeddings reflect shared ancestry and historical borrowing in different ways? [Archived Estonian language profile](https://github.com/gertruderocks/multilingual-evaluation-lab/blob/46058ba391916628460e5c62aa2232191b4612ac/docs/languages/estonian.md#future-experiments)
