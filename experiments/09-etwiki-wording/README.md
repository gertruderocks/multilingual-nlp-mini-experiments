# Mini-experiment #9 · When one word changes an Estonian search result

I checked whether an exact-word search could find the same article when a reader used a different Estonian word for the same idea. A query for *näitleja jumestus* (“actor’s makeup”) put the intended article first. When I used *näitleja meik*, search still returned a result, and the intended article was missing. In a separate test on ten new intents, three wording changes returned no results. [Saved results and term matches](results.json)

## How I tested wording changes

I used Estonian queries and Estonian Wikipedia articles throughout. English and Russian identify the documented sources of the borrowed words. For each intent, I fixed the intended article, the surrounding query words, and the search settings. I used a reference wording and either one or two alternate words that fit the same intent. The tables show the source forms identified by the cited references. A reference term can also have a borrowing history. [Case selection, glosses, and evidence](selection.json)

I ran three intents in the pilot and added ten distinct intents in the extension. A new intent tests another target and vocabulary gap. More phrasings of a pilot intent would still share the same target. The extension uses pairs so each new intent needs just one documented alternative that fits the context. I froze the paired queries and intended page revisions before scoring. [Protocol](PROTOCOL.md) · [Frozen fixture](fixture.json)

Both runs used exact-word BM25, a keyword ranker that scores the words a query shares with a document. I started each run with the same 99 article openings from the December 1, 2026 snapshot. I added three target leads for the pilot. For the extension, I added ten new targets and 16 linked leads that could provide competing matches. A lead could rank on a partial match. I recorded the intended article’s rank and which query terms occurred in its lead. [Scoring code](run.py)

## Pilot results

The results below give ranks in reference, English-derived, and Russian-derived order. An unranked target had no matching query words in its lead.

| Search intent | Reference word and gloss | Alternate words and glosses | Target ranks | Documented source words |
| --- | --- | --- | --- | --- |
| Actor’s makeup | *jumestus*, “makeup” | *meik*, “makeup” · *grimm*, “stage makeup” | 1 / unranked / 1 | English [*make-up*](https://arhiiv.eki.ee/dict/vsl/index.cgi?Q=meik) · Russian [*грим*](https://sonaveeb.ee/search/unif/est/eki/grimm/1/est), “stage makeup” |
| Criminal gang | *jõuk*, “gang” | *gäng*, “gang” (informal) · *kamp*, “group or gang” | 1 / unranked / 1 | English [*gang*](https://arhiiv.eki.ee/dict/vsl/index.cgi?Q=l%C3%A4ng) · Russian [*компания*](https://arhiiv.eki.ee/dict/ety/index.cgi?Q=kamp), “company or group” |
| Book a hotel room on Booking.com | *reserveerida*, “to reserve” | *bukkida*, “to book” (colloquial) · *broneerida*, “to reserve” | 1 / 1 / 1 | English *book up* · Russian *бронировать*, “to book or reserve.” [Estonian Language Institute note](https://keeleabi.eki.ee/pdf/ks5_171.pdf) |

The index lacked *meik* and *gäng*. For the makeup query, *näitleja* (“actor”) matched one other lead. For the gang query, the shared word *kuritegelik* (“criminal”) was also absent, so the search returned zero leads. All three Booking.com queries matched the term *booking* in the intended lead. The lead matched *broneerida*, while the other two booking verbs were absent. Rank alone would have hidden that difference. [Query terms and target matches](results.json)

## Extension results

The reference phrasing put all ten intended pages first. Seven alternate phrasings kept that rank, and three returned zero results. The three missing words were *läptop*, *vebinar*, and *türm*. The table gives the full Estonian queries, their English gloss, and the documented source of the word that changed. [Saved extension results](results.json)

Fifteen of the 20 extension queries matched just one article opening. Two matched multiple openings, and three matched none. The test mainly shows whether the intended article enters the results.

| English gloss in context | Estonian reference → alternative | Intended page rank | Documented source |
| --- | --- | --- | --- |
| blog | *ajaveeb* → *blogi* | 1 → 1 | English [*blog*](https://arhiiv.eki.ee/dict/vsl/index.cgi?Q=blogi) |
| sent email | *saadetud e-kiri* → *saadetud meil* | 1 → 1 | English [*e-mail*](https://eki.ee/teatmik/tsitaatsonade-kirjutamine/) |
| laptop | *sülearvuti* → *läptop* | 1 → unranked | English [*laptop*](https://sonaveeb.ee/search/unif/est/eki/laptop/1/est) |
| pixel | *pildipunkt* → *piksel* | 1 → 1 | English [*pixel*](https://eki.ee/teatmik/sulandsonad/) |
| webinar | *veebiseminar* → *vebinar* | 1 → unranked | English [*webinar*](https://eki.ee/teatmik/sulandsonad/) |
| prison | *vangla* → *türm* | 1 → unranked | Russian [*тюрьма*](https://sonaveeb.ee/search/unif/est/eki/t%C3%BCrm/1/est), “prison” |
| lighthouse | *tuletorn* → *majakas* | 1 → 1 | Russian [*маяк*](https://arhiiv.eki.ee/dict/ety/index.cgi?Q=majakas), “lighthouse or beacon” |
| military uniform | *sõjaväe vormiriietus* → *sõjaväe munder* | 1 → 1 | Russian [*мундир*](https://arhiiv.eki.ee/dict/ety/index.cgi?Q=munder), “uniform” |
| rigid school backpack | *jäik koolikott* → *jäik ranits* | 1 → 1 | Russian [*ранец*](https://arhiiv.eki.ee/dict/ety/index.cgi?Q=koolivorm), “satchel or knapsack” |
| uniform greatcoat with a back strap | *põõnaga vormimantel* → *põõnaga sinel* | 1 → 1 | Russian [*шинель*](https://arhiiv.eki.ee/dict/ety/index.cgi?Q=sinel), “greatcoat” |

The *Ajaveeb* lead contained both *ajaveeb* and *blogi*, so either query found it. The webinar lead contains the Estonian reference term *veebiseminar* and the English spelling *webinar*. The adapted Estonian spelling *vebinar* was absent from all 125 indexed leads. The English-derived examples in the extension cover digital terms. The Russian-derived examples cover topics such as navigation and uniforms. A comparison by borrowing source would need shared intents and enough independently selected cases. [Pinned webinar article](https://et.wikipedia.org/w/index.php?oldid=6388153)

## Use the findings in a release review

In an employee training portal, someone might search for *vebinar* to find a guide indexed under *veebiseminar*. I’d turn that miss into a regression check for an alias that connects the two spellings. I’d check whether the guide reaches the top ten and whether the standard spelling still finds it. Before shipping, I’d run fresh queries with plausible competing pages and judge the relevance of newly returned results. The Booking.com case shows why I’d log term matches alongside rank.

These cases come from two small collections of Wikipedia openings and constructed search queries. Their value is in tracing a failure to exact-word coverage and replaying the diagnosis. To estimate how often users encounter these problems, I’d sample queries from the actual product and judge results against the users’ intents.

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
