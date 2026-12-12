# Mini Experiment #2 · Query expansion for ambiguous Finnish words

A Finnish search word can point to more than one dictionary entry. In experiment #1, I used PyOmorfi, a Finnish word analyzer, to suggest dictionary forms. The search used a dictionary form when the analysis gave a single usable choice. Otherwise, it kept the original word. [Experiment #1](../01-fiwiki-retrieval/README.md)

**Research question.** When a Finnish search word has several possible dictionary forms, can searching for those alternatives recover the intended article, and how many off-topic results does it add?

I tested a rule that keeps the original word and also searches for possible whole-word dictionary forms. Both rules used the same index of 576 Finnish Wikipedia articles, the same analyzer, and the same ranking settings.

## Results at a glance

**Expansion put the target page among the first ten results in each of the eight searches that missed in #1.** Of the 46 results added to those lists, a first-pass relevance review labeled **23 relevant and 23 off-topic**. [Saved rankings](results.json) · [Relevance totals](relevance-results.json)

One target, *Teko*, was a word processor article assigned to a search for a form of the common noun meaning “deed.” With that case excluded, all seven remaining targets still reached the first ten. In four new searches on the same index, expansion also brought back every target.

## One search, two rules

To find the Finnish Wikipedia page *Unioni*, which lists meanings of “union,” I tested `Unionissa` (“in the union”). PyOmorfi suggested the name `Union` from the capitalized spelling and the common noun `unioni` from the lowercase one. The search matched terms without regard to capitalization, so the name entered the search as `union`.

![The saved input was Unionissa. Searching for unionissa alone returned no pages. Searching for unionissa, union, or unioni returned nine. The International Union of Pure and Applied Chemistry came first, and the intended page Unioni came second.](unionissa-search-results.svg)

