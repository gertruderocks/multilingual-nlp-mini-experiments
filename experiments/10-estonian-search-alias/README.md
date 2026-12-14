# Mini-experiment 10 · Release review of an Estonian search alias

I tested whether a mock Estonian training portal should add `veebiseminar` (“webinar”) when someone searches for `vebinar`. The rule moved two task guides from third to first. It also added a registration guide at rank three for a spelling lookup while the intended glossary stayed first. **I’d hold the rule because it failed the release check for newly irrelevant results in literal lookups.** [Saved release checks](results.json#L10-L15) · [Spelling lookup ranks](results.json#L431-L491)

The Estonian Language Institute documents `vebinar` as an adaptation of English `webinar` and lists `veebiseminar` as an equivalent. The mock portal uses `veebiseminar` as the preferred term in help pages. [Estonian Language Institute examples](https://teatmik.eki.ee/teatmik/sulandsonad/) · [Mock portal glossary](fixture.json#L39-L43)

## Test design

The mock portal has 13 authored pages and ten queries covering seven intents. I chose one intended page per intent and marked the set of pages that would answer each task. The same fixture supplies the pages, queries, and author’s relevance judgments. I froze it and the release criteria before scoring. [Frozen fixture and labels](fixture.json) · [Protocol](PROTOCOL.md)

- **Task pairs.** Registration, recording playback, and presenter audio each have a query using *vebinar* and a counterpart using *veebiseminar*.
- **Literal lookups.** The spelling glossary and named-event archive both trigger the alias, so they test what the rule adds when someone wants a specific word or title.
- **Scope controls.** The inflected form *vebinaril* (“at a webinar”) and an unrelated certificate query check where the exact-token rule applies.

Both configurations used the repository’s Python implementation of **BM25**, a keyword-ranking method, over the same index of page titles and bodies. The tokenizer applies Unicode NFC normalization and case folding. The **one-way query-time alias** adds `veebiseminar` only when the normalized query contains the whole token `vebinar` and omits `veebiseminar`. It preserves the typed term. For each page, the larger of the two terms’ BM25 scores counts once, and the remaining distinct query terms contribute as usual. Equal scores sort by page ID. Elasticsearch’s explicit synonym rules offer a production example of directional mappings. This experiment’s score combination is implemented in the local Python scorer. [Scoring code](run.py) · [Elasticsearch explicit synonym rules](https://www.elastic.co/docs/reference/text-analysis/analysis-synonym-graph-tokenfilter)

I also replayed the motivating miss on the separate index of 125 Estonian Wikipedia article openings. The single-word *vebinar* query returned zero results at baseline. With the alias, the intended *Veebiseminar* article was the only match. That replay checks whether the rule can recover the known miss on its original index. [Original vocabulary test](../09-etwiki-wording/README.md#extension-results) · [Wikipedia replay](known-miss.json)

## Mock portal results

All three task targets for *vebinar* were already in the first three at baseline. The candidate’s gains were in ordering.

| Estonian query | Intended page rank, before → after | English gloss |
| --- | --- | --- |
| *vebinar registreerimine* | 3 → 1 | Register for a webinar |
| *vebinar salvestis* | 3 → 1 | Watch a webinar recording |
| *vebinar heli ei tööta* | 1 → 1 | Fix missing webinar audio |

For *vebinar salvestis*, exact-token search led with instructions for organizers to publish or delete a recording. The guide an attendee needed was third. Both guides matched *salvestis* (“recording”). After expansion, the attendee guide also matched *veebiseminar* and moved to first. The organizer guide moved to second. [Playback rankings and matched terms](results.json#L154-L218) · [Playback relevance labels](fixture.json#L83-L93)

Across all ten queries, **mean reciprocal rank (MRR)** rose from 0.867 to 1.000. MRR gives a first-place target 1, a third-place target ⅓, and averages the credit across queries. I calculated it after the run as a summary of target ranking. The release criteria were set before scoring and include which pages newly enter the first three results for the two literal lookups. [Full mock rankings and matched terms](results.json)

## The result that blocked release

For *vebinar kirjapilt* (“spelling of *vebinar*”), I labeled the glossary as the only page that answers the question. A page outside that query’s labeled set is **off-intent** for the release check. [Judgments for the spelling query](fixture.json#L107-L116)

| Rank | Exact-word search | Search with the alias |
| --- | --- | --- |
| 1 | Webinar spelling glossary | Webinar spelling glossary |
| 2 | Archive for the series named “Vebinar 2024” (off-intent) | Archive for the series named “Vebinar 2024” (off-intent) |
| 3 | Empty | Webinar registration guide (new, off-intent) |

The alias increased the number of matching pages from two to eight. The registration guide matched only *veebiseminar*, the term the rule added. It filled an empty slot, with no displacement and no loss in target rank. The gate flagged the new off-intent page at rank three. [Saved spelling ranks and matched terms](results.json#L431-L491)

The other literal lookup, `Vebinar 2024 arhiiv` (“Vebinar 2024 archive”), also triggered the alias. The number of matching pages increased from three to eight, and the first three stayed in the same order. The archive passed the literal-lookup check because no new page entered its first three. [Saved archive ranks](results.json#L494-L565)

| Prespecified release check | Observed on the mock portal | Outcome |
| --- | --- | --- |
| Put each task target for the alternative spelling in the first three | 3 of 3 targets in the first three | Pass |
| Preserve each existing target hit in the first three | 10 of 10 hits preserved | Pass |
| Leave the recorded output unchanged for preferred-wording and out-of-scope queries | 5 of 5 queries had the same target rank, match count, top-three results, and alias status | Pass |
| Add zero off-intent pages to the first three for literal lookups | 1 of 2 literal queries gained an off-intent page | **Fail** |

The scorer reports each check as a Boolean in the result file. A replay can finish successfully and reproduce a failed release check. An automated release step would need to act on those check values. [Saved gate results](results.json#L10-L15)

## Release decision

I’d keep the two terms as candidates for a narrower alias that fires in a training-task context, such as registration or playback. I’d compare exact-token search, the blanket alias, and the narrower rule on fresh queries with independent relevance labels. One planned control would use a named event alongside “registration.” That case would test whether the narrower rule can preserve a title lookup when it includes an apparent task cue.

OpenSearch Search Relevance lets teams compare search configurations and evaluate them against relevance judgments. This study uses a similar before-and-after comparison with one explicit criterion for literal lookups. The result supports holding this rule on the authored fixture. A production decision would use representative queries, independent judgments, and rankings from the deployed engine. [OpenSearch results comparison](https://docs.opensearch.org/latest/search-plugins/search-relevance/comparing-search-results/) · [OpenSearch Search Relevance Tools](https://github.com/opensearch-project/dashboards-search-relevance)

Study 11 checks for a related regression when repairing a Russian keyboard-layout error can change a literal identifier. [Russian keyboard-layout repair](../11-ru-calc-keyboard-repair/README.md#one-token-with-two-intended-meanings) · [All experiments](../../README.md)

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
