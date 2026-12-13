# 06.1 · When context words help Estonian query expansion

An Estonian search for *aastasse* can run into two problems. The analyzer offers several **lemmas** (dictionary headwords), and the intended lemma *aasta* occurs in dates and statistics even when a page never explains what a year is. In the original comparison, lexical query expansion found the assigned *Aasta* article but tied it for 22nd–23rd. I tested whether adding a topic word helped, and whether requiring a match on that word or one of its candidate lemmas was a safe default. [Original query expansion study](../README.md) · [Frozen query inputs](queries.json)

A context word taken from *Aasta* improved its rank. Requiring both word groups also removed the slush and snow articles, each of which had ranked first when either group could match. I would use the optional rule as the baseline for a broader evaluation and keep those losses as regression cases. [Per-query ranks, scores, and matched terms](results.json)

## Two changes to the search

I reused 99 Estonian Wikipedia article openings, their lemmatized BM25 index, and the analyzer settings from the original study. After Unicode normalization (NFC) and case folding, each query word forms a term group containing its surface form and the distinct alphabetic lemmas proposed by Vabamorf. The score for a page within a group is the highest BM25 score among its matching terms. The search sums the group scores.

1. **Reformulate the query.** Start with the expanded single word. Add a topic word and allow a page to match either term group (Boolean OR).
2. **Change the match rule.** Keep the two words and their expansions fixed. Require a page to match both term groups (Boolean AND).

The first comparison changes what the reader tells search. The second changes what search requires. Terms can match anywhere in the same article opening, regardless of their order or distance apart. [Protocol](PROTOCOL.md) · [Scorer](run.py) · [Elasticsearch Boolean query clauses](https://github.com/elastic/elasticsearch/blob/main/docs/reference/query-languages/query-dsl/query-dsl-bool-query.md)

## What happened

The comparison reports the last position in a tie. A dash means the intended page did not score under that rule, or that the probe had no single-word comparison. The count in the last column is the number of documents matched by the two-word query before limiting the display to ten.

| Query | Assigned page | Single word | Either group | Both groups | Documents matched, either → both | English gloss |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| *aastasse ajavahemik* | *Aasta* | 23 | 2 | 2 | 36 → 2 | into the year + time interval |
| *aastasse ajaühik* | *Aasta* | 23 | 23 | — | 36 → 0 | into the year + unit of time |
| *lörtsis sademed* | *Lörts* | 1 | 1 | — | 2 → 0 | in slush + precipitation |
| *lumme lumesadu* | *Lumi* | 1 | 1 | — | 3 → 1 | into the snow + snowfall |
| *talus põllumajandus* | *Talu* | 1 | 1 | 1 | 5 → 1 | at the farm + agriculture |
| *Claude Shannon* | *Claude Shannon* | — | 1 | 1 | 1 → 1 | Claude Shannon |
| *Jaroslav Holík* | *Jaroslav Holík* | — | 1 | 1 | 1 → 1 | Jaroslav Holík |

For the year query, I deliberately took *ajavahemik* from the assigned article. With that wording, the two-word search moved *Aasta* to second even when either group could match. Requiring both groups removed 34 candidate pages and kept *Sademed* (“precipitation”) first. That page used the matching words to report climate statistics. With the conceptually appropriate cue *ajaühik*, the optional search changed nothing and the required match returned no pages. [Year definition](https://et.wikipedia.org/w/index.php?oldid=6478015) · [Precipitation article](https://et.wikipedia.org/w/index.php?oldid=6737576) · [Scores and matched words](results.json)

The slush example shows a different failure. The relevant article calls slush a kind of precipitation using *sademete*. Vabamorf proposed the lemmas *sade* and *sademed* for both *sademete* and the query word *sademed*. The indexing rule kept the surface form *sademete* because there was more than one distinct candidate lemma. The expanded query group contained only *sademed* and *sade*. Requiring a match from that group excluded a page that covered the right concept. [Slush article](https://et.wikipedia.org/w/index.php?oldid=6491350) · [Query groups](results.json)

In a coverage probe, *lörtsis maine* was intended to mean “tarnished a reputation.” The optional search showed the weather article *Lörts*. The required match showed no pages. I recorded it separately from the assigned-page tasks to distinguish a wrong-looking result from the cost of suppressing results. [Coverage probe](queries.json) · [Returned pages](results.json)

### Relevance of the displayed results

A separate AI reviewer judged the pooled article openings with ranks, scores, and rules hidden. It labeled 24 intent–page pairs as relevant, irrelevant, or unclear. The two year variants share one set of judgments because they ask about the same topic. On the text-aligned year query, the single-word search displayed ten irrelevant pages. The optional two-word search displayed one relevant and nine irrelevant pages. The required match displayed one of each, with the irrelevant page still first. The review grades article openings on these cases. [Relevance labels and reasons](relevance-labels.json) · [Counts for each list](results.json)

## What I would check before changing a default

A broader evaluation should measure which useful results disappear and which off-topic results stay at the top when the search requires a lexical match from every term group. I’d retain the year and precipitation examples as checks for vocabulary mismatch, keep the two personal-name lookups as co-occurrence controls, and use fresh Estonian tasks judged by people who know the subject matter. These eight authored queries illustrate the failure modes on one small collection.

## Replay

Run from the repository root. The shared setup requires Python 3.12, Bash, and `curl`. It retrieves the pinned source data, including a Wikimedia XML dump of about 339 MB, and builds the frozen inputs. The scorer verifies the 39 single-word expanded rankings from 06 before running the new comparisons. [Shared setup](../../05-etwiki-retrieval/prepare_replay.sh)

```sh
(
  set -e
  base=experiments/01-fiwiki-retrieval
  prior=experiments/05-etwiki-retrieval
  study=experiments/06-etwiki-query-expansion
  followup="$study/context-queries"
  run_dir=$(mktemp -d)
  bash "$prior/prepare_replay.sh" "$run_dir"
  export MPLCONFIGDIR="$run_dir/mplconfig" PYTHONPATH="$base/work:$base/retrieval:$prior:$study"
  "$run_dir/.venv/bin/python" -B "$followup/run.py" "$run_dir/fixture.json" \
    "$run_dir/corpus.jsonl" "$study/results.json" "$followup/queries.json" \
    "$followup/relevance-labels.json" "$run_dir/context-results.json"
  cmp "$followup/results.json" "$run_dir/context-results.json"
)
```