The chemistry article matched `union`. The intended page matched `unioni` and came second. An AI assistant given only the first result for this search would receive the chemistry article as its source. [Saved Unionissa ranking and matching terms](results.json#L5581-L5624)

## From 20 articles to 60 searches

In #1, I ran three searches for each of 20 target articles. I tested the exact title, a different grammatical form, and a made-up word. The eight misses came from the 20 searches that used a different grammatical form. Here I reran all 60 original searches to check for changes and added four searches for different articles already in the index. Each search had its own results list and one target page chosen in advance.

## What I built

The Python runner checks that the dictionary-form results from experiment 01 reproduce for all 60 searches. It records both query variants, the intended page’s rank, and the terms each top-ten result matched. The fresh query set was saved before either rule was scored on it, and the ranking results replay byte for byte. [Series overview](../../README.md) · [Python comparison](compare.py) · [Saved rankings and matching terms](results.json) · [Replay instructions](#replay)

## How the comparison worked

I reused the dictionary-form index from #1, built from the December 1, 2026 Finnish Wikipedia snapshot. I also kept PyOmorfi 1.0.1 and the settings for BM25, the keyword scoring method used to rank matches.

For *asemassa* (“in a position” in the source sentence), PyOmorfi suggested `asema` as a dictionary form for the whole word. It also proposed a split into `ase` and `massa`. Expansion searched for `asemassa` and the whole form `asema`, leaving out both pieces. The designated *Asema* page, a list of meanings, moved from unranked to third. [Exact rules for choosing forms](PROTOCOL.md#comparison) · [Saved Asemassa ranks](results.json#L5704-L5764)

A page matched if its indexed text contained any of the search terms. BM25 scored each term separately, and each page kept its highest score. For ties, I used the last tied position for target ranks and page ID to order the displayed results.

## Target ranks

**Mean reciprocal rank at 10 (MRR@10)** gives more credit to higher ranks. First place earns 1, third earns 1/3, and a target outside the first ten earns 0. I averaged these scores across the searches in each row.

| Query group | Queries | Targets in the top ten, baseline → expansion | MRR@10, baseline → expansion |
| --- | ---: | ---: | ---: |
| Original misses | 8 | 0 → 8 | 0.000 → 0.608 |
| Fresh ambiguous queries | 4 | 0 → 4 | 0.000 → 0.875 |
| Other original inflections | 12 | 12 → 12 | 0.944 → 0.944 |
| Original exact titles | 20 | 20 → 20 | 0.838 → 0.833 |
| Original made-up words | 20 | 0 → 0 | 0.000 → 0.000 |

The recovered original targets landed at ranks 1 to 5. [Saved rankings](results.json)

The 20 exact-title searches checked whether expansion pushed already findable pages out of the top ten. All 20 stayed in. *Lehti* moved from third to fourth after `lehtiä` brought *Hangon Sanomat* into the list at rank 1. The 20 made-up searches checked whether a spelling change of the same size as each paired Finnish inflection could also produce a match. PyOmorfi supplied no eligible additions for those strings, and both rules returned zero results. [Comparison queries and rankings](results.json)

The fresh set used four articles already in the index and outside the original 20 targets. The search forms were attested in Finnish-FTB, a separate annotated Finnish corpus. Eleven eligible title–form pairs covered four titles. I used a fixed hash order to select one query per title and saved the set before scoring. All four queries had competing dictionary forms. [Saved fresh queries](fresh-queries.json)

| Fresh search | Intended page | Added forms | Target rank, baseline → expansion |
| --- | --- | --- | ---: |
| `Aikaani` | *Aika* (time) | `aika`, `aikaan` | Unranked → 2 |
| `Syömistä` | *Syöminen* (eating) | `syödä`, `syöminen` | Unranked → 1 |
| `Valossa` | *Valo* (light) | `valo` | Unranked → 1 |
| `Yölläkin` | *Yö* (night) | `yö`, `yöllä` | Unranked → 1 |

## Relevance of the top ten

I used model-generated relevance labels for 101 query–page pairs from the two sets of rankings, based on the saved article revisions. The rubric judges each page against the intended topic, including meanings listed on disambiguation pages. For `Teossa`, the review used the designated page’s software topic. The reference corpus supplies evidence for the common-noun sense. [Review rubric](PROTOCOL.md#relevance-review) · [Teko article revision](https://fi.wikipedia.org/w/index.php?oldid=21734885) · [Original query fixture](../01-fiwiki-retrieval/fiwiki-20261201-independent-triplets.json)

| Query group | Baseline relevant / returned | Expansion relevant / returned | Newly surfaced pages | Newly surfaced pages judged off-topic |
| --- | ---: | ---: | ---: | ---: |
| Original misses | 6 / 15 | 28 / 59 | 46 | 23 |
| Fresh queries | 1 / 3 | 15 / 40 | 37 | 23 |

The counts pool up to ten results per query. A page counts again if it appears for a different query. Nine of the 23 newly surfaced pages judged off-topic in the original set came from the `Teossa` search. With that case excluded, 14 of 36 newly surfaced pages were judged off-topic. Two pages left the top ten across the original eight searches, one relevant and one off-topic. No pairs were labeled unclear. [Per-query relevance totals](relevance-results.json)

For *yölläkin* (“at night too”), *Yö* (“night”) rose to rank 1. Only two of the ten returned pages were judged relevant to night as a time of day. An album and a Batman comic came second and third. Both matched the indexed term `yö`, and both were labeled off-topic. For `Aikaani`, a middle-distance runner’s biography matched `aika` in its account of race times and ranked above *Aika*. [Saved rankings](results.json) · [Labels and rationales](relevance-labels.csv)

These results describe a small index and a set of queries chosen for analyzer ambiguity. Five of the eight original targets are disambiguation pages. In a live search, a reader might have any of several meanings in mind. I’d check the relevance of the first few results as well as whether the intended page appears in the first ten.

## Replay

Set up the pinned Python environment and get the files for the December 1, 2026 Finnish Wikipedia snapshot. Run experiment 01’s replay once to verify the baseline and build the background corpus. Then run the commands below from the repository root. [Experiment 01 replay instructions](../01-fiwiki-retrieval/REPRODUCE.md)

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

To regenerate the fresh query fixture, put the three pinned CoNLL-U files from Finnish-FTB under `experiments/01-fiwiki-retrieval/downloads/reference-ftb/`. The script verifies each reference checksum before reading it. Run the commands with the shell variables and `PYTHONPATH` from the previous block. [Finnish-FTB at the pinned revision](https://github.com/UniversalDependencies/UD_Finnish-FTB/tree/0eb47468cf2a4eb37c6f7ff35ec28cc525e82746)

```sh
"$base/.venv/bin/python" -B "$study/compare.py" --freeze "$run_dir/fresh-queries.json"
cmp "$study/fresh-queries.json" "$run_dir/fresh-queries.json"
```

To inspect the relevance pool without ranks or system labels, use the command below. It writes the pinned article prose for the first-ten results pooled across the two methods.

```sh
"$base/.venv/bin/python" -B "$study/review.py" \
  "$run_dir/results.json" "$run_dir/review-packet.json"
```

## Follow-up studies

[Mini-experiment #3](../03-finnish-analyzers/README.md) compares how the search rule handled outputs from Voikko and Omorfi on 60 annotated Finnish words. It also uses the search words from experiment #1’s eight misses as diagnostic examples.

[Mini-experiment #4](../04-fiwiki-tokenization-dense/README.md) compares how tokenizers split Finnish titles and inflected queries, then tests dense retrieval on the same articles and queries as the original BM25 runs.

## Next experiments

I applied the retrieval comparison to Estonian in #5 and tested query expansion on ambiguous Estonian searches in #6. [Experiment #5](../05-etwiki-retrieval/README.md) · [Experiment #6](../06-etwiki-query-expansion/README.md) · [All Estonian studies](../../README.md#estonian-studies)
