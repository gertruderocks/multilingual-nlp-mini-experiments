<a name="mini-experiment-9--when-one-word-changes-an-estonian-search-result"></a>

# Mini-experiment 09 · When one word changes an Estonian search result

A first-place result can hide a gap in keyword search. I changed one word at a time in Estonian queries and searched local indexes of Wikipedia article openings. The Wikipedia article about Booking.com ranked first for all three booking queries even though two of the verbs appeared nowhere in the index. Other words in the queries found the page. Checking which words matched alongside the target’s rank helps a search team decide which wording needs investigation. [Booking.com results](results.json#L126-L233)

I then tested ten more topics, comparing two ways to phrase each search. The alternate query ranked the intended article first on seven topics and returned no results on three. [Results for the ten additional topics](#extension-results)

## How I tested wording changes

The first set covered actors’ makeup, criminal gangs, and hotel reservations, with three phrasings per topic. The second set tested two phrasings for each of ten new topics. I chose a target article for each search task in advance. Within each comparison, I held the target, article collection, surrounding words, and ranker settings fixed. The experiment script checks that each alternative changes exactly one **token**, a word unit recognized by the tokenizer. [Protocol](PROTOCOL.md) · [Frozen fixture](fixture.json)

All queries and article text were in Estonian. I chose alternative wording from dictionary entries and language notes from the Estonian Language Institute. English and Russian labels record the source words associated with some alternatives. Most entries document a borrowing step. The dictionary lists `läptop` as a colloquial spelling for “laptop.” Some reference terms also have borrowing histories. [Case selection, glosses, and evidence](selection.json)

Both runs used the repository’s Python implementation of **BM25**, a keyword-ranking method. It matches the written forms of words after Unicode NFC normalization and case folding. It sums the scores from distinct matching terms, so a page can rank even if it matches only part of the query. For each query, I recorded the target rank, the number of matching article openings, each term’s **document frequency** (how many openings contain it), and how many times it appeared in the target opening. [Scoring code](run.py) · [Shared BM25 implementation](../01-fiwiki-retrieval/work/run_bm25_smoke_test.py)

The two collections share 99 Estonian Wikipedia article openings from the December 1, 2026 snapshot. The first set adds three target openings for a total of 102. The second adds ten targets and 16 linked article openings for a total of 125. The fixture labels the sets `pilot` and `extension` and records Wikipedia page revisions and text hashes so readers can reconstruct the collections. [Corpus sources and reuse terms](../05-etwiki-retrieval/PROTOCOL.md#sources) · [Frozen fixture](fixture.json)

<a name="pilot-results"></a>

## Results for the first three topics

The results below give target ranks in reference, English-derived, and Russian-derived order. I used the last position for tied scores. An unranked article had no matching query terms in its opening. Other articles could still appear.

| Estonian words tested | Target ranks | English meaning in context | Documented source words |
| --- | --- | --- | --- |
| *jumestus* / *meik* / *grimm* | 1 / unranked / 1 | Actor’s makeup. *Grimm* means stage makeup in this example. | English [*make-up*](https://arhiiv.eki.ee/dict/vsl/index.cgi?Q=meik) · Russian [*грим*](https://arhiiv.eki.ee/dict/vsl/index.cgi?Q=vn), “stage makeup” |
| *jõuk* / *gäng* / *kamp* | 1 / unranked / 1 | Criminal gang. *Gäng* is informal. | English [*gang*](https://arhiiv.eki.ee/dict/vsl/index.cgi?Q=l%C3%A4ng) · Russian [*компания*](https://arhiiv.eki.ee/dict/ety/index.cgi?Q=kamp), “company or group” |
| *reserveerida* / *bukkida* / *broneerida* | 1 / 1 / 1 | To book a hotel room on Booking.com. *Bukkida* is colloquial. | English *book up* · Russian *бронировать*, “to book or reserve.” [Estonian Language Institute note](https://keeleabi.eki.ee/pdf/ks5_171.pdf) |

- **Right page, unrecognized wording.** All three ways of asking about reserving a room through Booking.com returned nine results and ranked the same article first. Only `broneerida` (“to book”) appeared in the article opening, once. The other two verbs, `reserveerida` (“to reserve”) and `bukkida` (“to book,” colloquial), matched none of the 102 indexed openings. The words `booking` and `saab` (“can”) matched the intended page for all three queries. [Booking.com query terms and matches](results.json#L126-L233)
- **Result returned, intended page missing.** In `näitleja meik` (“actor’s makeup”), only `näitleja` (“actor”) matched. It returned the biography of actor Kārlis Arnolds Avots. The word `meik` (“makeup”) was absent from the index, and the intended article, *Grimm* (“stage makeup”), was unranked. [Makeup query and term matches](results.json#L26-L45) · [Pinned biography](https://et.wikipedia.org/w/index.php?oldid=7281076)

<a name="extension-results"></a>

## Results for ten additional topics

The reference phrasings put all ten targets first. Each of the seven alternatives that kept its target first also contained a changed word that appeared in the intended opening. The other three were single-word queries for `läptop` (“laptop”), `türm` (“prison”), and `vebinar` (“webinar”). Those words were absent from all 125 indexed article openings. Fifteen of the 20 queries matched only one opening, two matched multiple openings, and three matched none. Most of these queries test whether the intended article appears at all. [Saved extension results](results.json)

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

## Use the findings in a release review

For a help center or catalog, I’d use these outcomes to decide what to investigate. [Per-query term and rank evidence](results.json)

- **A result appears but the intended page is missing.** Check which words retrieved the competing page, as in `näitleja meik` (“actor’s makeup”).
- **The intended page ranks first on unchanged terms.** Check the word you changed before counting it as covered, as in the two booking queries.
- **The intended page keeps its rank and the result list grows.** Review the additional result. For example, `põõnaga sinel` (“military greatcoat with a back strap”) matched two openings, while `põõnaga vormimantel` (“uniform coat with a back strap”) matched one. Both ranked the article *Sinel* (“military greatcoat”) first. [Greatcoat term matches](results.json#L552-L591)

The article opening contains the Estonian term `veebiseminar` (“webinar”) and the English spelling `webinar`. The alternate Estonian form `vebinar` returned no results. That gave me a specific rule to try in Study 10. When someone typed `vebinar`, I tested adding `veebiseminar` as another search term. The follow-up checked which pages that rule introduces in a mock training portal. [Webinar term matches](results.json#L376-L407) · [Pinned webinar article](https://et.wikipedia.org/w/index.php?oldid=6388153) · [Study 10 release review](../10-estonian-search-alias/README.md) · [All experiments](../../README.md)

The Query Variation Generators project tests retrieval pipelines across several kinds of validated query variation. This fixture holds one lexical ranker fixed and logs the individual term matches behind each rank. It gives a team a way to trace one reproducible vocabulary failure before investing in a broader relevance evaluation. [Query Variation Generators on GitHub](https://github.com/Guzpenha/query_variation_generators)

These constructed queries measure vocabulary coverage and ranking against assigned targets. For a product release decision, I’d collect representative queries and ask reviewers which returned pages actually serve each task. A study of borrowing origin would need comparable topics and a broader sample.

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

On Apple silicon macOS with Python 3.12.3, the replay reused checksum-verified Wikipedia downloads and rebuilt both collections, the fixture, and the results byte for byte.
