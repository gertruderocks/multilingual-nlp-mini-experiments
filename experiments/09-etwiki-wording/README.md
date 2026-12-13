<a name="mini-experiment-9--when-one-word-changes-an-estonian-search-result"></a>

# Mini-experiment 09 · When one word changes an Estonian search result

A lexical search for *vangla* (“prison”) put the intended Estonian Wikipedia article first. I replaced it with *türm*, an Estonian word borrowed from Russian *тюрьма* (“prison”), and the search returned zero results. The ranker matched exact tokens after normalization. The index contained *vangla*, and *türm* was absent from all 125 article openings. [Estonian dictionary entry for *türm*](https://sonaveeb.ee/search/unif/est/eki/t%C3%BCrm/1/est) · [Saved results and term matches](results.json)

The lighthouse search behaved differently. Both *tuletorn* and *majakas* ranked the intended article first because its opening uses both terms. Estonian *majakas* comes from Russian *маяк* (“lighthouse” or “beacon”). I used pairs like these to check when a wording change affected whether search could find the same page. [Estonian etymology entry for *majakas*](https://arhiiv.eki.ee/dict/ety/index.cgi?Q=majakas) · [More tested words borrowed from Russian](#queries-with-words-borrowed-from-russian)

## How I tested wording changes

All queries and articles were in Estonian. The source-language labels identify the documented borrowing step for each alternative. For each intent, I fixed the target article, surrounding query words, and search settings. I ran a reference query and changed one word at a time to an alternative that fit the same intent. The tables show the source forms identified by the cited references. A reference term can also have a borrowing history. [Case selection, glosses, and evidence](selection.json)

I ran three intents in the pilot and added ten distinct intents in the extension. A new intent tests another target and vocabulary gap. More phrasings of a pilot intent would still share the same target. The extension uses pairs so each new intent needs just one documented alternative that fits the context. I froze the paired queries and intended page revisions before scoring. [Protocol](PROTOCOL.md) · [Frozen fixture](fixture.json)

Both runs used BM25, a lexical ranking method. I normalized the text to Unicode NFC and applied case folding to the tokens. A lead could rank on a partial match because the scorer summed the BM25 contributions of each distinct query term it matched. I started each run with the same 99 article openings from the December 1, 2026 snapshot. I added three target leads for the pilot. For the extension, I added ten new targets and 16 linked leads that could provide competing matches. I recorded the target rank, each query term’s document frequency (the number of indexed leads that contain it), and its count in the target lead. [Scoring code](run.py) · [Pyserini lexical retrieval documentation](https://github.com/castorini/pyserini/blob/master/docs/usage-search.md#traditional-lexical-models)

## Pilot results

The results below give target ranks in reference, English-derived, and Russian-derived order. I used the last position for tied scores. An unranked target had no matching query terms in its lead, so other leads could still appear.

| Estonian words tested | Target ranks | English meaning in context | Documented source words |
| --- | --- | --- | --- |
| *jumestus* / *meik* / *grimm* | 1 / unranked / 1 | Actor’s makeup. *Grimm* means stage makeup. | English [*make-up*](https://arhiiv.eki.ee/dict/vsl/index.cgi?Q=meik) · Russian [*грим*](https://sonaveeb.ee/search/unif/est/eki/grimm/1/est), “stage makeup” |
| *jõuk* / *gäng* / *kamp* | 1 / unranked / 1 | Criminal gang. *Gäng* is informal. | English [*gang*](https://arhiiv.eki.ee/dict/vsl/index.cgi?Q=l%C3%A4ng) · Russian [*компания*](https://arhiiv.eki.ee/dict/ety/index.cgi?Q=kamp), “company or group” |
| *reserveerida* / *bukkida* / *broneerida* | 1 / 1 / 1 | To book a hotel room on Booking.com. *Bukkida* is colloquial. | English *book up* · Russian *бронировать*, “to book or reserve.” [Estonian Language Institute note](https://keeleabi.eki.ee/pdf/ks5_171.pdf) |

The index lacked *meik* and *gäng*. For the makeup query, *näitleja* (“actor”) matched one other lead. For the gang query, the shared word *kuritegelik* (“criminal”) was also absent, so the search returned zero leads. All three Booking.com queries matched the term *booking* in the intended lead. The lead matched *broneerida*, while the other two booking verbs were absent. Rank alone would have hidden that difference. [Query terms and target matches](results.json)

## Extension results

The reference phrasing put all ten intended pages first. Seven alternate phrasings kept that rank, and three returned zero results. The tables show each full Estonian query pair and its target ranks in reference-to-alternative order. [Saved extension results](results.json)

Fifteen of the 20 extension queries matched just one article opening. Two matched multiple openings, and three matched none. The test mainly shows whether the intended article enters the results.

### Queries with words borrowed from Russian

| Estonian reference → alternative | Target rank | English meaning in context | Documented source |
| --- | --- | --- | --- |
| *vangla* → *türm* | 1 → no results | prison | Russian [*тюрьма*](https://sonaveeb.ee/search/unif/est/eki/t%C3%BCrm/1/est), “prison” |
| *tuletorn* → *majakas* | 1 → 1 | lighthouse | Russian [*маяк*](https://arhiiv.eki.ee/dict/ety/index.cgi?Q=majakas), “lighthouse or beacon” |
| *sõjaväe vormiriietus* → *sõjaväe munder* | 1 → 1 | military uniform | Russian [*мундир*](https://arhiiv.eki.ee/dict/ety/index.cgi?Q=munder), “uniform” |
| *jäik koolikott* → *jäik ranits* | 1 → 1 | rigid school backpack | Russian [*ранец*](https://arhiiv.eki.ee/dict/ety/index.cgi?Q=koolivorm), “satchel or knapsack” |
| *põõnaga vormimantel* → *põõnaga sinel* | 1 → 1 | uniform greatcoat with a back strap | Russian [*шинель*](https://arhiiv.eki.ee/dict/ety/index.cgi?Q=sinel), “greatcoat” |

### Queries with words borrowed from English

| Estonian reference → alternative | Target rank | English meaning in context | Documented source |
| --- | --- | --- | --- |
| *ajaveeb* → *blogi* | 1 → 1 | blog | English [*blog*](https://arhiiv.eki.ee/dict/vsl/index.cgi?Q=blogi) |
| *saadetud e-kiri* → *saadetud meil* | 1 → 1 | sent email | English [*e-mail*](https://eki.ee/teatmik/tsitaatsonade-kirjutamine/) |
| *sülearvuti* → *läptop* | 1 → no results | laptop | English [*laptop*](https://sonaveeb.ee/search/unif/est/eki/laptop/1/est) |
| *pildipunkt* → *piksel* | 1 → 1 | pixel | English [*pixel*](https://eki.ee/teatmik/sulandsonad/) |
| *veebiseminar* → *vebinar* | 1 → no results | webinar | English [*webinar*](https://eki.ee/teatmik/sulandsonad/) |

The *Ajaveeb* lead contained both *ajaveeb* and *blogi*, so either query found it. The webinar lead contains the Estonian reference term *veebiseminar* and the English spelling *webinar*. The adapted Estonian spelling *vebinar* was absent from all 125 indexed leads. The English-derived examples in the extension cover digital terms. The Russian-derived examples cover topics such as navigation and uniforms. Borrowing source describes how a word entered Estonian. A comparison of retrieval by source would need shared intents and enough independently selected cases. [Pinned webinar article](https://et.wikipedia.org/w/index.php?oldid=6388153)

## Use the findings in a release review

In an employee training portal, someone might search for *vebinar* to find a guide indexed under *veebiseminar*. I’d turn that miss into a regression check for a query-time alias between the two terms. I’d check whether the guide reaches the top ten and whether queries for *veebiseminar* still find it. Before shipping, I’d run fresh queries with plausible competing pages and judge the relevance of newly returned results. The Booking.com case shows why I’d log term matches alongside rank.

I tested that alias in a mock training portal in 10. The follow-up checked the first three results and recorded which pages the alias added. [Release review of an Estonian search alias](../10-estonian-search-alias/README.md)

These cases come from two small collections of Wikipedia openings and constructed search queries. They isolate whether the index contains a query term and show what happens to a designated target after a wording change. To estimate how often users encounter these problems, I’d sample queries from the actual product and judge all displayed results against the users’ intents.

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
