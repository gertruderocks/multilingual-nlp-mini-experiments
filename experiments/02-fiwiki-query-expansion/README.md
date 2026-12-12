# Mini Experiment #2 · What happens when Finnish search tries several dictionary forms?

**Experiment 01 looked for one word per search. In experiment 02, I kept the typed word, added usable dictionary forms, and checked what else came back.**

In experiment 01, I compared exact-word search with a version that converted both the article text and the search word to dictionary forms. For example, if you typed `ruuassa` (“in the food”), the second version would look only for `ruoka` (“food”). When the analyzer offered competing dictionary forms, the rule kept the word you typed. [Experiment 01](../01-fiwiki-retrieval/README.md)

In experiment 02, I reused the article index from that dictionary-form version. This time the search kept the word you typed and also looked for each usable dictionary form the analyzer suggested. I checked whether that brought back the page I wanted and what other pages entered the top ten.

## One search, two rules

Say you want the Finnish Wikipedia page *Unioni*, which lists meanings of “union,” and you type `unionissa` (“in the union”). The analyzer suggests two possible dictionary forms, `unioni` and `union`. Here’s what the two rules did with them.

| Search rule | Words it looked for | What came back |
| --- | --- | --- |
| Dictionary-form rule from experiment 01 | `unionissa` alone | Zero pages |
| Expanded rule in experiment 02 | `unionissa`, `unioni`, or `union` | The *Unioni* page came second. The International Union of Pure and Applied Chemistry came first because its English name contains `Union`. |

## From 20 articles to 60 searches

I chose 20 articles in experiment 01 and ran three searches for each. One used the exact title, one used a different grammatical form of the title, and one used a made-up word. That gave me 60 searches in all.

The dictionary-form rule found the intended page in the top ten for 12 of the 20 searches that used a different grammatical form. For the remaining eight, the rule kept the typed word and the intended page never appeared. I used those eight cases to see which pages the expanded rule could recover, then repeated the comparison on four new searches on the same index. In the tables below, the *target* is the page I chose in advance and the *query* is the word I typed.

## Results at a glance

Trying several forms brought back the pages I wanted and pulled in other pages, some useful and some off-topic. Across the eight original misses, all eight intended pages reached the top ten. All four intended pages from the new searches did too. [Per-query rankings](results.json)

The first-pass relevance review found more useful results in the longer lists. It also flagged off-topic additions. The chemistry organization at the top of the `unionissa` results is one example. [Labels and rationales](relevance-labels.csv)

## What I built

