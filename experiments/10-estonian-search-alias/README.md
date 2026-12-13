# Mini-experiment 10 · Release review of an Estonian search alias

I’d hold a blanket search alias that improved two training searches but introduced an off-intent result in a spelling lookup. The glossary still ranked first, so the target ranks showed an improvement while a prespecified release check failed. This example shows why a search team needs to inspect which pages enter the results alongside where the intended page ranks. [Saved release checks](results.json#L10-L15) · [Spelling lookup ranks](results.json#L431-L491)

The candidate adds *veebiseminar* as a search term when employees type *vebinar* (“webinar”). The Estonian Language Institute documents *vebinar* as an adaptation of the English word. In this mock portal, *veebiseminar* is the preferred term in help pages. [Estonian Language Institute examples](https://eki.ee/teatmik/sulandsonad/) · [Mock portal glossary](fixture.json#L39-L43)

## Test design

I built a mock Estonian training portal with 13 help pages and froze 10 queries for seven intents before scoring. I wrote the documents, chose a primary target for each intent, and labeled all pages that would help with the task. This gives the release check explicit expected behavior for each query. [Frozen fixture and labels](fixture.json) · [Protocol](PROTOCOL.md)

- **Task pairs.** Registration, recording playback, and presenter audio each have a query using *vebinar* and a counterpart using *veebiseminar*.
- **Literal lookups.** The spelling glossary and named-event archive both trigger the alias, so they test what the rule adds when someone wants a specific word or title.
- **Scope controls.** The inflected form *vebinaril* (“at a webinar”) and an unrelated certificate query check where the exact-token rule applies.

Both configurations used BM25, a lexical ranking method, over the same index of page titles and bodies. Tokens were normalized to Unicode NFC and case-folded. The **one-way query-time alias** fires only when the normalized query contains the complete token *vebinar* and lacks *veebiseminar*. It keeps the typed term eligible and adds *veebiseminar*. For each page, the scorer takes the larger of the two terms’ BM25 contributions and adds the scores of the remaining query terms. Elasticsearch’s explicit synonym rules support directional mappings. The local scoring rule specifies how this experiment retains and scores both terms. [Scoring code](run.py) · [Elasticsearch explicit synonym rules](https://github.com/elastic/elasticsearch/blob/main/docs/reference/text-analysis/analysis-synonym-graph-tokenfilter.md?plain=1#L44-L49)

I also replayed the motivating miss on the separate index of 125 Estonian Wikipedia article openings. The single-word *vebinar* query returned zero results at baseline. With the alias, the intended *Veebiseminar* article was the only match. That replay checks whether the rule can recover the known miss on its original index. [Original vocabulary test](../09-etwiki-wording/README.md#extension-results) · [Wikipedia replay](known-miss.json)

## Mock portal results

All three task targets for *vebinar* were already in the first three at baseline. The candidate’s gains were in ordering.

| Estonian query | Intended page rank, before → after | English gloss |
| --- | --- | --- |
| *vebinar registreerimine* | 3 → 1 | Register for a webinar |
| *vebinar salvestis* | 3 → 1 | Watch a webinar recording |
| *vebinar heli ei tööta* | 1 → 1 | Fix missing webinar audio |

For *vebinar salvestis*, exact-token search led with instructions for organizers to publish or delete a recording. The guide an attendee needed was third. Both guides matched *salvestis* (“recording”). After expansion, the attendee guide also matched *veebiseminar* and moved to first. The organizer guide moved to second. [Playback rankings and matched terms](results.json#L154-L218) · [Playback relevance labels](fixture.json#L83-L93)

Across all ten queries, **mean reciprocal rank (MRR)** rose from 0.867 to 1.000. MRR gives a first-place target 1, a third-place target ⅓, and averages the credit across queries. I calculated it after the run as a descriptive summary. The release gate also examined which pages entered the first three results. [Full mock rankings and matched terms](results.json)

## The result that blocked release

For *vebinar kirjapilt* (“spelling of *vebinar*”), I labeled the glossary as the only page that answers the question. A page outside that query’s labeled set is **off-intent** for the release check. [Judgments for the spelling query](fixture.json#L107-L116)

| Rank | Exact-word search | Search with the alias |
| --- | --- | --- |
| 1 | Webinar spelling glossary | Webinar spelling glossary |
| 2 | Archive for the series named “Vebinar 2024” (off-intent) | Archive for the series named “Vebinar 2024” (off-intent) |
| 3 | Empty | Webinar registration guide (new, off-intent) |

The alias increased the number of matching pages from two to eight. The registration guide matched only *veebiseminar*, the term the rule added. It filled an empty slot, with no displacement and no loss in target rank. The gate flagged the new off-intent page at rank three. [Saved spelling ranks and matched terms](results.json#L431-L491)

The other literal lookup, *Vebinar 2024 arhiiv* (“Vebinar 2024 archive”), also triggered the alias. It increased the number of matching pages from three to eight, and the first three pages stayed in the same order. The gate measures changes to the visible result list, so the larger match set alone did not cause a failure. [Saved archive ranks](results.json#L494-L565)

| Prespecified release check | Observed on the mock portal | Outcome |
| --- | --- | --- |
| Put each task target for the alternative spelling in the first three | 3 of 3 targets in the first three | Pass |
| Preserve each existing target hit in the first three | 10 of 10 hits preserved | Pass |
| Leave canonical and out-of-scope results identical | 5 of 5 queries unchanged | Pass |
| Add zero off-intent pages to the first three for literal lookups | 1 of 2 literal queries gained an off-intent page | **Fail** |

[Saved gate results](results.json#L10-L15)

## Release decision

I’d keep the two terms as candidates for a narrower alias that fires in a training-task context, such as registration or playback. I’d compare exact-token search, the blanket alias, and the narrower rule on fresh queries with independent relevance labels. One planned control would use a named event alongside “registration.” That case would test whether the narrower rule can preserve a title lookup when it includes an apparent task cue.

OpenSearch Dashboards Search Relevance lets teams compare search configurations, examine changes for individual queries, and evaluate results against relevance judgments. Study 10 applies that before-and-after view to one concrete deployment question. It adds an explicit release criterion for new off-intent pages on literal lookups. The result supports holding this rule on the authored fixture. A production decision would use representative queries, independent judgments, and rankings from the deployed engine. [OpenSearch Search Relevance Tools](https://github.com/opensearch-project/dashboards-search-relevance)

Study 11 checks for a related regression when repairing a Russian keyboard-layout error can change a literal identifier. [Russian keyboard-layout repair](../11-ru-calc-keyboard-repair/README.md#one-token-with-two-intended-meanings)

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
