<a name="mini-experiment-2--query-expansion-for-ambiguous-finnish-words"></a>
<a name="mini-experiment-02--query-expansion-for-ambiguous-finnish-words"></a>

# When the right search result comes second

**Meghan MacKrell** · Technical writing and multilingual search evaluation · December 2026

[Illustrated case study (PDF, 3 pages)](Meghan-MacKrell-Finnish-Query-Expansion.pdf) · [Original research write-up](https://github.com/gertruderocks/multilingual-nlp-mini-experiments/blob/cce88b7a56bf3469b4621417f9899c03ed4213f3/experiments/02-fiwiki-query-expansion/README.md) · [Test protocol](PROTOCOL.md)

I searched a local collection of 576 Finnish Wikipedia articles for *Unionissa* (“in the union”). I was looking for *Unioni*, a page that lists meanings of “union.” The search returned nothing. I used **query expansion** to add two possible dictionary forms to the search. I got nine results. An article about a chemistry organization came first. *Unioni* came second.

**A reader can choose the second result. An AI assistant given only the first result would receive the chemistry article.** Before recommending query expansion for a help center, I’d check which source the assistant actually uses.

## One search, two rules

![Searching for unionissa alone returned no results. Adding union and unioni returned nine. The International Union of Pure and Applied Chemistry ranked first and the assigned article Unioni ranked second.](unionissa-ranking.svg)

I checked *Unionissa* and *unionissa* with PyOmorfi, a Finnish word analyzer. Across those spellings, it returned **three readings**. Two were names (*Union* and *Unioni*) and one was a common noun (*unioni*). Ignoring capitalization and removing duplicates left **two distinct dictionary forms**, or **lemmas**.

- **Original search.** The analyzer suggested different lemmas, so the search used only `unionissa`.
- **Expanded search.** The search kept `unionissa` and added `union` and `unioni`. An article could match any of the three terms.

The chemistry article matched `union` in the organization’s name. It earned a higher keyword score (8.07) than *Unioni* (7.05), which matched `unioni`. A preliminary AI review judged the chemistry article off-topic for the assigned search.

[Analyzer readings](../03-finnish-analyzers/results.json#L3623-L3694) · [Saved *Unionissa* results](results.json#L5581-L5624) · [Relevance labels](relevance-labels.csv#L28-L36)

## Results at a glance

I tested both rules in Python, keeping the articles and ranking settings fixed. I assigned a target article to each search so I could check where it ranked.

- **60 earlier searches.** All eight previously missed targets reached the top five. One result revealed a problem with how I had defined the test. For *teossa*, the article about the word processor *Teko* ranked first. However, the original Finnish sentence used *heinän teossa* (“making hay”). The search found the assigned article, but the article explained the wrong meaning. [Check the source sentence](../01-fiwiki-retrieval/QUERY-RESULTS.md#teossa-source-context)
- **Four new searches.** I chose four more ambiguous words before scoring. The original search missed all four assigned articles. With expansion, three ranked first and one ranked second.

### What other articles did the search return?

The four expanded searches returned 85 matches, counting each page once per search. I limited the review to the first ten results for each search. Those 40 results included all three original matches and 37 new ones. A preliminary AI review labeled **14 of the 37 additions relevant and 23 off-topic**.

![New results by search, with relevant and off-topic counts from a preliminary AI review. Aikaani added 2 relevant and 8 off-topic, Syömistä 3 and 5, Valossa 7 and 2, and Yölläkin 2 and 8.](new-results-by-query.svg)

For *yölläkin* (“at night too”), the article *Yö* (“night”) ranked first. The album *Hyvää yötä Bangkok* ranked second and the comic *Batman: Yön ritari III: Herrakansa* ranked third.

Both articles matched the indexed term `yö`. The album title uses *yötä* and the comic’s title uses *yön*. In *Yön ritari*, *yön* means “of the night.” The match makes sense grammatically, but the article describes a comic. The AI review judged only two of the ten results relevant to night as a time of day. [See the search terms and rankings](results.json#L6528-L6582) · [Check the review labels](relevance-labels.csv#L93-L102)

Across the four searches, the number of results labeled relevant rose from 1 to 15. The study measured rankings and agreement with assigned topics. Whether readers found an answer faster and how an assistant would respond are still open questions.

[See the rankings](#target-ranks) · [Check the relevance counts](#relevance-of-the-top-ten) · [Replay the comparison](#replay)

<a name="use-the-findings-in-a-release-review"></a>

<a name="what-id-test-before-changing-help-center-search"></a>

## Would I enable query expansion?

**I’d test it with technicians first.** Suppose a technician selects Model B in a pump manufacturer’s Finnish help center. The parts list uses *suodatin* (“filter”). The technician searches for *suodattimen vaihto* (“filter replacement”). The Model A guide uses the same words.

1. **Identify the approved guide.** Confirm the task and pump model with the technician. Ask the engineer responsible for the procedure to identify the approved guide. Record the document number and current revision before testing.
2. **Observe the technician’s choice.** Without revealing the approved guide, ask the technician to search for *suodattimen vaihto* and choose a guide independently. Ask them to point out the model and revision. Record their choice and reasoning.
3. **Compare the two search rules.** Keep Model B selected. Test *suodattimen vaihto* and the exact guide title, first with query expansion off, then with it on. Include searches that already work. Record the first result and which guides enter or leave the top ten.
4. **Verify the model and revision.** Compare the technician’s choice with the approved guide. Ask a second reviewer to verify that the first search result and the document sent to the assistant both match the approved model and revision.

If the first search result or the document sent to the assistant covers the wrong model or an obsolete revision, investigate the cause and repeat both searches after correcting the problem. **Do not enable query expansion until the issue is resolved.**

This is a proposed test for equipment documentation. The experiment used single words and Wikipedia articles.

---

## What I built

I wrote a [Python script](compare.py) to compare the two search rules. First, it checks all 60 original ranks against the [earlier study](../01-fiwiki-retrieval/README.md). It records the terms each rule used, the target’s rank and the matching terms for each result in the top ten. The [review script](review.py) calculates relevance totals from the saved labels.

[Saved rankings and matching terms](results.json) · [Per-query relevance totals](relevance-results.json) · [Original comparison graphic](unionissa-search-results.svg)

## How the comparison worked

I used the same index of 576 articles from the December 1, 2026 Finnish Wikipedia snapshot for both runs. The index stores eligible lemmas when the analyses agree. Otherwise it keeps the normalized word forms. I kept PyOmorfi 1.0.1 and the same settings for **BM25**, the keyword ranking method.

**Case folding** lets search compare spellings without regard to capitalization. The baseline used a single whole-word lemma when the eligible readings agreed. Otherwise it used the **surface form**, the word as typed after case folding. Expansion kept the case-folded surface form and added each distinct eligible whole-word lemma.

For *asemassa* (“in a position” in the source sentence), PyOmorfi proposed `asema` (“position”) as the whole-word lemma. It also suggested a **compound** reading that treated the input as a combination of `ase` (“weapon”) and `massa` (“mass”). Expansion searched for `asemassa` and `asema`, leaving the compound parts out. The designated *Asema* page, a list of meanings, moved from unranked to third. [Exact rules for choosing candidates](PROTOCOL.md#comparison) · [Saved Asemassa ranks](results.json#L5704-L5764)

A page matched if its indexed text contained any of the search terms. BM25 scored each term separately, and each page kept its highest score. For ties, I used the last tied position for target ranks and page ID to order the displayed results.

<a name="from-20-articles-to-60-searches"></a>

### Original and new test searches

For each of 20 original articles I tested the exact title, an **inflected form** (a grammatical form of the same word) and a made-up word with the same types and positions of character edits as the inflected form. I selected the eight misses after the original run to diagnose them. I replayed all 60 searches to see which targets expansion recovered and which other results it displaced.

For the four new searches, I used titles already in the index but outside the original 20. I chose forms with ambiguous analyses that were absent from the corresponding articles. Finnish-FTB, a separate collection of annotated Finnish text, supplied examples of the words in use. Eleven eligible title–form pairs covered four titles. I used a fixed hash order to select one query per title and saved the set before scoring. [Four new test searches](fresh-queries.json)

I deliberately included difficult cases in both groups. The results can’t tell us how often these problems occur in everyday Finnish searches.

## Target ranks

**Mean reciprocal rank at 10 (MRR@10)** gives more credit to higher ranks. First place earns 1, third earns 1/3, and a target outside the first ten earns 0. I averaged these scores across the searches in each row.

| Query group | Queries | Targets in the top ten, baseline → expansion | MRR@10, baseline → expansion |
| --- | ---: | ---: | ---: |
| Original misses | 8 | 0 → 8 | 0.000 → 0.608 |
| Fresh ambiguous queries | 4 | 0 → 4 | 0.000 → 0.875 |
| Other original inflections | 12 | 12 → 12 | 0.944 → 0.944 |
| Original exact titles | 20 | 20 → 20 | 0.838 → 0.833 |
| Original edit-matched nonwords | 20 | 0 → 0 | 0.000 → 0.000 |

The eight recovered articles ranked first through fifth. Even with the *Teko* word processor excluded, all seven other assigned articles reached the top ten. These ranks measure whether the search found the article assigned in the test. [Saved rankings](results.json) · [Teko article revision](https://fi.wikipedia.org/w/index.php?oldid=21734885) · [Original test searches](../01-fiwiki-retrieval/fiwiki-20261201-independent-triplets.json)

### Four new searches

Some readings supplied no eligible term. For example, *Valossa* added only `valo`.

| Fresh search | Assigned page | Added lemma terms | Target rank, baseline → expansion |
| --- | --- | --- | ---: |
| `Aikaani` | *Aika* (time) | `aika`, `aikaan` | Unranked → 2 |
| `Syömistä` | *Syöminen* (eating) | `syödä`, `syöminen` | Unranked → 1 |
| `Valossa` | *Valo* (light) | `valo` | Unranked → 1 |
| `Yölläkin` | *Yö* (night) | `yö`, `yöllä` | Unranked → 1 |

For *aikaani* (“my time”), a middle-distance runner’s biography matched `aika` in its account of race times and ranked above *Aika*. [Saved rankings](results.json) · [Labels and rationales](relevance-labels.csv)

### Searches that already worked and controls

The 20 exact-title searches checked whether expansion pushed already findable pages out of the top ten. All 20 stayed in. *Lehti* (“leaf” or “publication”) moved from third to fourth. Expansion added the verb reading `lehtiä` (“to come into leaf”). The *Hangon Sanomat* article used the same spelling to mean “newspapers” and came first. [Comparison queries and rankings](results.json) · [Hangon Sanomat article revision](https://fi.wikipedia.org/w/index.php?oldid=15641952)

The *Viesti* target (“message” or “relay”) stayed first and two pages entered the top ten. In all, two of the 52 replay queries outside the original misses changed their ordered top-ten lists. The topical review covered the original misses and fresh queries. The changes for *Viesti* and *Lehti* remain unjudged. [Saved query ranks and lists](results.json)

The 20 nonword controls tested whether the edit-matched strings could also produce matches. PyOmorfi supplied no eligible expansion terms for those strings, and both rules returned zero results. [Comparison queries and rankings](results.json)

## Relevance of the top ten

I combined the two top-ten lists for each of the eight original misses and four fresh queries. A preliminary AI review assigned one label to each of the 101 distinct query–page pairs. The review packet omitted ranks and the names of the search rules.

The review used each assigned article to define the topic. For a **disambiguation page**, which lists meanings of a title, any listed meaning counted. Five of the eight original targets list multiple meanings. For *Teossa*, the review used the assigned article’s software topic. Every pair received a relevant or off-topic label. [Review rubric](PROTOCOL.md#relevance-review) · [Saved labels and rationales](relevance-labels.csv)

| Query group | Original relevant / returned | Expanded relevant / returned | New results | New results judged off-topic |
| --- | ---: | ---: | ---: | ---: |
| Original misses | 6 / 15 | 28 / 59 | 46 | 23 |
| Fresh queries | 1 / 3 | 15 / 40 | 37 | 23 |

I counted up to ten results per query. A page appearing for two different queries counts twice. Both groups gained relevant results and the share labeled relevant rose in each group. Both also gained off-topic results.

Nine of the 23 off-topic additions in the original group came from *Teossa*. Excluding it leaves 14 of 36 additions labeled off-topic. Two pages dropped out of the top ten across the original eight searches. One was labeled relevant and the other off-topic. [Per-query relevance totals](relevance-results.json)

## Replay

### 1. Prepare the article collection

Follow the [Experiment 01 replay instructions](../01-fiwiki-retrieval/REPRODUCE.md) to set up the pinned Python environment, verify the December 1, 2026 Wikipedia files and build the background corpus. Once that replay succeeds, return to the repository root.

### 2. Reproduce the rankings and relevance totals

Run this block in one shell session. It writes new files in a temporary directory. The review script reuses the saved labels, so you can reproduce the counts without asking an AI model to judge the pages again.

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

### 3. Check the output

Each `cmp` command should print nothing and exit with status 0. That means the generated file matches the saved file byte for byte. If either comparison reports a difference or an error, stop and check the input checksums, dependency versions and working directory. Start step 2 again with a fresh temporary directory. Keep the saved results for comparison.

### Optional checks

**Rebuild the four new test searches.** Put the three pinned CoNLL-U files from Finnish-FTB under `experiments/01-fiwiki-retrieval/downloads/reference-ftb/`. The script verifies each reference checksum before reading it. Run the commands with the shell variables and `PYTHONPATH` from the previous block. [Finnish-FTB at the pinned revision](https://github.com/UniversalDependencies/UD_Finnish-FTB/tree/0eb47468cf2a4eb37c6f7ff35ec28cc525e82746)

```sh
"$base/.venv/bin/python" -B "$study/compare.py" --freeze "$run_dir/fresh-queries.json"
cmp "$study/fresh-queries.json" "$run_dir/fresh-queries.json"
```

**Inspect the review packet.** To see the article text without ranks or search rule names, use the following command in the same shell session. It combines the top-ten results from both rules for each reviewed query.

```sh
"$base/.venv/bin/python" -B "$study/review.py" \
  "$run_dir/results.json" "$run_dir/review-packet.json"
```

<a name="follow-up-studies"></a>
<a name="next-experiments"></a>

## Related research

- [03 · Finnish word analyzers](../03-finnish-analyzers/README.md) compares how the search rule handled outputs from Voikko and Omorfi on 60 annotated Finnish words and revisits the eight earlier misses.
- [04 · Finnish tokenization and retrieval](../04-fiwiki-tokenization-dense/README.md) examines how two models split Finnish words into smaller units of text. It also tests embedding-based search on the original articles and queries.
- [05 · Estonian retrieval](../05-etwiki-retrieval/README.md) and [06 · Estonian query expansion](../06-etwiki-query-expansion/README.md) extend these comparisons to Estonian. [All Estonian studies](../../README.md#estonian-studies)

## About the author

[Meghan MacKrell](https://github.com/gertruderocks) is a content designer and technical writer with a background in information science, multilingual content and technical communication. Her independent research explores how language and search technology affect people’s ability to find and use information.

[Read the bilingual LibreOffice Calc guide](../04-fiwiki-tokenization-dense/fi-help-search/README.md) · [Browse the research series](../../README.md)
