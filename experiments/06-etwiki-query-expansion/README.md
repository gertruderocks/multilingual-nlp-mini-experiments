<a name="mini-experiment-6--query-expansion-for-ambiguous-estonian-searches"></a>

# Mini-experiment 06 · Query expansion for ambiguous Estonian searches

When a keyword search misses a page because the typed word has several possible dictionary forms, one fix is to search those forms too. I tested whether this **query expansion** recovered intended pages and what else it brought into the results. I changed the query rule on a fixed index of 99 Estonian Wikipedia article openings. A search for *lörtsis* (“in slush”) went from returning no pages to ranking *Lörts* first. [Saved *lörtsis* rankings and matched terms](results.json#L3096-L3173)

Two of three fresh targets reached the top ten. A first-pass AI review labeled four of the 14 additions across those top-ten lists relevant and ten off-topic. Nine off-topic additions came from *aastasse*. Its target, *Aasta* (“year”), tied for 22nd–23rd behind pages that used the same word in dates or statistics. [Saved *aastasse* rankings and matched terms](results.json#L3342-L3510) · [Relevance counts for the fresh searches](relevance-results.json#L55-L82)

## How I tested it

Both query rules searched the same index built from the December 1, 2026 Estonian Wikipedia snapshot. I ignored letter case throughout and used Vabamorf, an Estonian word-form analyzer, on the article openings. The index used the dictionary form when the analyzer gave one distinct form made up of letters. Otherwise it kept the word’s original spelling. Both rules used the same settings for BM25, a keyword scoring method. [Protocol](PROTOCOL.md) · [Scoring code](compare.py)

- **Baseline.** I applied the same rule to the query as to the indexed words. Vabamorf proposed both *lörts* (“wet snow”) and *lörtsima* (“to spoil”), so the search kept *lörtsis*. [Estonian Language Institute’s entries for *lörts*](https://sonaveeb.ee/search/unif/dlall/dsall/l%C3%B6rts/1/est) and [*lörtsima*](https://sonaveeb.ee/search/unif/est/eki/l%C3%B6rtsima/1/est)
- **Expansion.** I searched for the typed word and each distinct dictionary form made up of letters. A page received its highest score across those terms, so matching more than one term earned no extra credit.

I treated *lörtsis* as a known miss and checked that all 36 searches from the earlier comparison reproduced their saved results. For fresh cases, I looked for singular noun forms in the pinned Estonian Dependency Treebank test split. The annotated dictionary form had to match a title, appear in the article opening, and be one of at least two dictionary forms the analyzer proposed. The opening had to use the same sense as the source sentence and omit the typed form. Four forms across three previously unused target pages passed. I took one form per page in a fixed order and froze the three queries before scoring. [Earlier comparison](../05-etwiki-retrieval/README.md) · [Selection code](select_queries.py) · [Sense decisions](sense-reviews.json) · [Frozen queries](fresh-queries.json)

## Target ranks

**Unranked** means the intended article received no positive score. The search could still return other pages. I report the last position in a tie. The first row is the previously observed miss. The other three are fresh searches.

| Query and intended meaning | Intended article | Baseline rank | Expanded rank |
| --- | --- | ---: | ---: |
| *lörtsis*, “in slush” | *Lörts* | Unranked | 1 |
| *lumme*, “into the snow” | *Lumi* | Unranked | 1 |
| *talus*, “at the farm” | *Talu* | Unranked | 1 |
| *aastasse*, as in “from year to year” | *Aasta* | Unranked | 23 |

For the three fresh searches, **mean reciprocal rank at 10 (MRR@10)** rose from 0.000 to 0.667. It awards 1 for first place, 1/2 for second place, and zero outside the first ten, then averages across searches. The baseline and expansion produced identical target ranks and top-ten lists for the other 35 queries I replayed from the earlier comparison. [Saved summary and per-query results](results.json)

## What else turned up?

I pooled the two top-ten lists for each query and gave an AI reviewer the intended meaning and each article opening in page-ID order. I withheld the methods, scores, and ranks. The reviewer marked an opening relevant when it substantially covered the intended topic. For example, an article on precipitation qualified for *lumme* because it described forms of snow. I counted entries per query, so the same page could receive different labels for different queries. [Relevance criteria](PROTOCOL.md#review-the-first-ten-results) · [Labels and reasons](relevance-labels.csv)

| Searches | Relevant entries added | Off-topic entries added |
| --- | ---: | ---: |
| Earlier miss (*lörtsis*) | 1 | 0 |
| Three fresh searches | 4 | 10 |

Expansion filled empty slots in all four top-ten lists. The only result returned at baseline, a military-unit article that used *aastasse* in a date, stayed in its list. [Relevance counts](relevance-results.json)

For *aastasse*, expansion returned 36 matches. The reviewer labeled all ten displayed openings off-topic for the year as a unit of time. All nine added entries matched the intended form *aasta*. One also matched *aastane*, another dictionary form the analyzer proposed. Biographies and place articles used *aasta* to date events, and the precipitation article used it in climate statistics. This one search accounted for nine of the ten off-topic additions across the fresh queries. [Saved *aastasse* rankings and matched terms](results.json#L3342-L3510)

## What the results cover

The scorer measured where each assigned page ranked. One exploratory AI review of 16 query–page pairs supplied the relevance counts. I selected the fresh cases because the analyzer already offered the intended dictionary form. The study shows what expansion changed on four selected searches in this collection.

For a release review, I’d keep *lörtsis* as a case where expansion recovers the target and *aastasse* as a case where a correct dictionary form brings in off-topic results. Before enabling the rule more broadly, I’d test representative Estonian queries, including searches that already return good results, and have reviewers independently judge what enters and leaves the top ten.

## Reproduce the comparison

Run this block from the repository root with Python 3.12, Bash, and `curl`. The [shared setup](../05-etwiki-retrieval/prepare_replay.sh) builds the index inputs from the pinned Wikipedia snapshot and treebank, including a Wikimedia XML dump of about 339 MB. The replay rebuilds the query fixture and ranks, then recalculates the relevance counts from the saved labels. `cmp` is silent when the files match byte for byte.

```sh
(
  set -e
  base=experiments/01-fiwiki-retrieval
  prior=experiments/05-etwiki-retrieval
  study=experiments/06-etwiki-query-expansion
  run_dir=$(mktemp -d)
  bash "$prior/prepare_replay.sh" "$run_dir"
  python="$run_dir/.venv/bin/python"
  export MPLCONFIGDIR="$run_dir/mplconfig" PYTHONPATH="$base/work:$base/retrieval:$prior"

  "$python" -B "$study/select_queries.py" "$run_dir/fixture.json" \
    "$run_dir/corpus.jsonl" "$run_dir/et_edt-ud-test.conllu" "$run_dir/fresh-queries.json" \
    --reviews "$study/sense-reviews.json"
  cmp "$study/fresh-queries.json" "$run_dir/fresh-queries.json"

  "$python" -B "$study/compare.py" "$run_dir/fixture.json" "$run_dir/corpus.jsonl" \
    "$prior/results.json" "$run_dir/fresh-queries.json" "$run_dir/exp06-results.json"
  cmp "$study/results.json" "$run_dir/exp06-results.json"

  "$python" -B "$study/review.py" "$run_dir/exp06-results.json" \
    "$run_dir/relevance-results.json" --labels "$study/relevance-labels.csv"
  cmp "$study/relevance-results.json" "$run_dir/relevance-results.json"
  printf 'Verified results in %s\n' "$run_dir"
)
```

To recreate the review packet, use the directory printed above. Run `review.py` with the replayed rankings, a new output path, and `--corpus` pointing to `corpus.jsonl` in that directory. The packet contains the openings. The intended meanings are in the target-rank table above. [Relevance code](review.py)

## Next steps

- **Check which results expansion displaces.** Add ambiguous searches whose intended articles already rank in the top ten. Compare the pages that enter and leave to see whether expansion pushes useful results down.
- **Test whether a short phrase helps.** On the same index, compare *aastasse* with a search that specifies the year as a unit of time. Check whether pages that explain the unit rank above pages that use *aasta* in dates.

<a name="experiment-7--short-and-long-word-forms"></a>

### Experiment 07 · Short and long word forms

In this experiment, the baseline kept *lörtsis* because Vabamorf returned two dictionary forms. That choice raises a question about consistency. **Does search give the intended article the same rank when a reader uses either of two grammatical forms with the same meaning?**

In 07, I compare pairs such as *perre* and *peresse* (“into the family”), using one index for both forms and one intended article per pair. I record the analyzer’s readings, the terms each search uses, and the article’s rank for each form. This lets me trace any difference in rank back to the query terms. [Short and long word forms experiment](../07-etwiki-illatives/README.md)
