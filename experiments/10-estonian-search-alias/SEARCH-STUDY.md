# Mini-experiment 10 · Release review of an Estonian search alias

I tested a search change in a fictional Estonian training portal. When someone typed `vebinar`, the proposed change kept that word and also searched for `veebiseminar`. Both mean “webinar.” Before testing, I set a release criterion for spelling and event-title lookups. Compared with the original search, the change must add no unrelated pages to their first three results. [Protocol](PROTOCOL.md#check-the-candidate)

The change moved two help guides from third to first. It also added an unrelated registration guide at rank three for a spelling lookup, even though the intended glossary stayed first. **The change failed that release criterion, so I would hold back the proposed search expansion.** [Saved release checks](results.json#L10-L15) · [Spelling lookup ranks](results.json#L431-L491)

Study 09 found that `vebinar` returned no results on a local index of Estonian Wikipedia article openings. I replayed that known miss and used the mock portal to test which pages the rule adds for registration, recording playback, spelling, and event-title searches. The Estonian Language Institute lists both forms, and the mock portal uses `veebiseminar` as its preferred term. [Original vocabulary test](../09-etwiki-wording/README.md#extension-results) · [Estonian Language Institute examples](https://teatmik.eki.ee/teatmik/sulandsonad/) · [Mock portal glossary](fixture.json#L39-L43)

## Test design

The mock portal has 13 authored pages and ten queries covering seven intents. The test fixture contains those pages and queries, an intended page for each intent, and author-defined labels for the pages that serve each intent. I froze the fixture and release criteria before scoring. [Frozen fixture and labels](fixture.json) · [Protocol](PROTOCOL.md)

- **Task pairs.** Registration, recording playback, and presenter audio each have a query using *vebinar* and a counterpart using *veebiseminar*.
- **Spelling and title lookups.** The spelling glossary and named-event archive both trigger the alias. The test labels these as **literal lookups** because each asks for a specific spelling or title. The scorer still matches normalized words across the indexed page title and body.
- **Scope controls.** The inflected form *vebinaril* (“at a webinar”) and an unrelated certificate query check where the exact-token rule applies.

Both configurations used the repository’s Python implementation of **BM25**, a keyword-ranking method, over the same index of page titles and bodies. The tokenizer applies Unicode NFC normalization and case folding. The **one-way query-time alias** adds `veebiseminar` only when the normalized query contains the whole token `vebinar` and omits `veebiseminar`. It preserves the typed term. For each page, the larger of the two terms’ BM25 scores counts once, and the remaining distinct query terms contribute as usual. Equal scores sort by page ID. [Scoring code](run.py) · [Elasticsearch directional rules for comparison](https://www.elastic.co/docs/reference/text-analysis/analysis-synonym-graph-tokenfilter)

The scorer records the intended page’s rank and the total number of matching pages. For each of the first three results, it records the page ID, title, and matched terms. For spelling and title lookups, the release criterion checks only pages that enter the first three. A newly surfaced page fails the check if it is outside the set of acceptable pages for that intent. [Scoring code](run.py) · [Protocol](PROTOCOL.md#check-the-candidate)

## Mock portal results

All three task targets for `vebinar` were already in the first three at baseline. The alias improved the order for two tasks. All three adapted task queries also returned more matches.

| Estonian query | Intended page rank, before → after | English gloss |
| --- | --- | --- |
| `vebinar registreerimine` | 3 → 1 | Webinar registration |
| `vebinar salvestis` | 3 → 1 | Webinar recording |
| `vebinar heli ei tööta` | 1 → 1 | Webinar audio isn’t working |

For `vebinar salvestis` (“webinar recording”), exact-token search led with instructions for organizers to publish or delete a recording. The guide an attendee needed was third. Both guides matched `salvestis` (“recording”). After expansion, the attendee guide also matched `veebiseminar` and moved to first. The organizer guide moved to second. [Playback rankings and matched terms](results.json#L154-L218) · [Playback relevance labels](fixture.json#L83-L93)

Across all ten queries, **mean reciprocal rank (MRR)** rose from 0.867 to 1.000. MRR gives a first-place target 1, a third-place target ⅓, and averages the credit across queries. I calculated it after the run as a summary of target ranking. [Full mock rankings and matched terms](results.json)

<a name="the-result-that-blocked-release"></a>

## Why the rule failed the release check

For `vebinar kirjapilt` (“spelling of `vebinar`”), I labeled the glossary as the only page that answers the question. A page outside that query’s labeled set is **off-intent** for the release check. [Judgments for the spelling query](fixture.json#L107-L116)

| Rank | Exact-word search | Search with the alias |
| --- | --- | --- |
| 1 | Webinar spelling glossary | Webinar spelling glossary |
| 2 | Archive for the series named “Vebinar 2024” (off-intent) | Archive for the series named “Vebinar 2024” (off-intent) |
| 3 | Empty | Webinar registration guide (new, off-intent) |

The alias increased the number of matching pages from two to eight. The registration guide matched only `veebiseminar`, the term the rule added. It filled the previously empty third slot while the glossary and archive kept their positions. The new off-intent page at rank three was enough to fail the check. [Saved spelling ranks and matched terms](results.json#L431-L491)

The other literal lookup, `Vebinar 2024 arhiiv` (“Vebinar 2024 archive”), also triggered the alias. The number of matching pages increased from three to eight, and the first three stayed in the same order. The archive passed the literal-lookup check because no new page entered its first three. [Saved archive ranks](results.json#L494-L565)

| Prespecified release check | Observed on the mock portal | Outcome |
| --- | --- | --- |
| Put each task target for the alternative spelling in the first three | 3 of 3 targets in the first three | Pass |
| Preserve each existing target hit in the first three | 10 of 10 hits preserved | Pass |
| Leave the recorded output unchanged for preferred-wording and out-of-scope queries | 5 of 5 queries had the same target rank, match count, top-three results, and alias status | Pass |
| Add zero off-intent pages to the first three for literal lookups | 1 of 2 literal queries gained an off-intent page | **Fail** |

The scorer reports each check as a Boolean in the result file. A replay can finish successfully and reproduce a failed release check. An automated release step would need to act on those check values. [Saved gate results](results.json#L10-L15)

## Replay of the original Wikipedia miss

On the separate index of 125 Estonian Wikipedia article openings, `vebinar` originally returned zero results. With the alias enabled, the intended *Veebiseminar* article was the only match. This replay verifies recovery of the known miss on its original index. The release checks use the separate mock portal results above. [Wikipedia replay](known-miss.json)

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

Both outputs reproduced byte for byte on Apple silicon macOS with Python 3.12.3. The mock run used a fresh virtual environment, and the known-case run reused the verified Study 09 corpus.
