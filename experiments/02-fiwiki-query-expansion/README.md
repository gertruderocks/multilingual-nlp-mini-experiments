<a name="mini-experiment-2--query-expansion-for-ambiguous-finnish-words"></a>

# Mini-experiment 02 · Query expansion for ambiguous Finnish words

A search for *Unionissa* (“in the union”) missed the Finnish Wikipedia page *Unioni*, which lists meanings of “union.” With **query expansion**, I searched for possible dictionary headwords, or **lemmas**, alongside the word the reader typed. That moved *Unioni* to second place. A chemistry article came first because it matched *Union* as a name. A first-pass AI review labeled the chemistry article off-topic for this query. [Saved *Unionissa* results](results.json#L5581-L5624) · [Relevance labels](relevance-labels.csv#L28-L36)

I tested whether adding candidate lemmas could recover assigned pages and tracked what else appeared. Both rules used the same keyword ranking settings, the same Finnish word analyzer (PyOmorfi), and the same index of 576 Finnish Wikipedia articles. I changed only the search terms each rule sent to the ranker. [Earlier search baseline](../01-fiwiki-retrieval/README.md) · [Comparison protocol](PROTOCOL.md)

## Results at a glance

**Expansion brought all eight assigned pages from earlier misses and all four fresh targets into the top ten.** I selected the eight earlier misses for diagnosis. They include *Teossa*, whose source sentence is about making hay, while the assigned *Teko* page describes a word processor. All seven remaining assigned pages also recovered. On the four fresh searches, a first-pass AI review compared new results with the assigned topics and labeled **23 of 37 newly surfaced query–page pairs** off-topic. [Saved rankings](results.json) · [Relevance totals](relevance-results.json) · [Source-context note for *teossa*](../01-fiwiki-retrieval/QUERY-RESULTS.md#teossa-source-context)

## One search, two rules

For `Unionissa`, PyOmorfi gave two **readings**, or possible interpretations of the word. With the capitalized spelling it suggested the name `Union`. After **case folding**, which standardizes the spelling for comparisons that ignore capitalization, it suggested the common noun `unioni` from the input `unionissa`. Search used the casefolded terms `union` and `unioni` for the two readings.

![The saved input was Unionissa. Searching for unionissa alone returned no pages. Searching for unionissa, union, or unioni returned nine. The International Union of Pure and Applied Chemistry came first, and the assigned page Unioni came second.](unionissa-search-results.svg)

The matching terms trace the first two results to different readings. An assistant that takes only the first result would receive the chemistry article for this query. [Saved *Unionissa* ranking and matching terms](results.json#L5581-L5624)

<a name="from-20-articles-to-60-searches"></a>

## Original and new test searches

The original test had three one-word searches for each of 20 assigned articles. I used the exact title, a recorded **inflected form** (a grammatical form of the same word), and a made-up control with the same types and positions of character edits as the paired inflected form. I selected the eight misses after that run so I could diagnose them. I replayed all 60 searches to check which targets expansion recovered and which results it displaced. I also froze four fresh queries with competing lemma candidates for other articles already in the index before scoring. The two groups let me examine difficult queries without assuming that they occur at the same rate in ordinary Finnish search.

## What I built

The Python runner verifies that all 60 saved baseline ranks reproduce. It records the terms sent to search, the assigned page’s rank, and which terms each top-ten result matched. The replay checks the saved ranking output byte for byte. It also regenerates the relevance totals from the saved labels. [Python comparison](compare.py) · [Saved rankings and matching terms](results.json) · [Replay instructions](#replay) · [Series overview](../../README.md)

## How the comparison worked

I reused the lemmatized index from 01, built from the December 1, 2026 Finnish Wikipedia snapshot. The index stores eligible lemmas when the analyses agree and uses normalized word forms otherwise. I kept PyOmorfi 1.0.1 and the settings for **BM25**, the keyword scoring method used to rank matches.

The baseline searched for a single whole-word lemma when the eligible readings agreed. Otherwise it searched for the **surface form**, the word as typed after case folding. Expansion searched for the casefolded surface form and the eligible candidate lemmas.

For *asemassa* (“in a position” in the source sentence), PyOmorfi proposed `asema` (“position”) as the whole-word lemma. It also suggested a **compound** reading that treated the input as a combination of `ase` (“weapon”) and `massa` (“mass”). Expansion searched for `asemassa` and `asema`, leaving the compound parts out. The designated *Asema* page, a list of meanings, moved from unranked to third. [Exact rules for choosing candidates](PROTOCOL.md#comparison) · [Saved Asemassa ranks](results.json#L5704-L5764)

A page matched if its indexed text contained any of the search terms. BM25 scored each term separately, and each page kept its highest score. For ties, I used the last tied position for target ranks and page ID to order the displayed results.

## Target ranks

**Mean reciprocal rank at 10 (MRR@10)** gives more credit to higher ranks. First place earns 1, third earns 1/3, and a target outside the first ten earns 0. I averaged these scores across the searches in each row.

| Query group | Queries | Targets in the top ten, baseline → expansion | MRR@10, baseline → expansion |
| --- | ---: | ---: | ---: |
| Original misses | 8 | 0 → 8 | 0.000 → 0.608 |
| Fresh ambiguous queries | 4 | 0 → 4 | 0.000 → 0.875 |
| Other original inflections | 12 | 12 → 12 | 0.944 → 0.944 |
| Original exact titles | 20 | 20 → 20 | 0.838 → 0.833 |
| Original edit-matched nonwords | 20 | 0 → 0 | 0.000 → 0.000 |

The recovered original targets landed at ranks 1 to 5. Excluding the *Teko* mismatch, all seven other previously missed targets still reached the top ten. The rank counts measure recovery of the page assigned for each query. [Saved rankings](results.json) · [Teko article revision](https://fi.wikipedia.org/w/index.php?oldid=21734885) · [Original query fixture](../01-fiwiki-retrieval/fiwiki-20261201-independent-triplets.json)

The 20 exact-title searches checked whether expansion pushed already findable pages out of the top ten. All 20 stayed in. *Lehti* (“leaf” or “publication”) moved from third to fourth. Expansion added the verb reading `lehtiä` (“to come into leaf”). The *Hangon Sanomat* article used the same spelling to mean “newspapers” and came first. [Comparison queries and rankings](results.json) · [Hangon Sanomat article revision](https://fi.wikipedia.org/w/index.php?oldid=15641952)

The *Viesti* target (“message” or “relay”) stayed first and two pages entered the top ten. In all, two of the 52 replay queries outside the original misses changed their ordered top-ten lists. The topical review covered the original misses and fresh queries. The changes for *Viesti* and *Lehti* remain unjudged. [Saved query ranks and lists](results.json)

The 20 nonword controls tested whether the edit-matched strings could also produce matches. PyOmorfi supplied no eligible expansion terms for those strings, and both rules returned zero results. [Comparison queries and rankings](results.json)

The fresh set used four articles already in the index and outside the original 20 targets. The search forms were attested in Finnish-FTB, a separate annotated Finnish corpus. Eleven eligible title–form pairs covered four titles. I used a fixed hash order to select one query per title and saved the set before scoring. All four queries had competing lemma candidates. [Saved fresh queries](fresh-queries.json)

| Fresh search | Assigned page | Added lemma terms | Target rank, baseline → expansion |
| --- | --- | --- | ---: |
| `Aikaani` | *Aika* (time) | `aika`, `aikaan` | Unranked → 2 |
| `Syömistä` | *Syöminen* (eating) | `syödä`, `syöminen` | Unranked → 1 |
| `Valossa` | *Valo* (light) | `valo` | Unranked → 1 |
| `Yölläkin` | *Yö* (night) | `yö`, `yöllä` | Unranked → 1 |

## Relevance of the top ten

I used first-pass model labels for 101 query–page pairs. I pooled the two top-ten lists for each original miss and fresh query and used one label for each query and page. The review packet excluded ranks and system labels. The rubric judges a page against the topic of the assigned article. For a **disambiguation page**, which lists meanings of the same title, it includes any of those meanings. Five of the eight original targets list multiple meanings. For `Teossa`, the review used the assigned article’s software topic. These labels measure agreement with those assigned topics. [Review rubric](PROTOCOL.md#relevance-review) · [Saved labels and rationales](relevance-labels.csv)

| Query group | Baseline relevant / returned | Expansion relevant / returned | Newly surfaced pages | Newly surfaced pages judged off-topic |
| --- | ---: | ---: | ---: | ---: |
| Original misses | 6 / 15 | 28 / 59 | 46 | 23 |
| Fresh queries | 1 / 3 | 15 / 40 | 37 | 23 |

The counts pool up to ten results per query. A page counts again if it appears for a different query. Expansion increased the count and share of results labeled relevant in both groups, and it also surfaced off-topic pages. Nine of the 23 off-topic additions in the original set came from `Teossa`. With that case excluded, 14 of 36 original additions were labeled off-topic. Two pages left the top ten across the original eight searches, one labeled relevant and one off-topic. Every reviewed pair had a relevant or off-topic label. [Per-query relevance totals](relevance-results.json)

For *yölläkin* (“at night too”), *Yö* (“night”) rose to rank 1. Only two of the ten returned pages were judged relevant to night as a time of day. An album and a Batman comic came second and third. Both matched the indexed term `yö`, and both were labeled off-topic. For *aikaani* (“my time”), a middle-distance runner’s biography matched `aika` in its account of race times and ranked above *Aika*. [Saved rankings](results.json) · [Labels and rationales](relevance-labels.csv)

## Use the findings in a release review

For a Finnish help center, I’d test whether expansion recovers intended pages and whether the first results still answer each query. I’d include queries with confirmed intent, especially ones that already return a relevant first result. For each change, I’d check the added and displaced pages, starting with cases like *Unionissa* where the first result changed meaning. I’d use representative queries and independent relevance judgments to make a release decision. The current first-pass review gives the team specific changes to inspect and cases to replay.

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

[Mini-experiment 03](../03-finnish-analyzers/README.md) compares how the search rule handled outputs from Voikko and Omorfi on 60 annotated Finnish words. It also uses the search words from experiment 01’s eight misses as diagnostic examples.

[Mini-experiment 04](../04-fiwiki-tokenization-dense/README.md) compares how models split Finnish titles and inflected queries into tokens, the units of text they process. It also tests embedding-based search on the same articles and queries as the original BM25 runs.

## Next experiments

I applied the retrieval comparison to Estonian in 05 and tested query expansion on ambiguous Estonian searches in 06. [Experiment 05](../05-etwiki-retrieval/README.md) · [Experiment 06](../06-etwiki-query-expansion/README.md) · [All Estonian studies](../../README.md#estonian-studies)
