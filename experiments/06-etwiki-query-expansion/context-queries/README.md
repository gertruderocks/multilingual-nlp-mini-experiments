# 06.1 · When context words help Estonian query expansion

An Estonian Wikipedia search for *aastasse* can find dates and statistics when the reader wants to know what a year is. In Study 06, adding possible **lemmas** (dictionary headwords) such as *aasta* (“year”) to the query placed the assigned article *Aasta* in a tie for 22nd–23rd. Here I tested two changes on the same 99 article openings. First I added a topic word. Then I checked what happened when search required a match for both words or their candidate lemmas. [Original query expansion study](../README.md) · [Frozen query inputs](queries.json) · [All experiments](../../../README.md)

The word *ajavahemik* (“time interval”), chosen from the *Aasta* article itself, moved it to **second place** even when either word could match. Requiring both word groups reduced that query’s matches from **36 to 2** and still ranked a precipitation article first. It also removed the first-ranked assigned articles for two other queries, about slush and snow. I’d keep those three cases to test any change to the matching rule. [Per-query ranks, scores, and matched terms](results.json)

## Two changes to the search

I reused the **BM25** keyword index and Vabamorf word analyzer from Study 06. The index uses a lemma when the analyzer returns a single distinct eligible headword. It otherwise keeps the normalized word form. At query time, **query expansion** makes a **term group** for each word. The group contains the word as written after Unicode normalization and case folding, plus the distinct candidate lemmas made up of letters. An article matches a group if it contains any of those terms in its index. The ranker takes the highest-scoring term per group and adds the group scores.

1. **Add a topic word.** Start with the expanded single word. Add the topic word and allow an article to match either term group (**OR**).
2. **Require both groups.** Keep the two words, their candidate terms, and their scoring fixed. Keep only articles with a match in each group (**AND**).

Terms can match anywhere in the same article opening, regardless of their order or distance apart. The two-word comparison isolates the effect of requiring both groups. [Protocol](PROTOCOL.md) · [Scorer](run.py) · [Elasticsearch Boolean query clauses](https://github.com/elastic/elasticsearch/blob/main/docs/reference/query-languages/query-dsl/query-dsl-bool-query.md)

## What happened

The comparison reports the last position in a tie. In the rank columns, “Unranked” means the assigned page received no positive score under that rule, and “—” marks a name lookup with no single-word comparison. The match counts cover every page that matched before limiting the display to ten.

| Query | Assigned page | Single word | Either group | Both groups | Documents matched, either → both | English gloss |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| *aastasse ajavahemik* | *Aasta* | 23 | 2 | 2 | 36 → 2 | into the year + time interval |
| *aastasse ajaühik* | *Aasta* | 23 | 23 | Unranked | 36 → 0 | into the year + unit of time |
| *lörtsis sademed* | *Lörts* | 1 | 1 | Unranked | 2 → 0 | in slush + precipitation |
| *lumme lumesadu* | *Lumi* | 1 | 1 | Unranked | 3 → 1 | into the snow + snowfall |
| *talus põllumajandus* | *Talu* | 1 | 1 | 1 | 5 → 1 | at the farm + agriculture |
| *Claude Shannon* | *Claude Shannon* | — | 1 | 1 | 1 → 1 | Claude Shannon |
| *Jaroslav Holík* | *Jaroslav Holík* | — | 1 | 1 | 1 → 1 | Jaroslav Holík |

For the year query, I deliberately took *ajavahemik* from the assigned article. With that wording, the two-word search moved *Aasta* to second even when either group could match. Requiring both groups removed 34 candidate pages and kept *Sademed* (“precipitation”) first. That page used the matching words to report climate statistics. With the conceptually appropriate cue *ajaühik*, the optional search changed nothing and the required match returned no pages. [Year definition](https://et.wikipedia.org/w/index.php?oldid=6478015) · [Precipitation article](https://et.wikipedia.org/w/index.php?oldid=6737576) · [Scores and matched words](results.json)

The slush example shows a different failure. The relevant article calls slush a kind of precipitation using *sademete*. Vabamorf proposed the lemmas *sade* and *sademed* for both *sademete* and the query word *sademed*. The indexing rule kept the surface form *sademete* because there was more than one distinct candidate lemma. The expanded query group contained only *sademed* and *sade*. Requiring a match from that group excluded a page that covered the right concept. [Slush article](https://et.wikipedia.org/w/index.php?oldid=6491350) · [Query groups](results.json)

I also used the authored keyword pair *lörtsis maine* to test an intent about damaging a reputation. The optional search showed the weather article *Lörts*. Requiring both groups showed no pages. This probe has no assigned target and tests how each rule behaves when the relevant topic may be missing from the collection. [Coverage probe](queries.json) · [Returned pages](results.json)

### Relevance of the displayed results

An exploratory AI review labeled 24 intent–page pairs as relevant, irrelevant, or unclear, with ranks, scores, and matching rules hidden. The two year variants share one set of judgments because they ask about the same topic. With the cue borrowed from the article, the optional rule displayed one relevant and nine irrelevant pages. The required rule displayed one of each and still put the irrelevant page first. These labels cover the pooled article openings for these prompts. [Relevance labels and reasons](relevance-labels.json) · [Counts for each list](results.json)

## What I would check before changing a default

I’d compare the two rules on fresh Estonian queries and ask Estonian-speaking reviewers to judge useful pages that disappear and off-topic pages that stay at the top. I’d keep the two name lookups as checks that the rule preserves known results when both name tokens are present. This study used eight authored queries on one small collection, including a cue deliberately taken from its target article. It shows how the rules behave in specific cases a team can replay.

## Replay

Run from the repository root. The shared setup requires Python 3.12, Bash, and `curl`. It retrieves the pinned Estonian Wikipedia snapshot and UD Estonian-EDT data, including a Wikimedia XML dump of about 339 MB. The scorer verifies the 39 single-word expanded rankings from 06 before running the new comparisons. [Source credits and licenses](../../05-etwiki-retrieval/PROTOCOL.md#sources) · [Shared setup](../../05-etwiki-retrieval/prepare_replay.sh)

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
