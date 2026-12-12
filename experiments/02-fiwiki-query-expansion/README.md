# Mini Experiment #2 · When Finnish search has more than one dictionary form

The Finnish query `Unionissa` returned zero pages under the rule from experiment 01. When I let the search also match `union` and `unioni`, the intended *Unioni* page appeared at rank 2. Rank 1 went to the International Union of Pure and Applied Chemistry, which matched the added English-looking form `union` and was outside the senses listed on the intended page. [Saved rankings](results.json)

**Query expansion recovered all eight original misses in the top ten, and it also recovered all four targets from a fresh query set.** In the first-pass review, about half of the newly surfaced results for the original misses were irrelevant to the intended topic. On the fresh set, 23 of 37 newly surfaced results were labeled irrelevant. The broader search delivered more relevant pages and more off-topic pages. [Relevance labels](relevance-labels.csv)

## What changed

In [experiment 01](../01-fiwiki-retrieval/README.md), PyOmorfi supplied candidate lemmas, the forms you would look up in a dictionary. The search replaced a word only when eligible readings agreed on a single usable lemma. For the eight missed queries, it kept the original word and found no match in the intended article.

Here both searches used the same 576 Finnish Wikipedia article bodies from the December 1, 2026 snapshot, the same lemmatized article index, PyOmorfi 1.0.1, and the same BM25 settings. Only the query rule changed. The expanded query retained the original token and added distinct alphabetic lemmas from eligible single-lemma readings. A multi-lemma reading contributed no components. For example, `Asemassa` contains an analyzer reading split into `ase` and `massa`. Expansion used `asema` from a separate reading. [Protocol](PROTOCOL.md)

Each alternative was scored as a one-term query. A page received its highest score across those terms. This gives a page one score even if it matches more than one variant. For the target ranks, a tie takes the last position in the tied group. For the displayed lists, page ID breaks ties. [Scoring code](compare.py)

## Did the intended pages come back?

| Query group | Queries | Top-ten targets, baseline → expansion | MRR@10, baseline → expansion |
| --- | ---: | ---: | ---: |
| The original misses | 8 | 0 → 8 | 0.000 → 0.608 |
| Fresh ambiguous queries | 4 | 0 → 4 | 0.000 → 0.875 |
| Other original inflections | 12 | 12 → 12 | 0.944 → 0.944 |
| Original exact titles | 20 | 20 → 20 | 0.838 → 0.833 |
| Original made-up words | 20 | 0 → 0 | 0.000 → 0.000 |

The eight recovered targets landed at ranks 1 to 5. *Lehti* was the only exact-title target whose rank moved, from third to fourth. None of the made-up words returned a page under either rule. MRR@10 averages the reciprocal of each target rank, assigning zero to targets outside the top ten. [Saved rankings](results.json)

The fresh set used articles already in the index that were outside the original 20 targets. Its forms were independently attested in Finnish-FTB and selected before comparing ranks. Eleven eligible title–form pairs covered four distinct titles. The frozen selection took one query per title in a fixed hash order. It includes more than one grammatical case. [Frozen fresh queries](fresh-queries.json)

| Fresh search | Intended page | Added forms | Target rank, baseline → expansion |
| --- | --- | --- | ---: |
| `Aikaani` | *Aika* (time) | `aika`, `aikaan` | Unranked → 2 |
| `Syömistä` | *Syöminen* (eating) | `syödä`, `syöminen` | Unranked → 1 |
| `Valossa` | *Valo* (light) | `valo` | Unranked → 1 |
| `Yölläkin` | *Yö* (night) | `yö`, `yöllä` | Unranked → 1 |

## What else reached the top ten?

ChatGPT provided a first-pass relevance review of 101 query–page pairs across both lists for the 12 ambiguity cases. It assessed pages against the intended page's topic, using the dated Wikipedia revisions. For disambiguation targets, relevance could include a sense listed by that page. These judgments are provisional and have yet to receive independent human review. [Review rubric](PROTOCOL.md#relevance-review) · [Labels and rationales](relevance-labels.csv)

| Query group | Relevant / returned, baseline | Relevant / returned, expansion | Entered top ten, relevant / irrelevant | Left top ten, relevant / irrelevant |
| --- | ---: | ---: | ---: | ---: |
| The original misses | 6 / 15 | 28 / 59 | 23 / 23 | 1 / 1 |
| Fresh ambiguous queries | 1 / 3 | 15 / 40 | 14 / 23 | 0 / 0 |

Counts pool the first ten slots per query. The baseline often returned fewer than ten pages. A page counts again if it appears for a different query. No pair was labeled unclear. [Per-query relevance totals](relevance-results.json)

The *Yö* result shows what the target metric leaves out. Its rank rose from unranked to first for `Yölläkin`, but only two of the ten returned pages were relevant to night as a time of day. An album and a Batman comic surfaced because their titles contained forms of `yö`. For `Aikaani`, a middle-distance runner's biography ranked above *Aika*. The page used `aika` for race times. [Saved rankings](results.json) · [Labels and rationales](relevance-labels.csv)

There is also a mismatch in one test label. Finnish-FTB attests `Teossa` as a form of common-noun `teko` (deed), while the designated Wikipedia article *Teko* is about a Finnish word processor. Expansion retrieved that page at rank 1. This counts for the original title-to-article task, where page identity defines success. For the relevance review, this query used the software topic of the designated page. The example shows how title overlap can produce a target hit even when the attested word and the intended page have different senses. [Original query fixture](../01-fiwiki-retrieval/fiwiki-20261201-independent-triplets.json) · [Teko revision](https://fi.wikipedia.org/w/index.php?oldid=21734885)

The findings describe a small corpus and queries chosen for analyzer ambiguity. Five of the eight original targets are disambiguation pages. The four fresh targets give a second check within the same index. The first-pass labels model relevance relative to a known page, whereas a live one-word search can have several plausible user intents.

## Replay

Set up the pinned environment and obtain the pinned Wikimedia files by following [experiment 01's reproduction instructions](../01-fiwiki-retrieval/REPRODUCE.md). Run its replay once to verify the baseline and build the background corpus. Then run the following from the repository root.

```sh
base=experiments/01-fiwiki-retrieval
study=experiments/02-fiwiki-query-expansion
run_dir=$(mktemp -d)
export PYTHONPATH="$base/work:$base/retrieval"
"$base/.venv/bin/python" -B "$study/compare.py" \
  --fresh "$study/fresh-queries.json" --output "$run_dir/results.json"
cmp "$study/results.json" "$run_dir/results.json"
"$base/.venv/bin/python" -B "$study/review.py" \
  "$run_dir/results.json" "$run_dir/relevance-results.json" \
  --labels "$study/relevance-labels.csv"
cmp "$study/relevance-results.json" "$run_dir/relevance-results.json"
```

To regenerate the fresh query fixture, put the three pinned CoNLL-U files from Finnish-FTB under `experiments/01-fiwiki-retrieval/downloads/reference-ftb/`. With the same environment and `PYTHONPATH`, run `compare.py --freeze "$run_dir/fresh-queries.json"` and compare it with the saved fixture. The script verifies each reference checksum before reading it. [Finnish-FTB at the pinned revision](https://github.com/UniversalDependencies/UD_Finnish-FTB/tree/0eb47468cf2a4eb37c6f7ff35ec28cc525e82746)

To inspect the relevance pool without ranks or system labels, run `review.py "$run_dir/results.json" "$run_dir/review-packet.json"` with the same Python environment. It writes the pinned article prose for the first-ten results pooled across the two methods.
