# Mini-experiment 10 · Release review of an Estonian search alias

In an Estonian training portal, employees might type *vebinar* (“webinar”) while help pages use *veebiseminar*. I tested a **one-way query-time alias**, a rule that adds *veebiseminar* as an alternative when the query contains *vebinar*. Two intended guides moved from third to first in the mock portal. A spelling lookup gained an irrelevant registration guide, even though its glossary stayed first. The candidate failed a prespecified offline release check, so I’d hold the blanket rule. [Estonian Language Institute examples](https://eki.ee/teatmik/sulandsonad/) · [Saved results](results.json)

## The result that blocked release

For *vebinar kirjapilt* (“spelling of *vebinar*”), the reader is looking for a glossary entry. I marked the glossary as the only page that answers that question. A result is off-intent if it falls outside the set of pages labeled relevant for that query. [Judgments for the spelling query](fixture.json)

| Rank | Exact-word search | Search with the alias |
| --- | --- | --- |
| 1 | Webinar spelling glossary | Webinar spelling glossary |
| 2 | Archive for the series named “Vebinar 2024” (off-intent) | Archive for the series named “Vebinar 2024” (off-intent) |
| 3 | Empty | Webinar registration guide (new, off-intent) |

The alias increased the number of matching pages from two to eight. The registration guide matched only *veebiseminar*, the term the rule added. It filled an empty slot, so the relevant page kept its rank and no result was displaced. The release check detected the change by comparing which pages appeared in the first three results. [Saved result lists and matched terms](results.json)

## Test design

I used 13 mock Estonian help pages and froze 10 queries covering seven intents before scoring. For each intent, the fixture’s author designated a primary target for target-rank metrics and labeled all pages that would help with the task. These relevance labels identify which returned pages are on intent. The task queries cover registration, playback, and audio troubleshooting. The spelling lookup and a named-event archive both exercise the alias on a query that calls for a literal match. Queries with *veebiseminar*, the inflected form *vebinaril* (“at a webinar”), and an unrelated certificate query check where the alias applies. [Frozen fixture and labels](fixture.json) · [Protocol](PROTOCOL.md)

Both configurations used BM25, a lexical ranking method, over the same index of page titles and bodies. Tokens were normalized to Unicode NFC and case-folded. The alias activates when the normalized query contains the complete token *vebinar* and lacks *veebiseminar*. It keeps the typed term eligible and adds *veebiseminar*. For each page, the scorer takes the larger of the two terms’ BM25 contributions and adds the scores of the remaining query terms. Elasticsearch documents a comparable directional mapping in its explicit synonym rules. [Scoring code](run.py) · [Elasticsearch explicit synonym rules](https://github.com/elastic/elasticsearch/blob/main/docs/reference/text-analysis/analysis-synonym-graph-tokenfilter.md?plain=1#L44-L49)

I also replayed the known *vebinar* miss on a separate set of 125 Estonian Wikipedia openings. The exact-word query returned zero results. With the alias, the intended *Veebiseminar* article was the sole match. This checked whether the rule could recover the motivating case on its original index. [Original vocabulary test](../09-etwiki-wording/README.md#extension-results) · [Wikipedia replay](known-miss.json)

## Mock portal results

| Estonian query | English meaning | Intended page rank, before → after |
| --- | --- | --- |
| *vebinar registreerimine* | Register for a webinar | 3 → 1 |
| *vebinar salvestis* | Watch a webinar recording | 3 → 1 |
| *vebinar heli ei tööta* | Fix missing webinar audio | 1 → 1 |

Every mock target was already in the first three and stayed there. As a descriptive check after the run, I calculated **mean reciprocal rank (MRR)** across the ten queries. It gives a first-place target 1 and a third-place target ⅓. The mean rose from 0.867 to 1.000. The release check also considered the relevance of other pages in each top-three list. [Full mock rankings and matched terms](results.json)

| Prespecified release check | Observed on the mock portal | Outcome |
| --- | --- | --- |
| Put each task target for the alternative spelling in the first three | 3 of 3 targets in the first three | Pass |
| Preserve each existing target hit in the first three | 10 of 10 hits preserved | Pass |
| Leave canonical and out-of-scope results identical | 5 of 5 queries unchanged | Pass |
| Add zero off-intent pages to the first three for literal lookups | 1 of 2 literal queries gained an off-intent page | **Fail** |

## Release decision

I’d keep the two terms as candidates for an alias that fires in a training-task context, such as registration or playback. To evaluate it, I’d compare exact-token search, the blanket alias, and the narrower rule on fresh queries with independently assigned relevance labels. I’d include a named event that also uses a task word such as “registration” to see whether context can distinguish a title lookup from an ordinary request to sign up.

The current result establishes the failure on this authored fixture. A production release decision would also depend on representative queries and the ranking behavior of the deployed search engine.

## Reproduce the comparison

### Mock portal

From the repository root, use Bash and Python 3.12. The fixture contains all the mock pages, queries, and labels. The saved result can be inspected directly, and `cmp` is silent when the replay matches it byte for byte. [Fixture](fixture.json) · [Saved result](results.json)

```sh
(
  set -e
  base=experiments/01-fiwiki-retrieval
  study=experiments/10-estonian-search-alias
  run_dir=$(mktemp -d)
  python3.12 -m venv "$run_dir/.venv"
  python="$run_dir/.venv/bin/python"
  "$python" -m pip install -r "$base/requirements.txt"
  PYTHONPATH="$base/work" "$python" -B "$study/run.py" mock \
    "$study/fixture.json" "$run_dir/results.json"
  cmp "$study/results.json" "$run_dir/results.json"
)
```

### Optional Wikipedia replay

This check uses the `exp09/extension-corpus.jsonl` file from the earlier Wikipedia run. It validates the leads against the published fixture before ranking them. Set `run_dir` in the current shell to the directory printed by that replay. [Wikipedia replay instructions](../09-etwiki-wording/README.md#reproduce-the-comparison)

```sh
(
  set -e
  base=experiments/01-fiwiki-retrieval
  prior=experiments/05-etwiki-retrieval
  study=experiments/10-estonian-search-alias
  output=$(mktemp -d)
  export MPLCONFIGDIR="$output/mplconfig"
  PYTHONPATH="$base/work:$base/retrieval:$prior" \
    "$run_dir/.venv/bin/python" -B "$study/run.py" known \
    "$run_dir/exp09/extension-corpus.jsonl" "$output/known-miss.json"
  cmp "$study/known-miss.json" "$output/known-miss.json"
)
```

I verified both outputs byte for byte on Apple silicon macOS with Python 3.12.3. The mock run used a fresh virtual environment, and the known-case run reused the verified 09 corpus.
