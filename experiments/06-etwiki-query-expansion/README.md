<a name="mini-experiment-6--query-expansion-for-ambiguous-estonian-searches"></a>
<a name="mini-experiment-06--query-expansion-for-ambiguous-estonian-searches"></a>

# 06 · Query expansion for ambiguous Estonian searches

An Estonian keyword search returned nothing for *lörtsis* (“in slush”). The analyzer proposed two **lemmas** (dictionary headwords), and the baseline fell back to the typed form. Expanding the query to both candidates put *Lörts* first. For *aastasse*, as in “from year to year,” expansion added nine off-topic pages to the first ten. All nine matched the intended lemma, *aasta* (“year”). I built a replay to inspect both effects before changing a search default. [Slush ranks](results.json#L3096-L3173) · [Year ranks](results.json#L3342-L3510)

## How I tested it

I held the index, BM25 scoring settings, and 99 Estonian Wikipedia article openings fixed. The index was built with **lemmatization** using Vabamorf through EstNLTK. The search adapter used a lemma when the morphological analyses yielded exactly one distinct alphabetic lemma. Otherwise it indexed the surface form. Both query rules used Unicode normalization (NFC) and case folding. The experiment varied the terms used to query that index. [Frozen index inputs](../05-etwiki-retrieval/fixture.json) · [Protocol](PROTOCOL.md)

| Query rule | What it sent to BM25 for *lörtsis* |
| --- | --- |
| Baseline used the same lemmatization and surface-form fallback as the index | *lörtsis*, because Vabamorf proposed *lörts* and *lörtsima* |
| Lexical query expansion kept the surface form and added each distinct alphabetic candidate lemma | *lörtsis*, *lörts*, *lörtsima* |

Any query term could match. For each page I kept the highest BM25 term score, so matching additional terms earned no extra credit. This is the same score-combination rule that Elasticsearch documents for `dis_max` with a zero tie breaker. Here it operates on terms derived from one Estonian query word. [Scoring code](compare.py) · [Elasticsearch `dis_max`](https://www.elastic.co/docs/reference/query-languages/query-dsl/query-dsl-dis-max-query)

I replayed all 36 searches from 05 and treated the observed *lörtsis* miss as a diagnostic. For new cases, I used the pinned Estonian Dependency Treebank to find singular noun forms for which Vabamorf offered at least two distinct alphabetic candidate lemmas. The annotated lemma had to match an unused article title, the opening had to cover the same sense and contain the lemma, and the query surface form had to be absent from that opening. Four candidates across three articles met these conditions. I froze one per article before scoring. [05 baseline](../05-etwiki-retrieval/README.md) · [Selection code](select_queries.py) · [Sense decisions](sense-reviews.json) · [Fresh queries](fresh-queries.json)

## Target ranks

| Query | Intended article | Baseline rank | Expanded rank | English gloss |
| --- | --- | ---: | ---: | --- |
| *lörtsis* | *Lörts* | Unranked | 1 | in slush |
| *lumme* | *Lumi* | Unranked | 1 | into the snow |
| *talus* | *Talu* | Unranked | 1 | at the farm |
| *aastasse* | *Aasta* | Unranked | 23 | as in “from year to year” |

The first row is the known miss. The other three were fresh targets. **Unranked** means that the target received no positive score. Other pages could still appear. I report the last position in a tie. The three fresh targets went from zero to two in the first ten. **Mean reciprocal rank at 10 (MRR@10)** rose from 0.000 to 0.667. The metric takes the reciprocal of each target's rank within the first ten, counts targets outside that cutoff as zero, and averages across queries. All 35 other replayed searches kept their target ranks and displayed top-ten lists. [Summary and ranked results](results.json)

## What else turned up?

For the known miss and the three fresh queries, I pooled both top-ten lists. An AI reviewer read the intended meaning and 16 query–article pairs in page-ID order, with query rule, scores, and ranks hidden. An article counted as relevant if its opening substantially covered the intended topic. I recorded which judged pages entered or left the first ten. [Relevance criteria](PROTOCOL.md#review-the-first-ten-results) · [Judgments and reasons](relevance-labels.csv)

| Query group | Relevant entries added | Off-topic entries added | Entries displaced |
| --- | ---: | ---: | ---: |
| Known miss | 1 | 0 | 0 |
| Three fresh queries | 4 | 10 | 0 |

The effect depended on the intent. For *lumme*, the search added the snow article, a slush article, and a precipitation article that explained snowfall. All three were judged relevant. For *talus*, it put the farm article first and added a street article that mentioned a farm while explaining the street name. [Snow ranks](results.json#L3174-L3254) · [Farm ranks](results.json#L3255-L3341) · [Relevance counts](relevance-results.json)

For *aastasse*, the baseline returned *Special Air Service*, whose opening used the surface form in a date. Expansion kept that page and added nine others to the first ten. All nine matched *aasta*, the intended lemma, and one also matched the other candidate lemma, *aastane*. The top result was *Sademed* (“precipitation”), which used years to report climate statistics. The article defining the year as a unit of time tied for positions 22–23. The analyzer supplied the intended lemma, but matching it also surfaced incidental uses of the word. [Rankings and matched terms](results.json#L3342-L3510) · [Year relevance labels](relevance-labels.csv#L8-L17)

## What the results cover

The test gives a search team two checks to carry into a release evaluation. Preserve the recovery from zero results for *lörtsis* and inspect results that use a correct lemma in passing, as in *aastasse*. This fixture selected cases where the analyzer already offered the intended lemma, and the relevance counts come from one exploratory AI review of article openings. Expansion filled empty slots on these test cases, so the run gives limited evidence about what happens when an existing top ten is already useful.

I’d widen the fixture to representative Estonian queries with known useful results, have Estonian-speaking reviewers independently grade the pooled results, and check useful results displaced as well as recovered targets. GOV.UK’s Search API documents a related production practice. It scores rankings against manually graded documents before evaluating a change with users. [GOV.UK rank evaluation](https://docs.publishing.service.gov.uk/repos/search-api/search-quality-metrics.html)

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

In 06.1, I added a context word to *aastasse* and held the query text fixed when comparing matching either or both expanded term groups. A word taken from the *Aasta* page moved it from a tie for 22nd–23rd to second under both rules. Requiring both groups still left a precipitation article first and excluded useful slush and snow articles on two other queries. [06.1 · When context words help Estonian query expansion](context-queries/README.md)

For a release check, I’d widen the test to ambiguous searches that already show useful results. I’d measure which pages enter and leave the first ten on fresh queries and ask Estonian-speaking reviewers to judge the changes.

<a name="experiment-7--short-and-long-word-forms"></a>

### Experiment 07 · Short and long word forms

Short and long forms such as *perre* and *peresse* (“into the family”) give another test of analyzer behavior. I traced each form through the analyzer, query terms, and intended article’s rank on a fixed index. [Short and long word forms](../07-etwiki-illatives/README.md)
