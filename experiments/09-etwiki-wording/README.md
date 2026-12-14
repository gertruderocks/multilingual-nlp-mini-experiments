<a name="mini-experiment-9--when-one-word-changes-an-estonian-search-result"></a>

# Mini-experiment 09 · When one word changes an Estonian search result

A first-place result can hide a gap in search vocabulary. If other words carry the query, a rank check can pass even when the word you changed matches nothing. I tested this by changing one word at a time in Estonian queries against a keyword index of Wikipedia article openings. Two booking verbs matched nothing while the intended article stayed first. In a second set of ten query pairs, seven alternatives still put the intended article first and three returned zero results. To test whether keyword search supports an alternate wording, I’d check what the changed word matched alongside where the intended page ranked. [Saved results](results.json)

Booking.com was one of three topics in the first part of Study 09. I ran three ways to ask about reserving a hotel room. The Wikipedia article titled *Booking.com* ranked first for all three. The verbs `reserveerida` and `bukkida` matched none of the 102 indexed article openings. In those two queries, `booking` and `saab` (“can”) matched the intended page. In the third query, `broneerida` also matched it. [Saved Booking.com ranks and term matches](results.json#L126-L233)

## How I tested wording changes

All queries and articles were in Estonian. I chose alternatives using dictionary entries and language notes from the Estonian Language Institute. The English and Russian labels record the associated source words. Most entries document a borrowing step. For `läptop`, the dictionary lists the colloquial spelling alongside `laptop`. For each intent, I kept the target article, surrounding words, and search settings fixed. The runner verifies that each alternative changes exactly one **token**, a word unit recognized by the search tokenizer. The reference terms can have their own borrowing histories. [Case selection, glosses, and evidence](selection.json)

I constructed 29 queries for Study 09. The first set, the pilot, tested three phrasings for each of three intents. The second set, the extension, tested two phrasings for each of ten new intents, each with its own target article. The replay fixes the queries and article revisions before scoring. [Protocol](PROTOCOL.md) · [Frozen fixture](fixture.json)

Both runs used the repository’s Python implementation of **BM25**, a keyword-ranking method. It matches the written forms of words after Unicode NFC normalization and case folding. It sums the scores from distinct matching terms, so a page can rank even if it matches only part of the query. For each query, I recorded the target rank, the number of matching article openings, each term’s **document frequency** (how many openings contain it), and how many times it appeared in the target opening. [Scoring code](run.py) · [Shared BM25 implementation](../01-fiwiki-retrieval/work/run_bm25_smoke_test.py)

Both collections use the same 99 Estonian Wikipedia article openings from the December 1, 2026 snapshot. The pilot adds three target openings for a total of 102. The extension adds ten new targets and 16 linked article openings for a total of 125. The Wikipedia contributors wrote the article text. The fixture records the relevant page revisions and text hashes so readers can reconstruct the collections. [Corpus sources and reuse terms](../05-etwiki-retrieval/PROTOCOL.md#sources) · [Frozen fixture](fixture.json)

## Pilot results

The results below give target ranks in reference, English-derived, and Russian-derived order. I used the last position for tied scores. An unranked target had no matching query terms in its lead, so other leads could still appear.

| Estonian words tested | Target ranks | English meaning in context | Documented source words |
| --- | --- | --- | --- |
| *jumestus* / *meik* / *grimm* | 1 / unranked / 1 | Actor’s makeup. *Grimm* means stage makeup in this example. | English [*make-up*](https://arhiiv.eki.ee/dict/vsl/index.cgi?Q=meik) · Russian [*грим*](https://arhiiv.eki.ee/dict/vsl/index.cgi?Q=vn), “stage makeup” |
| *jõuk* / *gäng* / *kamp* | 1 / unranked / 1 | Criminal gang. *Gäng* is informal. | English [*gang*](https://arhiiv.eki.ee/dict/vsl/index.cgi?Q=l%C3%A4ng) · Russian [*компания*](https://arhiiv.eki.ee/dict/ety/index.cgi?Q=kamp), “company or group” |
| *reserveerida* / *bukkida* / *broneerida* | 1 / 1 / 1 | To book a hotel room on Booking.com. *Bukkida* is colloquial. | English *book up* · Russian *бронировать*, “to book or reserve.” [Estonian Language Institute note](https://keeleabi.eki.ee/pdf/ks5_171.pdf) |

- **An unchanged term returned a different page.** *Näitleja meik* (“actor’s makeup”) matched one lead on *näitleja* (“actor”). A separate inspection of the frozen index identified that lead as a biography of actor Kārlis Arnolds Avots. *Meik* was absent from the index and the intended *Grimm* article was unranked. A check for empty results alone would have missed this failure. [Makeup query and term matches](results.json#L26-L45) · [Pinned biography](https://et.wikipedia.org/w/index.php?oldid=7281076)
- **Shared terms kept the target first.** The target matched `booking` and `saab` in all three booking queries. It also matched `broneerida` once. All three queries returned nine results and had the same target rank even though the third verb added evidence for the target. [Booking.com query terms and matches](results.json#L126-L233)

## Extension results

The reference phrasings put all ten targets first. The changed term itself appeared in the target opening for each of the seven successful alternatives. The three missed terms were `läptop`, `türm`, and `vebinar`. None occurred in the extension collection of 125 article openings. Fifteen of the 20 extension queries matched only one opening, two matched multiple openings, and three matched none. The test mainly measures which words can bring the intended article into the results. [Saved extension results](results.json)

### Queries with words borrowed from Russian

| Estonian reference → alternative | Target rank | English meaning in context | Documented source |
| --- | --- | --- | --- |
| *vangla* → *türm* | 1 → no results | prison | Russian [*тюрьма*](https://arhiiv.eki.ee/dict/ety/index.cgi?Q=t%C3%BCr), “prison” |
| *tuletorn* → *majakas* | 1 → 1 | lighthouse | Russian [*маяк*](https://arhiiv.eki.ee/dict/ety/index.cgi?Q=majakas), “lighthouse or beacon” |
| *sõjaväe vormiriietus* → *sõjaväe munder* | 1 → 1 | military uniform | Russian [*мундир*](https://arhiiv.eki.ee/dict/ety/index.cgi?Q=munder), “uniform” |
| *jäik koolikott* → *jäik ranits* | 1 → 1 | rigid school backpack | Russian [*ранец*](https://arhiiv.eki.ee/dict/ety/index.cgi?Q=koolivorm), “satchel or knapsack” |
| *põõnaga vormimantel* → *põõnaga sinel* | 1 → 1 | uniform greatcoat with a back strap | Russian [*шинель*](https://arhiiv.eki.ee/dict/ety/index.cgi?Q=sinel), “greatcoat” |

<a name="queries-with-words-borrowed-from-english"></a>

### Queries with English-source wording

| Estonian reference → alternative | Target rank | English meaning in context | Documented source |
| --- | --- | --- | --- |
| *ajaveeb* → *blogi* | 1 → 1 | blog | English [*blog*](https://arhiiv.eki.ee/dict/vsl/index.cgi?Q=blogi) |
| *saadetud e-kiri* → *saadetud meil* | 1 → 1 | sent email | English [*e-mail*](https://teatmik.eki.ee/teatmik/tsitaatsonade-kirjutamine/) |
| *sülearvuti* → *läptop* | 1 → no results | laptop | Listed as a colloquial variant of [*laptop*](https://sonaveeb.ee/search/unif/est/eki/laptop/1/est) |
| *pildipunkt* → *piksel* | 1 → 1 | pixel | English [*pixel*](https://teatmik.eki.ee/teatmik/sulandsonad/) |
| *veebiseminar* → *vebinar* | 1 → no results | webinar | English [*webinar*](https://teatmik.eki.ee/teatmik/sulandsonad/) |

The Russian-source alternatives illustrate both coverage outcomes. *Vangla* (“prison”) ranked its target first, while *türm*, from Russian *тюрьма*, matched zero leads. The lighthouse lead contains both *tuletorn* and *majakas*, the form borrowed from Russian *маяк*, so either wording found it. Both military greatcoat queries ranked *Sinel* first, and *põõnaga sinel* matched two leads where *põõnaga vormimantel* matched one. The new term changed which pages appeared even though the target rank held. [Prison and lighthouse term matches](results.json#L408-L471) · [Greatcoat term matches](results.json#L552-L591)

The webinar article opening uses `veebiseminar` and the English spelling `webinar`. A search for the adapted Estonian spelling `vebinar` returned zero results. That made it a concrete case to test a query-time alias in Study 10. [Webinar term matches](results.json#L376-L407) · [Pinned webinar article](https://et.wikipedia.org/w/index.php?oldid=6388153)

## Use the findings in a release review

For a help center or catalog, I’d track three things in a search regression test. Each tells me what to investigate when the wording changes. [Per-query term and rank evidence](results.json)

- **Did the intended page rank?** The query `näitleja meik` returned an actor’s biography. A check of the expected page would catch that miss even with a nonempty result list.
- **Did the changed word match?** For the two Booking.com queries carried by unchanged words, I’d check the index for the new verbs before counting them as supported.
- **Which pages entered the results?** The query `põõnaga sinel` added a second page while keeping the target first. I’d review that added page when judging whether the wording change helped.

The missing term `vebinar` gave me a concrete change to test. In Study 10, I added a search alias for it in a mock training portal. I tracked both target ranks and the pages the alias introduced in the first three results. [Release review of an Estonian search alias](../10-estonian-search-alias/README.md) · [All experiments](../../README.md)

The Query Variation Generators project tests retrieval pipelines across several kinds of validated query variation. This fixture holds one lexical ranker fixed and logs the individual term matches behind each rank. It gives a team a way to trace one reproducible vocabulary failure before investing in a broader relevance evaluation. [Query Variation Generators on GitHub](https://github.com/Guzpenha/query_variation_generators)

These constructed queries test vocabulary coverage in two small Wikipedia collections. The target labels identify the intended articles. A broader study would need comparable topics to estimate any effect of the language a word came from. For a release decision, I’d collect representative product queries and ask reviewers to judge all returned pages, including competing matches.

## Reproduce the comparison

Run this from the repository root with Bash, Python 3.12, and `curl`. The shared setup rebuilds the background leads from the pinned sources, including the approximately 339 MB Wikipedia dump. The two `cmp` checks succeed silently when the new files match the saved files byte for byte. [Shared setup](../05-etwiki-retrieval/prepare_replay.sh)

```sh
(
  set -e
  base=experiments/01-fiwiki-retrieval
  prior=experiments/05-etwiki-retrieval
  pairs=experiments/07-etwiki-illatives
  study=experiments/09-etwiki-wording
  run_dir=$(mktemp -d)
  bash "$prior/prepare_replay.sh" "$run_dir"
  python="$run_dir/.venv/bin/python"
  export MPLCONFIGDIR="$run_dir/mplconfig"
  export PYTHONPATH="$base/work:$base/retrieval:$prior:$pairs"

  "$python" -B "$study/run.py" freeze "$study/selection.json" "$run_dir" "$run_dir/exp09"
  cmp "$study/fixture.json" "$run_dir/exp09/fixture.json"
  "$python" -B "$study/run.py" score "$run_dir" "$run_dir/exp09"
  cmp "$study/results.json" "$run_dir/exp09/results.json"
  printf 'Verified results in %s\n' "$run_dir"
)
```

I verified the replay on Apple silicon macOS with Python 3.12.3. The replay reused checksum-verified Wikipedia downloads and rebuilt both collections, the fixture, and the results byte for byte.
