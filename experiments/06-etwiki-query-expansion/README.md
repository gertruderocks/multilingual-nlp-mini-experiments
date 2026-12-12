# Mini-experiment #6 · Query expansion for ambiguous Estonian searches

In [experiment #5](../05-etwiki-retrieval/README.md), a search for *lörtsis* (“in slush”) returned no articles. I kept the same 99 Estonian Wikipedia article leads and let the search try the dictionary forms *lörts* (“wet snow”) and *lörtsima* (“to spoil”) alongside the typed word. The intended article, *Lörts*, came first. [Saved comparison](results.json) · [Estonian Language Institute entries for *lörts*](https://sonaveeb.ee/search/unif/dlall/dsall/l%C3%B6rts/1/est) and [*lörtsima*](https://sonaveeb.ee/search/unif/est/eki/l%C3%B6rtsima/1/est)

On three fresh ambiguous searches, expansion put two targets in the first ten. The third, *Aasta* (“year”), reached 23rd. It competed with articles that used the same dictionary form in dates.

## How I tested it

I changed the query while keeping the article revisions, dictionary-form index, and BM25 scoring settings fixed. I checked that all 36 original searches reproduced the saved results from #5. [Protocol](PROTOCOL.md) · [Scoring code](compare.py)

- **Baseline.** If Vabamorf gave one distinct dictionary form made up of letters, I searched for it. If it gave several or none, I kept the typed word.
- **Expansion.** I searched for the typed word and each distinct dictionary form made up of letters. Each page received its highest BM25 score across those terms.

To find fresh queries, I looked for singular noun forms in the same pinned Estonian Dependency Treebank test split. Each form had to produce multiple possible dictionary forms, including one that matched a title in the index. I checked that the source sentence and the article lead used the same sense and that the typed word was absent from the lead. Four forms across three previously unused target pages passed. I selected one form per target in a fixed order, which chose *lumme* over *lumeta* for *Lumi*. I froze the three queries before scoring. [Selection code](select_queries.py) · [Sense decisions](sense-reviews.json) · [Frozen queries](fresh-queries.json)

## Target ranks

| Query | Meaning in the source sentence | Intended article | Baseline → expansion |
| --- | --- | --- | --- |
| *lörtsis* | In slush | *Lörts* | Unranked → 1 |
| *lumme* | Into the snow | *Lumi* | Unranked → 1 |
| *talus* | At the farm | *Talu* | Unranked → 1 |
| *aastasse* | Part of “from year to year” | *Aasta* | Unranked → 23 |

The first row is the earlier miss that prompted the study. For the three fresh searches, mean reciprocal rank at ten rose from 0.000 to 0.667. That measure awards 1 for first place, 1/2 for second place, and zero outside the first ten. I used the last position in a tie. The other 11 original inflected searches, 12 exact titles, and 12 made-up words kept their original target ranks and result lists. [Per-query ranks and matches](results.json)

## What else turned up?

I used an AI reviewer for a first-pass relevance check of the 16 query–page pairs in the pooled first-ten results. The reviewer saw the intended topic and each article lead in page-ID order, with the method and rank hidden. The labels count articles that substantially cover the topic, including a result about precipitation that explains specific forms of snow. These are exploratory judgments from the leads. [Relevance criteria](PROTOCOL.md#review-the-first-ten-results) · [Labels and reasons](relevance-labels.csv)

| Queries | Relevant pages added | Off-topic pages added |
| --- | ---: | ---: |
| Earlier miss (*lörtsis*) | 1 | 0 |
| Three fresh searches | 4 | 10 |

The expansions filled empty slots in these top-ten lists. The one page already returned, a military-unit article that used *aastasse* in a date, stayed in the results. No pages left the lists. [Relevance counts](relevance-results.json)

For *aastasse*, all nine new top-ten results matched the intended dictionary form *aasta*. Biographies and places used it to date events, while the precipitation article used it in climate statistics. The search found more pages containing the right word, but all ten leads returned for this query were off-topic for a reader looking for the year as a unit of time. [Query terms and matched pages](results.json)

These results describe four selected searches on the same small collection of article leads. The fresh queries were chosen for ambiguous analyzer readings where a title match was already possible. A larger result set would need more independent queries and relevance judgments to estimate how often expansion helps or adds noise.

## Reproduce the comparison

Run the [setup and replay for experiment #5](../05-etwiki-retrieval/README.md#reproduce-the-comparison) from the repository root. Keep its temporary directory and the same shell variables. Then run these commands to rebuild the fresh query fixture, replay the ranking comparison, and check the saved relevance counts.

```sh
prior=$study
study=experiments/06-etwiki-query-expansion
python="$run_dir/.venv/bin/python"

MPLCONFIGDIR="$run_dir/mplconfig" PYTHONPATH="$base/work:$base/retrieval:$prior" \
  "$python" -B "$study/select_queries.py" "$run_dir/fixture.json" \
  "$run_dir/corpus.jsonl" "$run_dir/et_edt-ud-test.conllu" "$run_dir/fresh-queries.json" \
  --reviews "$study/sense-reviews.json"
cmp "$study/fresh-queries.json" "$run_dir/fresh-queries.json"

MPLCONFIGDIR="$run_dir/mplconfig" PYTHONPATH="$base/work:$base/retrieval:$prior" \
  "$python" -B "$study/compare.py" "$run_dir/fixture.json" "$run_dir/corpus.jsonl" \
  "$prior/results.json" "$run_dir/fresh-queries.json" "$run_dir/exp06-results.json"
cmp "$study/results.json" "$run_dir/exp06-results.json"

"$python" -B "$study/review.py" "$run_dir/exp06-results.json" \
  "$run_dir/relevance-results.json" --labels "$study/relevance-labels.csv"
cmp "$study/relevance-results.json" "$run_dir/relevance-results.json"
```

To recreate the review packet with article leads, run `review.py` with `--corpus "$run_dir/corpus.jsonl"` in place of `--labels` and use a fresh output path. The packet stays in the temporary directory. [Relevance code](review.py)