The Python runner checks that the dictionary-form results from experiment 01 reproduce for all 60 searches. It records both query variants, the intended page’s rank, and the terms each top-ten result matched. The fresh query set was saved before either rule was scored on it, and the ranking results replay byte for byte. [Python comparison](compare.py) · [Saved rankings and matching terms](results.json) · [Replay instructions](#replay)

## How the comparison worked

Both runs searched the same 576 articles from the December 1, 2026 Finnish Wikipedia snapshot. The searchable copy of the article text already used dictionary forms wherever the rule from experiment 01 allowed it. Both runs used this same index, PyOmorfi 1.0.1, and the same BM25 settings for ordering the results.

PyOmorfi supplied possible dictionary forms, called lemmas. The expanded rule kept the original word and added each distinct alphabetic lemma that appeared on its own in an eligible reading. For `Asemassa`, one reading splits the word into `ase` and `massa`. Expansion used `asema` from a separate reading. A page matched when its indexed text contained any of the words the search looked for. BM25 scored each word separately, and the page received its highest score across those words. I recorded the last tied position for target ranks and used page ID to break ties in the displayed lists. [Protocol](PROTOCOL.md)

## Target ranks

| Query group | Queries | Targets in the top ten, baseline → expansion | MRR@10, baseline → expansion |
| --- | ---: | ---: | ---: |
| Original misses | 8 | 0 → 8 | 0.000 → 0.608 |
| Fresh ambiguous queries | 4 | 0 → 4 | 0.000 → 0.875 |
| Other original inflections | 12 | 12 → 12 | 0.944 → 0.944 |
| Original exact titles | 20 | 20 → 20 | 0.838 → 0.833 |
| Original made-up words | 20 | 0 → 0 | 0.000 → 0.000 |

The recovered original targets landed at ranks 1 to 5. One, *Teko*, is a page about a Finnish word processor, while the attested noun *teko* means “deed.” With that case excluded, the other seven pages still reached the top ten. [Saved rankings](results.json) · [Teko article revision](https://fi.wikipedia.org/w/index.php?oldid=21734885)

MRR@10 averages the reciprocal of each target rank, assigning zero to targets outside the top ten.

The 20 exact-title searches checked whether expansion pushed already findable pages out of the top ten. All 20 stayed in. *Lehti* moved from third to fourth after `lehtiä` brought *Hangon Sanomat* into the list at rank 1. The 20 made-up searches checked whether a spelling change of the same size as each paired Finnish inflection could also produce a match. PyOmorfi supplied no eligible additions for those strings, and both rules returned zero results. [Comparison queries and rankings](results.json)

The fresh set used four articles already in the index and outside the original 20 targets. The search forms were attested in Finnish-FTB, a separate annotated Finnish corpus. Eleven eligible title–form pairs covered four titles. I used a fixed hash order to select one query per title and saved the set before scoring. All four queries had competing dictionary forms. [Saved fresh queries](fresh-queries.json)

| Fresh search | Intended page | Added forms | Target rank, baseline → expansion |
| --- | --- | --- | ---: |
| `Aikaani` | *Aika* (time) | `aika`, `aikaan` | Unranked → 2 |
| `Syömistä` | *Syöminen* (eating) | `syödä`, `syöminen` | Unranked → 1 |
| `Valossa` | *Valo* (light) | `valo` | Unranked → 1 |
| `Yölläkin` | *Yö* (night) | `yö`, `yöllä` | Unranked → 1 |

## Relevance of the top ten

ChatGPT assessed 101 query–page pairs from the two sets of rankings, using the article revisions from the snapshot. It judged each page against the intended topic, including senses listed on disambiguation pages. For `Teossa`, the rubric used the designated page’s software topic. Its first-place result therefore measures recovery of the designated page, while the reference corpus supplies evidence for the common-noun sense. [Review rubric](PROTOCOL.md#relevance-review) · [Original query fixture](../01-fiwiki-retrieval/fiwiki-20261201-independent-triplets.json)

| Query group | Baseline relevant / returned | Expansion relevant / returned | Newly surfaced pages | Newly surfaced pages judged off-topic |
| --- | ---: | ---: | ---: | ---: |
| Original misses | 6 / 15 | 28 / 59 | 46 | 23 |
| Fresh queries | 1 / 3 | 15 / 40 | 37 | 23 |

The counts pool up to ten results per query. A page counts again if it appears for a different query. Nine of the 23 newly surfaced pages judged off-topic in the original set came from the `Teossa` search. With that case excluded, 14 of 36 newly surfaced pages were judged off-topic. Two pages left the top ten across the original eight searches, one relevant and one off-topic. No pairs were labeled unclear. [Per-query relevance totals](relevance-results.json)

For `Yölläkin`, *Yö* (“night”) rose to rank 1. Only two of the ten returned pages were judged relevant to night as a time of day. An album and a Batman comic appeared because their titles contained forms of `yö`. For `Aikaani`, a middle-distance runner’s biography ranked above *Aika*. The page used `aika` for race times. [Saved rankings](results.json) · [Labels and rationales](relevance-labels.csv)

These results describe a small index and a set of queries chosen for analyzer ambiguity. Five of the eight original targets are disambiguation pages. In a live search, a reader might have any of several meanings in mind. For a system that passes retrieved pages to an AI assistant as sources, I’d check both whether the intended page comes back and which other pages take up the remaining slots.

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

To regenerate the fresh query fixture, put the three pinned CoNLL-U files from Finnish-FTB under `experiments/01-fiwiki-retrieval/downloads/reference-ftb/`. With the same environment and `PYTHONPATH`, run `compare.py --freeze "$run_dir/fresh-queries.json"` and compare it with the saved fixture. The script verifies each reference checksum before reading it. [Finnish-FTB at the pinned revision](https://github.com/UniversalDependencies/UD_Finnish-FTB/tree/0eb47468cf2a4eb37c6f7ff35ec28cc525e82746)

To inspect the relevance pool without ranks or system labels, run `review.py "$run_dir/results.json" "$run_dir/review-packet.json"` with the same Python environment. It writes the pinned article prose for the first-ten results pooled across the two methods.

## Next experiments

3. **Compare Finnish analyzers.** This experiment kept Omorfi fixed. In mini-experiment #3, I’ll compare Voikko and Omorfi, starting with the eight queries that experiment #1 missed and query expansion recovered here. On a fresh set of independently attested Finnish word forms, I’ll check whether each analyzer returns the attested dictionary form. I’ll also record where their candidates agree or differ, where they offer multiple forms, and where either returns no usable reading.
4. **Examine tokenization and compare retrieval methods.** I’ll look at how selected tokenizers split the Finnish article titles and their inflected forms. Then I’ll compare a multilingual dense retriever with BM25 using the same article collection, intended pages, and rank metric, and report which queries change rank.
5. **Apply the evaluation to Estonian.** I’ll reuse the evaluation code and reporting format, build the test cases and controls from Estonian sources, and see which failure patterns recur.
